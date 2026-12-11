"""Run a list of commands with bounded workers, bounded scratch and a resumable ledger.

Workers come from ``ResourceBudget.workers_for`` (cores, memory above the floor, configured cap).
Each job runs through ``tools.scratch.run_bounded`` in its own scratch directory. Every finished
job is appended to a JSON-lines ledger; a job whose last ledger entry is ``ok`` is skipped on the
next call, so an interrupted campaign resumes without redoing finished work. A job refused for
lack of disk or memory is recorded as ``deferred`` and runs on a later call. Ctrl-C stops
submitting new jobs, lets running ones finish and leaves the ledger consistent.

Usage: python -m tools.jobs [--env NAME] --ledger FILE -- COMMAND_FILE   (one command per line)
"""

from __future__ import annotations

import argparse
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
from tools import resource_guard, scratch
from tools.settings import load


@dataclass(frozen=True)
class Job:
    id: str
    command: tuple[str, ...]


def finished(ledger: Path) -> set[str]:
    """Identifiers whose last ledger entry is a success."""
    state: dict[str, str] = {}
    if ledger.is_file():
        for line in ledger.read_text().splitlines():
            if line.strip():
                entry = json.loads(line)
                state[entry["id"]] = entry["status"]
    return {job for job, status in state.items() if status == "ok"}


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
) -> dict[str, str]:
    """Run the jobs not yet finished; return the status of each job of this call."""
    todo = [job for job in jobs if job.id not in finished(ledger)]
    workers = budget.workers_for(ram(), cpus or os.cpu_count() or 1)
    if todo and workers == 0:
        raise RuntimeError("not enough available memory to start a worker; nothing was run")
    status: dict[str, str] = {}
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
        try:
            outcome = scratch.run_bounded(
                list(job.command),
                area,
                int(budget.scratch_budget_gb * GIB),
                keep_on_success,
                keep_on_failure,
                poll_seconds,
            )
        except OSError as error:  # the command could not even be started
            status[job.id] = "failed"
            _append(
                ledger,
                {"id": job.id, "status": "failed", "error": str(error), "scratch_kept": str(area)},
            )
            return
        result = (
            "ok"
            if outcome.returncode == 0
            else ("over_budget" if outcome.over_budget else "failed")
        )
        status[job.id] = result
        _append(
            ledger,
            {
                "id": job.id,
                "status": result,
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
    parser.add_argument("command_file", type=Path)
    args = parser.parse_args(argv)
    settings = load(args.root, args.env)
    lines = [ln for ln in args.command_file.read_text().splitlines() if ln.strip()]
    jobs = [Job(f"{i:04d}", tuple(shlex.split(line))) for i, line in enumerate(lines)]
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
