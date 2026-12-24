"""Console records from the structured logs of real pipeline runs (#356, #363)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import incident_diagnosis as d  # noqa: E402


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
    assert set(d.LIVE_ADVICE) == set(d.root_cause.CAUSES) | {"data_quality_check"}
    assert set(d.STEPS) >= set(d.rca.SIGNATURES)
    for text in [*d.STEPS.values(), *d.LIVE_ADVICE.values(), d.ABSTAIN_ADVICE]:
        assert text.endswith(".") and not any(w in text for w in ("$", "`", "sudo", "restart "))


def test_logs_become_records_without_an_evaluation(tmp_path, capsys):
    log = tmp_path / "shared.log"
    log.write_text("kept\n")
    out = tmp_path / "o"
    assert d.main(["--out", str(out), "--from-logs", str(log), "--log", str(log)]) == 0
    assert (out / "incidents.jsonl").read_text() == "" and not (out / "diagnosis.json").exists()
    assert json.loads(capsys.readouterr().out) == {"incidents": 0, "serving": "rules"}
    assert log.read_text() == "kept\n"


def test_a_refused_delivery_is_named_from_its_failure_class(tmp_path):
    path = tmp_path / "dq.log"
    event = {"timestamp": "2026-12-23T10:00:00Z", "event": "stage.failed", "stage": "partner_file",
             "failure_class": "data_quality", "pipeline_run_id": "r"}  # fmt: skip
    path.write_text(json.dumps(event) + "\n")
    (record,) = d.from_logs([path])
    assert (record["status"], record["leading_cause"]) == ("diagnosed", "data_quality_check")
    assert record["advice"] == "Read the rows the named check refused before reloading."
    assert record["evidence"] == "stage.failed" and record["component"] == "partner_file"
