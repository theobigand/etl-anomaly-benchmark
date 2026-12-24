"""Console records from the structured logs of real pipeline runs (#356, #363)."""

import json
import os
import sys
from pathlib import Path

import pytest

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


GOLDEN = Path(__file__).parent / "golden" / "operations"


def golden(name, value):
    path = GOLDEN / f"{name}.json"
    if os.environ.get("WRITE_GOLDEN"):
        path.write_text(json.dumps(value, indent=1, sort_keys=True) + "\n")
    assert json.loads(json.dumps(value)) == json.loads(path.read_text())


def test_a_record_states_what_supports_and_what_contradicts_the_candidate(monkeypatch):
    lead, other = list(d.rca.SIGNATURES)[:2]
    own, follow = d.rca.SIGNATURES[lead]
    signals = [*own, *follow]
    moved = {signals[0]: own.get(signals[0]) or 1, signals[-1]: -(follow.get(signals[-1]) or 1)}
    moved["odd.signal"] = 1
    seen = {"moved": moved, "blind": ["x.one", "x.two"]}
    answer = {
        "order": [lead, other],
        "named": True,
        "reason": "",
        "scores": {lead: 0.9, other: 0.25},
    }
    kind = {"order": ["a_kind"]}
    period = type("P", (), {"pid": "p1", "observed": None})
    monkeypatch.setattr(d.rca, "evidence", lambda observed, ref, first, persist: seen)
    monkeypatch.setattr(d.rca, "graph_scores", lambda s: None)
    monkeypatch.setattr(d.abstain, "answer", lambda s, rule, weights: answer)
    monkeypatch.setattr(d.rca, "type_rules", lambda s: kind)
    monkeypatch.setattr(d.rca, "_spread", lambda s, c: (None, {("b", "c"), ("a", "b")}))
    end = d.iw.RUNS - 3
    near, wait = (10, 20), d.rca.WAIT
    others = [near, (20 + wait, 99), (21 + wait, 99), (0, 10 - wait), (0, 9 - wait), (12, 13)]

    def made(alert=near, rest=others):
        return d.record(period, alert, rest, {"version": "v"}, {}, "qualified")

    records = [made(), made((5, end), []), made((5, end - 1), [])]
    answer["named"] = False
    records.append(made())
    answer.update(order=[lead], named=True)
    kind["order"] = []
    records.append(made())
    answer.update(order=[], named=False)
    seen["moved"] = {"b.signal": 1, "a.signal": -1}
    records.append(made())
    golden("records", records)


def test_logs_of_two_files_and_a_refused_batch(tmp_path, capsys):
    def line(second, event, run, **fields):
        stamp = f"2026-12-23T11:00:{second:02d}.000Z"
        return json.dumps({"timestamp": stamp, "event": event, "dag_run_id": run, **fields})

    one, two = tmp_path / "one.log", tmp_path / "two.log"
    refused = {"stage": "load", "failure_class": "data_quality"}
    one.write_text(
        "\n".join(
            [
                line(2, "data.quarantined", "q", trace_id="not-a-failure"),
                line(3, "data.quarantined", "q"),
                line(4, "stage.failed", "q", **refused),
                line(5, "run.failed", "q", trace_id="t9", **refused),
            ]
        )
    )
    two.write_text(line(1, "data.profiled", "q") + "\n")
    events = d.log_events([one, two])
    assert [e["event"] for e in events][:2] == ["data.profiled", "data.quarantined"]
    out, log = tmp_path / "deep" / "out", tmp_path / "shared.log"
    log.write_text("kept\n")
    argv = ["--out", str(out), "--from-logs", str(one), str(two), "--log", str(log)]
    assert d.main(argv) == 0
    text = (out / "incidents.jsonl").read_text()
    lines = [json.loads(row) for row in text.splitlines()]
    assert text == "".join(json.dumps(r, sort_keys=True) + "\n" for r in lines)
    assert log.read_text() == "kept\n" + text
    assert json.loads(capsys.readouterr().out) == {"incidents": 1, "serving": "rules"}
    golden("refused_batch", lines)


def test_the_command_passes_its_arguments_and_writes_the_report(tmp_path, monkeypatch, capsys):
    asked = []

    def analyse(out, seed=0, transfer=False):
        asked.append((out, seed, transfer))
        return {"serving": {"b": 1, "a": 2}, "seed": seed}, [{"b": 1, "a": 2}]

    monkeypatch.setattr(d, "analyse", analyse)
    assert d.main(["--out", str(tmp_path / "a")]) == 0
    assert d.main(["--out", str(tmp_path / "b"), "--seed", "7", "--transfer"]) == 0
    assert asked == [(tmp_path / "a", 2026, False), (tmp_path / "b", 7, True)]
    report = {"serving": {"a": 2, "b": 1}, "seed": 7}
    text = (tmp_path / "b" / "diagnosis.json").read_text()
    assert text == json.dumps(report, indent=1, sort_keys=True) + "\n"
    assert (tmp_path / "b" / "incidents.jsonl").read_text() == '{"a": 2, "b": 1}\n'
    printed = capsys.readouterr().out.splitlines()[-1]
    assert json.loads(printed) == {"incidents": 1, "serving": report["serving"]}


@pytest.mark.parametrize("transfer", [False, True])
def test_the_analysis_draws_separate_pools_and_hands_them_on(tmp_path, monkeypatch, transfer):
    model = {"version": "v1", "kind": "rules", "threshold": 1.0}
    calls = []

    def generate(split, seed, periods):
        calls.append(["generate", split, seed, periods])
        return f"{split}-{seed}"

    class Registry:
        def __init__(self, root):
            calls.append(["registry", root.name])

        def serving(self, fallback):
            calls.append(["serving", fallback])
            return model, "fallback"

    def stub(name, result):
        def fake(*args):
            calls.append([name, *[a for a in args if isinstance(a, (str, list, tuple, dict))]])
            return result(args) if callable(result) else result

        return fake

    monkeypatch.setattr(d.iw, "generate", generate)
    monkeypatch.setattr(d.ml, "Registry", Registry)
    monkeypatch.setattr(d.ml, "train", stub("train", "trained"))
    monkeypatch.setattr(d.idt, "study", stub("study", ("detected", {})))
    monkeypatch.setattr(d.idt, "reference", stub("reference", "ref"))
    monkeypatch.setattr(d.idt, "correlation", stub("correlation", lambda a: a[0]))
    monkeypatch.setattr(d.rca, "diagnosis", stub("diagnosis", lambda a: a[1]))
    monkeypatch.setattr(d.rca, "prediction", stub("prediction", lambda a: a[2]))
    monkeypatch.setattr(d, "console_lines", stub("console", ["a line"]))
    monkeypatch.setattr(d, "model_status", stub("status", "qualified"))
    report, lines = d.analyse(tmp_path, seed=3, transfer=transfer)
    golden(
        f"analysis_{'transfer' if transfer else 'test'}",
        {"report": report, "lines": lines, "calls": calls},
    )
