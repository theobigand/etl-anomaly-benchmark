"""Bounded scratch space and a bounded command runner.

A job gets its own scratch directory (``TMPDIR`` for the command), a size budget that is polled
while the command runs, and a retention rule: a successful job's scratch is removed, a failed or
over-budget job's scratch is kept for diagnosis. Only directories this module created are removed,
recognised by a marker file. Nothing else is ever deleted.

Usage: python -m tools.scratch [--env NAME] -- COMMAND [ARGS...]
"""

from __future__ import annotations

import argparse
import contextlib
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import IO

from contracts.resources import GIB
from tools import resource_guard
from tools.settings import load

MARKER = ".etlb-scratch"
PROTECTED = ("experiments/results", "verification/evidence", "data", "scientific-artifacts")


class ScratchError(Exception):
    pass


def size_of(path: Path) -> int:
    """Total bytes below ``path`` (symbolic links are not followed)."""
    total = 0
    for base, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += (Path(base) / name).lstat().st_size
            except OSError:
                continue
    return total


def create(base: Path | None, job: str) -> Path:
    """A fresh scratch directory below ``base`` (default: the system temporary directory)."""
    parent = base or Path(tempfile.gettempdir())
    parent.mkdir(parents=True, exist_ok=True)
    path = Path(tempfile.mkdtemp(prefix=f"etlb-{job}-", dir=parent))
    (path / MARKER).write_text(job + "\n")
    return path


def remove(path: Path) -> None:
    """Delete a scratch directory this module created; refuse anything else."""
    if not (path / MARKER).is_file():
        raise ScratchError(f"{path} was not created by tools.scratch; not removed")
    shutil.rmtree(path)


def bounded_copytree(src: Path, dst: Path, limit_bytes: int) -> None:
    """Copy a tree only if it fits the limit; refuse protected evidence directories wholesale."""
    resolved = src.resolve().as_posix()
    if any(resolved.endswith(p) or f"/{p}/" in resolved + "/" for p in PROTECTED):
        raise ScratchError(f"{src} holds protected evidence and is not copied into a workspace")
    size = size_of(src)
    if size > limit_bytes:
        raise ScratchError(
            f"{src} is {size / GIB:.2f} GiB, above the {limit_bytes / GIB:.2f} GiB limit"
        )
    shutil.copytree(src, dst)


def _stop(process: subprocess.Popen) -> None:
    """Terminate the command and every process it started (its own session), then force.

    The group gets SIGTERM, a grace period, then SIGKILL, even when the main process already
    exited: a descendant that ignores SIGTERM must not outlive the run.
    """
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    with contextlib.suppress(subprocess.TimeoutExpired):
        process.wait(timeout=10)
    time.sleep(0.2)
    with contextlib.suppress(ProcessLookupError):
        os.killpg(process.pid, signal.SIGKILL)
    process.wait()


@dataclass
class Outcome:
    returncode: int
    scratch: Path
    peak_bytes: int
    over_budget: bool
    kept: bool
    pid: int = 0
    timed_out: bool = False


def run_bounded(
    command: list[str],
    scratch: Path,
    budget_bytes: int,
    keep_on_success: bool = False,
    keep_on_failure: bool = True,
    poll_seconds: float = 1.0,
    *,
    cwd: Path | None = None,
    environment: dict[str, str] | None = None,
    stdout: IO[str] | int | None = None,
    stderr: IO[str] | int | None = None,
    timeout_seconds: float | None = None,
    on_start: Callable[[int], None] | None = None,
    stop_on_interrupt: bool = False,
) -> Outcome:
    """Run ``command`` with ``TMPDIR`` set to ``scratch``; stop it past its budget or timeout.

    ``environment`` extends the process environment (``TMPDIR`` always points at the scratch).
    ``on_start`` receives the process id as soon as the command exists, so a caller can record
    it before waiting. A timed-out or over-budget command is stopped with its whole process group.
    A failing ``on_start`` stops the command (an unrecorded process must not run on). With
    ``stop_on_interrupt`` an interrupt or any error while waiting also stops it; without it the
    command is left running, for a caller that records it and lets a later run take it over.
    """
    env = {**os.environ, **(environment or {}), "TMPDIR": str(scratch)}
    process = subprocess.Popen(
        command, env=env, cwd=cwd, stdout=stdout, stderr=stderr, start_new_session=True
    )
    if on_start is not None:
        try:
            on_start(process.pid)
        except BaseException:
            _stop(process)
            raise
    started = time.monotonic()
    peak, over, late = 0, False, False
    try:
        while process.poll() is None:
            peak = max(peak, size_of(scratch))
            if peak > budget_bytes:
                over = True
                _stop(process)
                break
            if timeout_seconds is not None and time.monotonic() - started > timeout_seconds:
                late = True
                _stop(process)
                break
            time.sleep(poll_seconds)
    except BaseException:
        if stop_on_interrupt:
            _stop(process)
        raise
    code = process.wait()
    peak = max(peak, size_of(scratch))
    failed = over or late or code != 0
    keep = keep_on_failure if failed else keep_on_success
    if not keep:
        remove(scratch)
    return Outcome(1 if over or late else code, scratch, peak, over, keep, process.pid, late)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("a command is required after --")
    settings = load(args.root, args.env)
    budget = settings.resources
    verdict = resource_guard.evaluate(
        shutil.disk_usage(args.root).free,
        resource_guard.available_ram(),
        budget.min_free_disk_gb,
        budget.min_available_ram_gb,
    )
    for reason in verdict.reasons:
        print(f"refuse: {reason}", file=sys.stderr)
    if not verdict.ok:
        return 1
    scratch = create(
        Path(settings.scratch_dir) if settings.scratch_dir else None, Path(command[0]).name
    )
    outcome = run_bounded(
        command,
        scratch,
        int(budget.scratch_budget_gb * GIB),
        settings.keep_scratch_on_success,
        settings.keep_scratch_on_failure,
    )
    state = "over budget" if outcome.over_budget else ("failed" if outcome.returncode else "ok")
    where = f", scratch kept at {outcome.scratch}" if outcome.kept else ""
    print(f"bounded run: {state}, peak {outcome.peak_bytes / GIB:.3f} GiB{where}", file=sys.stderr)
    return outcome.returncode


if __name__ == "__main__":
    raise SystemExit(main())
