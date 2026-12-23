"""The outcome of a job carries the trace of its attempt, not only its start (#349)."""

import contextlib
import json
import sys
from dataclasses import replace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import jobs  # noqa: E402
from tools.settings import load  # noqa: E402


@pytest.mark.parametrize("code,event", [("0", "stage.completed"), ("1", "stage.failed")])
def test_outcome_events_keep_the_attempt_trace(tmp_path, code, event):
    bound = {}
    seen = []

    @contextlib.contextmanager
    def span(name, **attributes):
        bound["trace_id"] = "ab" * 16
        yield
        bound.clear()

    def report(name, **fields):
        seen.append((name, fields))

    report.span, report.ids = span, lambda: dict(bound)
    budget = load(ROOT, None).resources
    budget = replace(budget, min_free_disk_gb=0.001, min_available_ram_gb=0.001)
    job = jobs.Job("0000", (sys.executable, "-c", f"raise SystemExit({code})"), None)
    jobs.run_jobs([job], tmp_path / "l.jsonl", budget, tmp_path / "s", False, False, report=report)
    (fields,) = [f for name, f in seen if name == event]
    assert fields["trace_id"] == "ab" * 16


def test_the_real_reporter_writes_the_trace_of_a_finished_job(tmp_path):
    report = jobs.event_reporter(tmp_path / "events.log", "batch")
    report("stage.completed", stage="0000", attempt=1, trace_id="cd" * 16)
    (line,) = (tmp_path / "events.log").read_text().splitlines()
    record = json.loads(line)
    assert (record["trace_id"], record["pipeline_run_id"]) == ("cd" * 16, "batch")
