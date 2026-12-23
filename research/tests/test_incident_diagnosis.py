"""Correlation, root-cause families, prediction and console records (#356, #360, #361, #363)."""

import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import incident_diagnosis as d  # noqa: E402

GOLDEN = Path(__file__).parent / "golden" / "incident" / "diagnosis.json"


def view(**kinds):
    empty = {k: [] for k in ("logs", "spans", "metrics", "data_quality", "context")}
    return empty | kinds


def test_signals_are_the_departures_from_a_healthy_run_in_time_order():
    log = {"episode_id": "e", "timestamp": 5, "event": "stage.failed", "stage": "load"}
    found = d.signals(
        view(
            logs=[log, dict(log), {**log, "event": "run.completed"},
                  {**log, "event": "stage.retrying", "timestamp": 1, "stage": "ingest"}],
            spans=[{"episode_id": "e", "timestamp": 3, "status_error": True,
                    "span_name": "a.b.transform"},
                   {"episode_id": "e", "timestamp": 3, "status_error": False, "span_name": "x.y"}],
            metrics=[{"episode_id": "e", "timestamp": 4, "retries": 3, "mem_pct": 75.0,
                      "duration_s": 19, "null_fraction": 9}],
            data_quality=[{"episode_id": "f", "timestamp": 2, "schema_drift_columns": 1,
                           "duplicate_fraction": 0.04}],
        )
    )  # fmt: skip
    assert [(s["t"], s["modality"], s["name"], s["stage"]) for s in found["e"]] == [
        (1, "logs", "stage.retrying", "ingest"),
        (3, "traces", "span.error", "transform"),
        (4, "metrics", "duration_s", None),
        (4, "metrics", "retries", None),
        (5, "logs", "stage.failed", "load"),
    ]
    assert [s["name"] for s in found["f"]] == ["schema_drift_columns"]


def test_candidates_abstain_when_nothing_scores_or_two_are_too_close():
    assert d.ranked({}) == {"status": "insufficient_evidence", "candidates": []}
    assert d.ranked({"a": 0.0}) == {"status": "insufficient_evidence", "candidates": []}
    assert d.ranked({"a": 0.5})["status"] == "diagnosed"
    close = d.ranked({"b": 0.5, "a": 0.55, "c": 0.3, "d": 0.2})
    assert close["status"] == "insufficient_evidence"
    assert close["candidates"] == [
        {"cause": "a", "score": 0.55},
        {"cause": "b", "score": 0.5},
        {"cause": "c", "score": 0.3},
    ]
    assert d.ranked({"a": 0.9, "b": 0.8})["status"] == "diagnosed"


def healthy(**changes):
    row = {
        "data_quality": dict.fromkeys(
            ("null_fraction", "duplicate_fraction", "schema_drift_columns",
             "constraint_fail_rate", "freshness_lag_s", "psi_numeric_shift"), 0.0),
        "metrics": dict.fromkeys(("retries", "mem_pct", "duration_s"), 0.0),
        "traces": {"span_error": 0.0},
    }  # fmt: skip
    for key, value in changes.items():
        for group in row.values():
            if key in group:
                group[key] = value
    return row


@pytest.mark.parametrize("kind,group,name,limit,weight", d.RULES)
def test_each_rule_fires_only_above_its_limit(kind, group, name, limit, weight):
    assert kind not in [c["cause"] for c in d.by_rules(healthy(**{name: limit}))["candidates"]]
    found = d.by_rules(healthy(**{name: limit * 1.01 + 0.001}))["candidates"]
    assert {"cause": kind, "score": weight} in found


def test_the_located_stage_is_the_most_upstream_one_that_did_not_signal_late():
    s = [{"t": 5, "stage": "load"}, {"t": 2, "stage": "validate"}, {"t": 1, "stage": None},
         {"t": 1, "stage": "other"}]  # fmt: skip
    assert d.by_topology(s) == "validate" == d.by_causal_graph(s)
    late = [{"t": 1, "stage": "load"}, {"t": 2, "stage": "ingest"}]
    assert d.by_topology(late) == "ingest" and d.by_causal_graph(late) is None
    assert d.by_topology([]) is None and d.by_causal_graph([{"t": 1, "stage": None}]) is None


def test_log_lines_of_real_runs_become_console_records(tmp_path):
    def line(second, event, run, **fields):
        stamp = f"2026-12-23T10:00:{second:02d}.000Z"
        return json.dumps({"timestamp": stamp, "event": event, "pipeline_run_id": run, **fields})

    path = tmp_path / "run.log"
    path.write_text(
        "\n".join(
            [
                "not json",
                json.dumps({"event": "stage.failed", "pipeline_run_id": "no-time"}),
                json.dumps({"timestamp": "2026-12-23T10:00:00Z", "event": "run.failed"}),
                line(1, "data.profiled", "r1"),
                line(2, "stage.failed", "r1", stage="dbt", failure_class="processing",
                     trace_id="t1"),
                line(3, "run.failed", "r1", failure_class="processing", trace_id="t1"),
                line(4, "incident.diagnosed", "r1"),
                line(50, "stage.failed", "r2", stage="load", failure_class="infrastructure",
                     transient=True),
                line(51, "run.failed", "r2", failure_class="infrastructure", transient=True),
                line(59, "run.completed", "r2"),
            ]
        )
    )  # fmt: skip
    events = d.log_events([path])
    assert [(e["event"], e["dag_run_id"]) for e in events][:2] == [
        ("data.profiled", "r1"),
        ("stage.failed", "r1"),
    ]
    assert len(events) == 6 and events[1]["timestamp"] - events[0]["timestamp"] == 10**9
    first, second = d.from_logs([path])
    assert first == {
        "event": "incident.diagnosed",
        "level": "warning",
        "incident_id": first["incident_id"],
        "pipeline_run_id": "r1",
        "trace_id": "t1",
        "observed_ns": events[1]["timestamp"],
        "component": "dbt",
        "status": "diagnosed",
        "leading_cause": "failure",
        "candidates": "failure=0.8",
        "evidence": "run.failed stage.failed",
        "data_checks": "data.profiled",
        "recovery": "not recovered",
        "advice": d.LIVE_ADVICE["failure"],
        "model_version": "rules of research/root_cause.py",
        "provenance": d.PROVENANCE,
    }
    assert (second["trace_id"], second["recovery"], second["data_checks"]) == ("", "recovered", "")
    assert second["status"] == "insufficient_evidence"
    assert (second["leading_cause"], second["advice"]) == ("undetermined", d.ABSTAIN_ADVICE)


def test_advice_covers_every_named_cause_and_never_runs_anything():
    assert set(d.ADVICE) | {"relational_integrity_failure"} >= {r[0] for r in d.RULES}
    assert set(d.LIVE_ADVICE) == set(d.root_cause.CAUSES) | {"data_quality_check"}
    for text in [*d.ADVICE.values(), *d.LIVE_ADVICE.values(), d.ABSTAIN_ADVICE]:
        assert text.endswith(".") and not any(w in text for w in ("$", "`", "sudo", "restart"))


def rounded(value):
    if isinstance(value, dict):
        return {k: rounded(v) for k, v in value.items()
                if k not in ("ms_per_run", "version", "model_version", "cost",
                             "detection_latency_s")}  # fmt: skip
    if isinstance(value, list):
        return [rounded(v) for v in value]
    return round(value, 3) if isinstance(value, float) else value


def test_the_analysis_of_a_generated_corpus(tmp_path, capsys):
    log = tmp_path / "shared.log"
    log.write_text("kept\n")
    assert d.main(["--out", str(tmp_path / "o"), "--log", str(log)]) == 0
    report = json.loads((tmp_path / "o" / "diagnosis.json").read_text())
    lines = [json.loads(x) for x in (tmp_path / "o" / "incidents.jsonl").read_text().splitlines()]
    assert log.read_text() == "kept\n" + (tmp_path / "o" / "incidents.jsonl").read_text()
    assert json.loads(capsys.readouterr().out) == {
        "incidents": len(lines),
        "serving": report["serving"],
    }
    assert report["serving"]["source"] == "fallback"  # an empty registry serves the written rules
    found = rounded({"report": report, "first": lines[:3], "incidents": len(lines)})
    if os.environ.get("REGENERATE_GOLDEN"):
        GOLDEN.write_text(json.dumps(found, indent=1, sort_keys=True) + "\n")
    assert found == json.loads(GOLDEN.read_text())
    assert not report["leakage_findings"]
    assert [x["observed_ns"] for x in lines] == sorted(x["observed_ns"] for x in lines)
    again = tmp_path / "logs"
    assert d.main(["--out", str(again), "--from-logs", str(log)]) == 0
    assert (again / "incidents.jsonl").read_text() == "" and not (again / "diagnosis.json").exists()


def test_a_refused_delivery_is_named_from_its_failure_class(tmp_path):
    path = tmp_path / "dq.log"
    event = {"timestamp": "2026-12-23T10:00:00Z", "event": "stage.failed", "stage": "partner_file",
             "failure_class": "data_quality", "pipeline_run_id": "r"}  # fmt: skip
    path.write_text(json.dumps(event) + "\n")
    (record,) = d.from_logs([path])
    assert (record["status"], record["leading_cause"]) == ("diagnosed", "data_quality_check")
    assert record["advice"] == "Read the rows the named check refused before reloading."
    assert record["evidence"] == "stage.failed" and record["component"] == "partner_file"
