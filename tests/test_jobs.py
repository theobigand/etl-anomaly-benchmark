"""Bounded, resumable job runner (tools/jobs.py)."""

from __future__ import annotations

import contextlib
import json
import logging
import shlex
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


SMALL = {
    "ETLB_RESOURCES__MIN_FREE_DISK_GB": "0.001",
    "ETLB_RESOURCES__MIN_AVAILABLE_RAM_GB": "0.05",
    "ETLB_RESOURCES__WORKER_MEMORY_GB": "0.05",
    "ETLB_RESOURCES__SCRATCH_BUDGET_GB": "1",
}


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
        batch = [jobs.Job(str(i), py(f"pass  # {i}")) for i in range(8)]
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


def test_a_duplicate_command_runs_once_and_is_recorded_as_duplicate(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    batch = [jobs.Job("a", py("pass")), jobs.Job("b", py("pass")), jobs.Job("c", py("print(1)"))]
    result = jobs.run_jobs(
        batch, ledger, BUDGET, tmp_path / "s", ram=ram(8), cpus=4, poll_seconds=0.05
    )
    assert result == {"a": "ok", "b": "duplicate", "c": "ok"}
    dup = [e for e in entries(ledger) if e["status"] == "duplicate"]
    assert dup == [{"id": "b", "status": "duplicate", "of": "a", "attempt": 1}]
    assert jobs.finished(ledger) == {"a", "c"}


def test_duplicate_job_ids_are_refused(tmp_path):
    batch = [jobs.Job("a", py("pass")), jobs.Job("a", py("print(1)"))]
    with pytest.raises(ValueError, match="duplicate job id"):
        jobs.run_jobs(batch, tmp_path / "l.jsonl", BUDGET, tmp_path / "s", ram=ram(8), cpus=4)


def test_attempts_are_numbered_and_a_job_stops_after_max_attempts(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    batch = [jobs.Job("bad", py("import sys; sys.exit(3)"))]
    for expected in ("failed", "failed", "gave_up"):
        got = jobs.run_jobs(
            batch,
            ledger,
            BUDGET,
            tmp_path / "s",
            ram=ram(8),
            cpus=4,
            poll_seconds=0.05,
            max_attempts=2,
        )
        assert got == {"bad": expected}
    assert [e["attempt"] for e in entries(ledger) if e["status"] == "failed"] == [1, 2]
    assert jobs.finished(ledger) == set()


def test_deferred_runs_do_not_use_up_attempts(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    full_disk = ResourceBudget(10**9, 1, 3, 1, 0.001)
    got = jobs.run_jobs(
        [jobs.Job("a", py("pass"))],
        ledger,
        full_disk,
        tmp_path / "s",
        ram=ram(8),
        cpus=4,
        max_attempts=1,
    )
    assert got == {"a": "deferred"}
    assert jobs.attempts(ledger, "a") == 0


def test_kill_and_resume_gives_one_ok_attempt_per_job(tmp_path):
    import os
    import signal
    import subprocess

    ledger = tmp_path / "ledger.jsonl"
    commands = tmp_path / "commands.txt"
    commands.write_text(
        "\n".join(
            f"{shlex.quote(sys.executable)} -c 'import time; time.sleep({0.3 + i / 10})'"
            for i in range(6)
        )
    )
    (tmp_path / "config").mkdir()
    root = Path(__file__).resolve().parents[1]
    cmd = [
        sys.executable,
        "-m",
        "tools.jobs",
        "--root",
        str(root),
        "--ledger",
        str(ledger),
        str(commands),
    ]
    env = {**os.environ, **SMALL, "TMPDIR": str(tmp_path)}
    proc = subprocess.Popen(cmd, cwd=root, env=env, start_new_session=True)
    deadline = time.time() + 30
    while time.time() < deadline and not (ledger.is_file() and ledger.read_text().strip()):
        time.sleep(0.05)
    os.killpg(proc.pid, signal.SIGKILL)
    proc.wait()
    partial = {e["id"] for e in entries(ledger)}
    assert 0 < len(partial) < 6
    assert subprocess.run(cmd, cwd=root, env=env).returncode == 0
    ok = [e["id"] for e in entries(ledger) if e["status"] == "ok"]
    assert sorted(ok) == [f"{i:04d}" for i in range(6)]
    assert len(ok) == len(set(ok))


def test_a_job_with_a_run_dir_ends_sealed_and_every_attempt_keeps_its_own_directory(tmp_path):
    from tools import run_seal

    ledger = tmp_path / "ledger.jsonl"
    marker = tmp_path / "attempt"
    write = (
        "import os,pathlib,sys; d=pathlib.Path(os.environ['ETLB_RUN_DIR']); "
        "(d/'out.txt').write_text('x'); "
        f"p=pathlib.Path({str(marker)!r}); "
        "sys.exit(0 if p.exists() else (p.write_text('x'), 1)[1])"
    )
    batch = [jobs.Job("r", py(write), run_dir=tmp_path / "runs" / "r")]
    first = jobs.run_jobs(
        batch, ledger, BUDGET, tmp_path / "s", ram=ram(8), cpus=4, poll_seconds=0.05
    )
    second = jobs.run_jobs(
        batch, ledger, BUDGET, tmp_path / "s", ram=ram(8), cpus=4, poll_seconds=0.05
    )
    assert (first, second) == ({"r": "failed"}, {"r": "ok"})
    one, two = tmp_path / "runs" / "r" / "attempt-1", tmp_path / "runs" / "r" / "attempt-2"
    assert json.loads((one / run_seal.STATUS).read_text())["status"] == "failed"
    assert json.loads((two / run_seal.STATUS).read_text())["status"] == "ok"
    assert run_seal.verify(one) == [] and run_seal.verify(two) == []
    assert [e["run_dir"] for e in entries(ledger)] == [str(one), str(two)]


def test_a_job_that_cannot_start_still_ends_sealed_failed(tmp_path):
    from tools import run_seal

    batch = [jobs.Job("m", ("/nonexistent/binary",), run_dir=tmp_path / "runs" / "m")]
    got = jobs.run_jobs(
        batch, tmp_path / "l", BUDGET, tmp_path / "s", ram=ram(8), cpus=4, poll_seconds=0.05
    )
    assert got == {"m": "failed"}
    status = json.loads((tmp_path / "runs" / "m" / "attempt-1" / run_seal.STATUS).read_text())
    assert status["status"] == "failed"


def test_the_command_line_seals_runs_under_runs_dir(tmp_path, monkeypatch):
    for key, value in SMALL.items():
        monkeypatch.setenv(key, value)
    from tools import run_seal

    commands = tmp_path / "c.txt"
    commands.write_text(f"{shlex.quote(sys.executable)} -c pass\n")
    root = Path(__file__).resolve().parents[1]
    argv = ["--root", str(root), "--ledger", str(tmp_path / "l"), "--runs-dir", str(tmp_path / "r")]
    assert jobs.main([*argv, str(commands)]) == 0
    assert run_seal.verify(tmp_path / "r" / "0000" / "attempt-1") == []


def test_run_dir_placeholder_in_the_command_is_replaced_by_the_attempt_directory(tmp_path):
    from tools import run_seal

    code = "import sys, pathlib; pathlib.Path(sys.argv[1], 'out.txt').write_text('x')"
    batch = [
        jobs.Job("p", (sys.executable, "-c", code, "{run_dir}"), run_dir=tmp_path / "runs" / "p")
    ]
    got = jobs.run_jobs(
        batch, tmp_path / "l", BUDGET, tmp_path / "s", ram=ram(8), cpus=4, poll_seconds=0.05
    )
    attempt = tmp_path / "runs" / "p" / "attempt-1"
    assert got == {"p": "ok"} and (attempt / "out.txt").read_text() == "x"
    assert run_seal.verify(attempt) == []


@pytest.fixture
def restored_logging():
    """``event_reporter`` configures the process-wide logging; later tests must not inherit it."""
    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    yield
    for handler in root.handlers[:]:
        if handler not in handlers:
            root.removeHandler(handler)
            handler.close()
    root.setLevel(level)
    logging.captureWarnings(False)


def test_events_follow_each_job_and_change_no_outcome(tmp_path, restored_logging):
    batch = [
        jobs.Job("a", py("pass"), tmp_path / "runs/a"),
        jobs.Job("b", py("raise SystemExit(3)")),
    ]

    def run(name, report):
        ledger = tmp_path / f"{name}.jsonl"
        status = jobs.run_jobs(
            batch if name == "one" else [jobs.Job(j.id, j.command) for j in batch],
            ledger,
            BUDGET,
            tmp_path / name,
            ram=ram(8),
            cpus=1,
            poll_seconds=0.05,
            report=report,
        )
        return status, [(e["id"], e["status"]) for e in entries(ledger)]

    events = tmp_path / "events.jsonl"
    reporter = jobs.event_reporter(events, "batch-1")
    spans = []

    @contextlib.contextmanager
    def span(name, **attributes):
        spans.append((name, attributes))
        yield

    reporter.span = span
    with_events = run("one", reporter)

    def broken(event, **fields):
        raise OSError("collector down")

    assert with_events == run("two", None) == run("three", broken)
    seen = [json.loads(line) for line in events.read_text().splitlines()]
    assert {e["pipeline_run_id"] for e in seen} == {"batch-1"}
    assert [(e["event"], e.get("stage")) for e in seen] == [
        ("run.started", None),
        ("stage.started", "a"),
        ("artifact.written", "a"),
        ("stage.completed", "a"),
        ("stage.started", "b"),
        ("stage.failed", "b"),
        ("run.failed", None),
    ]
    assert seen[1]["run_dir"] == seen[2]["run_dir"] == str(tmp_path / "runs/a/attempt-1")
    assert (seen[2]["kind"], seen[2]["run_dir"]) == ("seal", seen[1]["run_dir"])
    assert spans == [("jobs.job", {"stage": name, "attempt": 1}) for name in "ab"]
    assert (seen[5]["failure_class"], seen[5]["returncode"], seen[5]["attempt"]) == (
        "processing",
        3,
        1,
    )
    assert seen[3]["duration_s"] >= 0 and seen[3]["peak_scratch_bytes"] >= 0
    assert seen[6]["not_ok"] == ["b"]


def test_a_child_is_handed_the_run_and_trace_only_when_events_are_on(tmp_path, restored_logging):
    show = "import json,os; names = ('ETL_CORR_PIPELINE_RUN_ID', 'TRACEPARENT'); "
    show += "out = open(os.environ['ETLB_RUN_DIR'] + '/env', 'w'); "
    show += "json.dump([os.environ.get(n) for n in names], out)"
    reporter = jobs.event_reporter(tmp_path / "events.jsonl", "batch-7")
    reporter.environment = lambda: {"ETL_CORR_PIPELINE_RUN_ID": "batch-7", "TRACEPARENT": "t"}
    for name, report, expected in (("on", reporter, ["batch-7", "t"]), ("off", None, [None, None])):
        jobs.run_jobs(
            [jobs.Job("a", py(show), tmp_path / name)],
            tmp_path / f"{name}.jsonl",
            BUDGET,
            tmp_path / f"scratch-{name}",
            ram=ram(8),
            cpus=1,
            poll_seconds=0.05,
            report=report,
        )
        seen = json.loads((tmp_path / name / "attempt-1" / "env").read_text())
        assert seen == expected


def test_the_reporter_names_its_batch_for_children(tmp_path, restored_logging):
    reporter = jobs.event_reporter(tmp_path / "events.jsonl", "batch-7")
    assert reporter.environment()["ETL_CORR_PIPELINE_RUN_ID"] == "batch-7"
