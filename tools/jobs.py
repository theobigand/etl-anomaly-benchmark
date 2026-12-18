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
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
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
) -> dict[str, str]:
    """Run the jobs not yet finished; return the status of each job of this call.

    A job whose command equals an earlier job's is recorded as ``duplicate`` and not run. A job
    that already used ``max_attempts`` attempts is reported ``gave_up`` and not run again.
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
            return
        area = scratch.create(scratch_base, job.id)
        attempt = attempts(ledger, job.id) + 1
        run = None
        if job.run_dir is not None:
            run = job.run_dir / f"attempt-{attempt}"
            run.mkdir(parents=True)
        try:
            outcome = scratch.run_bounded(
                [token.replace("{run_dir}", str(run)) for token in job.command]
                if run
                else list(job.command),
                area,
                int(budget.scratch_budget_gb * GIB),
                keep_on_success,
                keep_on_failure,
                poll_seconds,
                environment={"ETLB_RUN_DIR": str(run)} if run else None,
            )
        except OSError as error:  # the command could not even be started
            status[job.id] = "failed"
            if run:
                run_seal.seal(run, "failed", str(error))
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
    return status


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--runs-dir", type=Path, help="seal each job under RUNS_DIR/<id>/attempt-N")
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
    )
    bad = {k: v for k, v in result.items() if v != "ok"}
    print(f"{len(result)} run, {len(bad)} not ok: {bad}" if bad else f"{len(result)} run, all ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
