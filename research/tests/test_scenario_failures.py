"""Every failure scenario is seen, recovered and left stable (#353)."""

import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
pytest.importorskip("duckdb")
pytest.importorskip("pyarrow")
import incident_correlation  # noqa: E402
import obs_events  # noqa: E402
import scenario as sc  # noqa: E402
import scenario_failures as sf  # noqa: E402

DATA = sc.generate(1, 300)
FAILED = ["run.started", "stage.failed", "run.completed"]
#: scenario -> (what was seen, events, incidents, retried)
EXPECTED = {
    "source_unavailable": (
        "retried",
        ["run.started", "stage.retrying", "stage.completed", "run.completed"],
        0,
        True,
    ),
    "schema_change": ("refused", FAILED, 1, False),
    "missing_events": (None, FAILED, 1, False),
    "duplicate_events": ("tolerated", ["run.started", "run.completed"], 0, False),
    "late_events": ("tolerated", ["run.started", "run.completed"], 0, False),
    "invalid_reference": ("1 quarantined", FAILED, 1, False),
    "transformation_failure": ("failed", FAILED, 1, False),
    "crash_before_commit": ("failed", FAILED, 1, False),
    "memory_pressure": ("OutOfMemoryException", FAILED, 1, False),
    "warehouse_load_failure": ("failed", FAILED, 1, False),
}
#: scenario -> what failed or was retried: stage, class, attempt, message
FAILURES = {
    "source_unavailable": [["acquire", "infrastructure", 1, "retrying"]],
    "schema_change": [
        [
            "partner_file",
            "data_quality",
            1,
            "partner file schema changed: ['order_id', 'transporter', 'shipped_at']",
        ]
    ],
    "invalid_reference": [["contract", "data_quality", 1, "1 orders quarantined"]],
    "transformation_failure": [["transform", "processing", 1, "mart query failed"]],
    "crash_before_commit": [["load", "infrastructure", 1, "disk write failed"]],
    "memory_pressure": [["transform", "infrastructure", 1, "OutOfMemoryException"]],
    "warehouse_load_failure": [["warehouse_load", "infrastructure", 1, "disk write failed"]],
}


def test_every_scenario_is_covered_here():
    assert sorted(EXPECTED) == sorted(sf.SCENARIOS)


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_a_scenario_is_seen_recovered_stable_and_reproducible(name, tmp_path):
    seen, events, incidents, retried = EXPECTED[name]
    record = sf.run_scenario(name, DATA, tmp_path)
    again = sf.run_scenario(name, DATA, tmp_path)
    varying = ("seconds", "recovery_seconds", "telemetry")
    assert {k: v for k, v in record.items() if k not in varying} == {
        k: v for k, v in again.items() if k not in varying
    }
    # the existing incident grouping, run over the reported telemetry, is the investigation
    assert len(incident_correlation.group(record["telemetry"])) == incidents
    assert [e["event"] for e in record["telemetry"]] == events
    if seen is None:
        orphans = int(record["detected"].split()[0])
        assert record["detected"] == f"{orphans} orphan statuses" and orphans > 0
        assert record["failures"] == [
            ["reconcile", "data_quality", 1, f"{orphans} orders without content"]
        ]
    else:
        assert record["detected"] == seen
    assert record["scenario"] == name
    assert record["events"] == events
    assert record["retried"] == retried
    assert record["recovered"] and record["stable"]
    if seen is not None:
        assert record["failures"] == FAILURES.get(name, [])
    assert 0 <= record["seconds"] < 60
    if any(e in events for e in ("stage.failed", "stage.retrying")):
        assert 0 <= record["recovery_seconds"] <= record["seconds"] + 0.1
    else:
        assert record["recovery_seconds"] is None


def test_recovery_time_runs_from_the_first_failure_to_the_completed_run():
    def event(name, seconds):
        return {"event": name, "timestamp": int(seconds * 1e9)}

    events = [event("run.started", 1), event("stage.retrying", 2), event("stage.failed", 3)]
    done = [*events, event("run.completed", 4.5)]
    assert sf.recovery_seconds(done, True) == 2.5
    assert sf.recovery_seconds(done, False) is None
    assert sf.recovery_seconds(events, True) is None
    assert sf.recovery_seconds([event("run.started", 1), event("run.completed", 2)], True) is None


def test_a_scenario_that_does_not_recover_is_reported(tmp_path, monkeypatch):
    monkeypatch.setitem(
        sf.SCENARIOS, "duplicate_events", lambda run: {"detected": "x", "result": {}}
    )
    record = sf.run_scenario("duplicate_events", DATA, tmp_path)
    assert record["recovered"] is False and record["stable"] is False
    assert record["events"] == ["run.started", "run.failed"]
    assert len(incident_correlation.group(record["telemetry"])) == 1
    monkeypatch.delenv("PG_DSN", raising=False)
    assert sf.main(["--out", str(tmp_path / "cli"), "--orders", "300"]) == 1


def test_the_capture_is_removed_and_reads_only_events():
    handlers, level = list(sf.LOG.handlers), sf.LOG.level
    with sf.captured() as events:
        sf.LOG.warning("free text")
        with obs_events.bind(pipeline_run_id="r1"):
            obs_events.emit(sf.LOG, "run.started")
    assert sf.LOG.handlers == handlers and sf.LOG.level == level
    assert [sorted(e) for e in events] == [["event", "pipeline_run_id", "timestamp"]]
    assert events[0]["timestamp"] > 10**18


def test_a_report_without_a_database_says_so(tmp_path, monkeypatch):
    monkeypatch.delenv("PG_DSN", raising=False)
    assert sf.main(["--out", str(tmp_path), "--orders", "300"]) == 0
    report = json.loads((tmp_path / "failures.json").read_text())
    assert report["database_scenarios"] == "not run: no PostgreSQL"
    assert report["passed"] is True
    assert (report["seed"], report["orders"]) == (1, 300)
    assert report["evidence_class"] == "synthetic operational scenario"
    assert [r["scenario"] for r in report["scenarios"]] == list(sf.SCENARIOS)


@pytest.mark.skipif(not os.environ.get("PG_DSN"), reason="PG_DSN is not set")
def test_the_database_scenarios_against_a_server(tmp_path):
    report = sf.run_all(tmp_path, 1, 300, os.environ["PG_DSN"])
    assert report["passed"] and report["database_scenarios"] == "run"
    seen = {
        r["scenario"]: (
            r["detected"],
            r["retried"],
            len(incident_correlation.group(r["telemetry"])),
        )
        for r in report["scenarios"]
    }
    assert seen["database_outage"] == ("connected on attempt 2", True, 0)
    assert seen["lock_contention"] == ("succeeded after release", True, 0)
    assert seen["constraint_violation"] == ("refused", False, 1)
