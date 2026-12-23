"""Run a list of commands with bounded workers, bounded scratch and a resumable ledger.

Workers come from ``ResourceBudget.workers_for`` (cores, memory above the floor, configured cap).
Each job runs through ``tools.scratch.run_bounded`` in its own scratch directory. Every finished
job is appended to a JSON-lines ledger; a job whose last ledger entry is ``ok`` is skipped on the
next call, so an interrupted campaign resumes without redoing finished work. A job refused for
lack of disk or memory is recorded as ``deferred`` and runs on a later call. Ctrl-C stops
submitting new jobs, lets running ones finish and leaves the ledger consistent. A command repeated
in the batch runs once (the repeat is recorded as ``duplicate``); a job that ran ``max_attempts``
times without success is reported ``gave_up`` and not run again. Attempts are numbered per job.
A job with a ``run_dir`` gets a fresh ``run_dir/attempt-N`` (passed as ``ETLB_RUN_DIR``) that is
sealed with ``tools.run_seal`` when the attempt ends, so failed attempts keep their evidence.
The literal ``{run_dir}`` in a command token is replaced by that directory, for tools that take an
output path (``research.unit_executor --output {run_dir}``).

Usage: python -m tools.jobs [--env NAME] --ledger FILE -- COMMAND_FILE   (one command per line)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shlex
import shutil
import sys
import tempfile
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from dataclasses import dataclass
from pathlib import Path

from contracts.resources import GIB, ResourceBudget
from tools import resource_guard, run_seal, scratch
from tools.settings import load


@dataclass(frozen=True)
class Job:
    id: str
    command: tuple[str, ...]
    run_dir: Path | None = None


def finished(ledger: Path) -> set[str]:
    """Identifiers whose last ledger entry is a success."""
    state: dict[str, str] = {}
    if ledger.is_file():
        for line in ledger.read_text().splitlines():
            if line.strip():
                entry = json.loads(line)
                state[entry["id"]] = entry["status"]
    return {job for job, status in state.items() if status == "ok"}


def _read(ledger: Path) -> list[dict]:
    if not ledger.is_file():
        return []
    return [json.loads(line) for line in ledger.read_text().splitlines() if line.strip()]


def attempts(ledger: Path, job_id: str) -> int:
    """Attempts that ran (ok, failed, over budget); deferred and duplicate entries do not count."""
    if not ledger.is_file():
        return 0
    ran = ("ok", "failed", "over_budget")
    entries = (json.loads(line) for line in ledger.read_text().splitlines() if line.strip())
    return sum(1 for e in entries if e["id"] == job_id and e["status"] in ran)


def _append(ledger: Path, entry: dict) -> None:
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("a") as handle:
        handle.write(json.dumps(entry, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def event_reporter(path: Path, batch: str) -> Callable[..., None]:
    """Events of the platform schema, one JSON line each, appended to ``path`` (#465).

    The identifiers are the batch (``pipeline_run_id``) and, per job, ``stage`` (the job id),
    ``attempt`` and ``run_dir``, the directory the seal is written in.
    """
    research = str(Path(__file__).resolve().parents[1] / "research")
    if research not in sys.path:
        sys.path.append(research)
    import logging

    import obs_events
    import obs_logging
    import obs_tracing

    obs_logging.configure(
        {"ETL_LOG_DEST": "file", "ETL_LOG_FILE": str(path), "ETL_LOG_FORMAT": "json"}
    )
    obs_events.attach()
    logger = logging.getLogger("etl.jobs")

    def report(event: str, **fields: object) -> None:
        # bound per call: worker threads do not inherit the caller's context
        trace = fields.pop("trace_id", None)  # an identifier, bound like the batch
        with obs_events.bind(pipeline_run_id=batch, trace_id=trace):
            obs_events.emit(logger, event, **fields)

    report.span = obs_tracing.span  # type: ignore[attr-defined]  # a no-op without OpenTelemetry
    report.ids = obs_events.current  # type: ignore[attr-defined]
    #: what a child process needs to report under the same run and trace; read inside the job span
    report.environment = lambda: {  # type: ignore[attr-defined]
        "ETL_CORR_PIPELINE_RUN_ID": batch,
        **obs_tracing.carrier(),
    }
    return report


def run_jobs(
    jobs: list[Job],
    ledger: Path,
    budget: ResourceBudget,
    scratch_base: Path | None = None,
    keep_on_success: bool = False,
    keep_on_failure: bool = True,
    ram: Callable[[], int | None] = resource_guard.available_ram,
    cpus: int | None = None,
    poll_seconds: float = 1.0,
    max_attempts: int = 3,
    report: Callable[..., None] | None = None,
) -> dict[str, str]:
    """Run the jobs not yet finished; return the status of each job of this call.

    A job whose command equals an earlier job's is recorded as ``duplicate`` and not run. A job
    that already used ``max_attempts`` attempts is reported ``gave_up`` and not run again.

    ``report`` is off by default. It only observes: an error in it never changes a job.
    """
    ids = [job.id for job in jobs]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate job id in the batch")
    status: dict[str, str] = {}
    first_with: dict[str, str] = {}
    todo = []
    for job in jobs:
        key = hashlib.sha256("\0".join(job.command).encode()).hexdigest()
        if key in first_with:
            status[job.id] = "duplicate"
            if not any(e.get("id") == job.id and e["status"] == "duplicate" for e in _read(ledger)):
                _append(
                    ledger,
                    {"id": job.id, "status": "duplicate", "of": first_with[key], "attempt": 1},
                )
            continue
        first_with[key] = job.id
        if job.id in finished(ledger):
            continue
        if attempts(ledger, job.id) >= max_attempts:
            status[job.id] = "gave_up"
            continue
        todo.append(job)
    workers = budget.workers_for(ram(), cpus or os.cpu_count() or 1)
    if todo and workers == 0:
        raise RuntimeError("not enough available memory to start a worker; nothing was run")
    base = scratch_base or Path(tempfile.gettempdir())
    base.mkdir(parents=True, exist_ok=True)

    def note(event: str, **fields: object) -> None:
        if report is None:
            return
        try:
            report(event, **fields)
        except Exception as error:  # telemetry must not change an outcome
            print(f"job event {event} dropped: {type(error).__name__}", file=sys.stderr)

    def failed(job: Job, attempt: int, run: Path | None, status_: str, **fields: object) -> None:
        note(
            "stage.failed",
            stage=job.id,
            attempt=attempt,
            run_dir=str(run) if run else None,
            failure_class="infrastructure" if status_ == "over_budget" else "processing",
            final_status=status_,
            **fields,
        )

    note("run.started", jobs=len(todo), workers=workers)

    def execute(job: Job) -> None:
        verdict = resource_guard.evaluate(
            shutil.disk_usage(base).free,
            ram(),
            budget.min_free_disk_gb,
            budget.min_available_ram_gb,
        )
        if not verdict.ok:
            status[job.id] = "deferred"
            _append(ledger, {"id": job.id, "status": "deferred", "reasons": list(verdict.reasons)})
            note(
                "stage.retrying",
                stage=job.id,
                failure_class="infrastructure",
                final_status="deferred",
                reasons=list(verdict.reasons),
            )
            return
        area = scratch.create(scratch_base, job.id)
        attempt = attempts(ledger, job.id) + 1
        run = None
        if job.run_dir is not None:
            run = job.run_dir / f"attempt-{attempt}"
            run.mkdir(parents=True)
        began = time.monotonic()
        span = getattr(report, "span", None)
        #: the attempt's trace id, read inside its span: the outcome is reported after the span ends
        traced: dict[str, object] = {}
        try:
            with span("jobs.job", stage=job.id, attempt=attempt) if span else nullcontext():
                # inside the span, so the record carries the trace of the attempt
                if ids := getattr(report, "ids", None):
                    traced = {k: v for k, v in ids().items() if k == "trace_id"}
                note(
                    "stage.started",
                    stage=job.id,
                    attempt=attempt,
                    run_dir=str(run) if run else None,
                )
                outcome = scratch.run_bounded(
                    [token.replace("{run_dir}", str(run)) for token in job.command]
                    if run
                    else list(job.command),
                    area,
                    int(budget.scratch_budget_gb * GIB),
                    keep_on_success,
                    keep_on_failure,
                    poll_seconds,
                    environment={
                        **({"ETLB_RUN_DIR": str(run)} if run else {}),
                        **(
                            inherited()
                            if (inherited := getattr(report, "environment", None))
                            else {}
                        ),
                    },
                )
        except OSError as error:  # the command could not even be started
            status[job.id] = "failed"
            if run:
                run_seal.seal(run, "failed", str(error))
                note(
                    "artifact.written",
                    stage=job.id,
                    attempt=attempt,
                    run_dir=str(run),
                    kind="seal",
                )
            _append(
                ledger,
                {
                    "id": job.id,
                    "status": "failed",
                    "attempt": attempt,
                    "error": str(error),
                    "scratch_kept": str(area),
                    "run_dir": str(run) if run else None,
                },
            )
            failed(job, attempt, run, "failed", error_type=type(error).__name__, **traced)
            return
        result = (
            "ok"
            if outcome.returncode == 0
            else ("over_budget" if outcome.over_budget else "failed")
        )
        status[job.id] = result
        if run:
            run_seal.seal(
                run, "ok" if result == "ok" else "failed", "" if result == "ok" else result
            )
            note("artifact.written", stage=job.id, attempt=attempt, run_dir=str(run), kind="seal")
        _append(
            ledger,
            {
                "id": job.id,
                "status": result,
                "attempt": attempt,
                "run_dir": str(run) if run else None,
                "returncode": outcome.returncode,
                "peak_bytes": outcome.peak_bytes,
                "scratch_kept": str(outcome.scratch) if outcome.kept else None,
            },
        )
        measured = {
            "duration_s": round(time.monotonic() - began, 3),
            "peak_scratch_bytes": outcome.peak_bytes,
            "returncode": outcome.returncode,
        }
        if result == "ok":
            note(
                "stage.completed",
                stage=job.id,
                attempt=attempt,
                run_dir=str(run) if run else None,
                **measured,
                **traced,
            )
        else:
            failed(job, attempt, run, result, **measured, **traced)

    pool = ThreadPoolExecutor(max_workers=max(workers, 1))
    futures = [pool.submit(execute, job) for job in todo]
    try:
        for future in futures:
            future.result()
    except KeyboardInterrupt:
        for future in futures:
            future.cancel()
        raise
    finally:
        pool.shutdown(wait=True)
    bad = sorted(k for k, v in status.items() if v != "ok")
    note("run.failed" if bad else "run.completed", jobs=len(status), not_ok=bad)
    return status


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--runs-dir", type=Path, help="seal each job under RUNS_DIR/<id>/attempt-N")
    parser.add_argument(
        "--events", type=Path, help="append job events to this file (off by default)"
    )
    parser.add_argument("command_file", type=Path)
    args = parser.parse_args(argv)
    settings = load(args.root, args.env)
    lines = [ln for ln in args.command_file.read_text().splitlines() if ln.strip()]
    jobs = [
        Job(
            f"{i:04d}",
            tuple(shlex.split(line)),
            args.runs_dir / f"{i:04d}" if args.runs_dir else None,
        )
        for i, line in enumerate(lines)
    ]
    result = run_jobs(
        jobs,
        args.ledger,
        settings.resources,
        Path(settings.scratch_dir) if settings.scratch_dir else None,
        settings.keep_scratch_on_success,
        settings.keep_scratch_on_failure,
        report=event_reporter(args.events, args.ledger.stem) if args.events else None,
    )
    bad = {k: v for k, v in result.items() if v != "ok"}
    print(f"{len(result)} run, {len(bad)} not ok: {bad}" if bad else f"{len(result)} run, all ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
