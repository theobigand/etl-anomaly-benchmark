"""Bounded, resumable job runner (tools/jobs.py)."""

from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path

import pytest

from contracts.resources import GIB, ResourceBudget
from tools import jobs

BUDGET = ResourceBudget(
    min_free_disk_gb=0.001,
    min_available_ram_gb=1,
    max_workers=3,
    worker_memory_gb=1,
    scratch_budget_gb=0.001,
)


def py(code: str) -> tuple[str, ...]:
    return (sys.executable, "-c", code)


def ram(gb: float):
    return lambda: int(gb * GIB)


def entries(ledger: Path) -> list[dict]:
    return [json.loads(line) for line in ledger.read_text().splitlines()]


def test_finished_jobs_are_skipped_on_resume_and_failures_are_retried(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    marker = tmp_path / "attempt"
    flaky = py(
        f"import pathlib,sys; p=pathlib.Path({str(marker)!r}); "
        "sys.exit(0 if p.exists() else (p.write_text('x'), 1)[1])"
    )
    batch = [jobs.Job("a", py("pass")), jobs.Job("b", flaky)]
    first = jobs.run_jobs(
        batch, ledger, BUDGET, tmp_path / "s", ram=ram(8), cpus=4, poll_seconds=0.05
    )
    assert first == {"a": "ok", "b": "failed"}
    second = jobs.run_jobs(
        batch, ledger, BUDGET, tmp_path / "s", ram=ram(8), cpus=4, poll_seconds=0.05
    )
    assert second == {"b": "ok"}
    assert sorted(e["status"] for e in entries(ledger)) == ["failed", "ok", "ok"]
    assert jobs.finished(ledger) == {"a", "b"}


def test_concurrency_never_exceeds_the_worker_count(tmp_path):
    peak, live, lock = 0, 0, threading.Lock()
    original = jobs.scratch.run_bounded

    def counting(*args, **kwargs):
        nonlocal peak, live
        with lock:
            live += 1
            peak = max(peak, live)
        time.sleep(0.15)
        try:
            return original(*args, **kwargs)
        finally:
            with lock:
                live -= 1

    jobs.scratch.run_bounded = counting
    try:
        batch = [jobs.Job(str(i), py("pass")) for i in range(8)]
        # 3.5 GB available, 1 GB floor, 1 GB per worker -> 2 workers although the cap is 3
        jobs.run_jobs(
            batch, tmp_path / "l", BUDGET, tmp_path / "s", ram=ram(3.5), cpus=8, poll_seconds=0.05
        )
    finally:
        jobs.scratch.run_bounded = original
    assert peak == 2


def test_no_memory_means_nothing_runs(tmp_path):
    with pytest.raises(RuntimeError, match="memory"):
        jobs.run_jobs(
            [jobs.Job("a", py("pass"))],
            tmp_path / "l",
            BUDGET,
            tmp_path / "s",
            ram=ram(1.5),
            cpus=4,
        )
    assert not (tmp_path / "l").exists()


def test_a_job_above_its_scratch_budget_is_stopped_with_its_children_and_kept(tmp_path):
    code = (
        "import os,subprocess,sys,time\n"
        "subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)'])\n"
        "open(os.environ['TMPDIR']+'/blob','wb').write(b'x'*3_000_000)\n"
        "time.sleep(60)\n"
    )
    ledger = tmp_path / "l"
    start = time.time()
    out = jobs.run_jobs(
        [jobs.Job("big", py(code))],
        ledger,
        BUDGET,
        tmp_path / "s",
        ram=ram(8),
        cpus=4,
        poll_seconds=0.05,
    )
    assert out == {"big": "over_budget"} and time.time() - start < 30
    entry = entries(ledger)[0]
    assert entry["peak_bytes"] >= 3_000_000 and Path(entry["scratch_kept"]).exists()


def test_a_job_is_deferred_when_free_disk_is_below_the_floor(tmp_path):
    strict = ResourceBudget(
        min_free_disk_gb=10**9,
        min_available_ram_gb=1,
        max_workers=2,
        worker_memory_gb=1,
        scratch_budget_gb=0.001,
    )
    out = jobs.run_jobs(
        [jobs.Job("a", py("pass"))], tmp_path / "l", strict, tmp_path, ram=ram(8), cpus=4
    )
    assert out == {"a": "deferred"} and jobs.finished(tmp_path / "l") == set()
    assert "free disk" in " ".join(entries(tmp_path / "l")[0]["reasons"])


def test_a_command_that_cannot_start_is_recorded_and_does_not_stop_the_others(tmp_path):
    batch = [jobs.Job("missing", ("/nonexistent/binary",)), jobs.Job("fine", py("pass"))]
    out = jobs.run_jobs(
        batch, tmp_path / "l", BUDGET, tmp_path / "s", ram=ram(8), cpus=4, poll_seconds=0.05
    )
    assert out == {"missing": "failed", "fine": "ok"}
    rows = {e["id"]: e for e in entries(tmp_path / "l")}
    assert "No such file" in rows["missing"]["error"] and rows["fine"]["status"] == "ok"
