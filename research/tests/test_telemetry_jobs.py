"""Job telemetry ingestion (#466): exact rows, nothing private stored, append-only."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import telemetry_jobs as tj  # noqa: E402

SECRET = "/Users/someone/private [1.5 2.5] password"


def lines(path, *records):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        for record in records:
            handle.write((record if isinstance(record, str) else json.dumps(record)) + "\n")
    return path


def rows(root, path):
    return list(tj.rows_of(path, root))


@pytest.mark.parametrize(
    "status,returncode,stderr,expected",
    [
        ("ok", 0, "", None),
        ("completed", 0, "TypeError", None),
        ("duplicate", None, "", None),
        ("deferred", None, "", "deferred"),
        ("over_budget", -9, "", "over_budget"),
        ("timeout", None, "", "timeout"),
        ("failed", -10, "TypeError", "signal"),
        ("failed", 1, "x ProtocolError TypeError", "protocol_error"),
        ("failed", 1, "MemoryError", "memory_error"),
        ("failed", 1, "TypeError", "type_error"),
        ("failed", 1, "ValueError", "value_error"),
        ("failed", 1, "KeyError", "key_error"),
        ("failed", 1, "OSError", "os_error"),
        ("failed", 2, "", "refused"),
        ("refused", None, "", "refused"),
        ("failed", 1, SECRET, "unclassified"),
        ("failed", 0, "", "unclassified"),
    ],
)
def test_the_failure_class_comes_from_a_closed_list(status, returncode, stderr, expected):
    assert tj.failure_class(status, returncode, stderr) == expected


def test_a_job_ledger_line_keeps_only_allowed_fields(tmp_path):
    ledger = lines(
        tmp_path / "nightly.jsonl",
        {
            "id": "0001",
            "status": "failed",
            "attempt": 2,
            "returncode": 1,
            "peak_bytes": 7,
            "run_dir": str(tmp_path / "runs" / "0001" / "attempt-2"),
            "scratch_kept": SECRET,
            "error": SECRET,
        },
    )
    [(table, row)] = rows(tmp_path, ledger)
    assert table == "job_attempt"
    assert row.pop("digest") == tj._digest("nightly.jsonl", ledger.read_text().strip())
    assert row == {
        "source": "nightly.jsonl",
        "evidence_class": "project_operational",
        "line_no": 1,
        "kind": "ledger",
        "batch": "nightly",
        "job_id": "0001",
        "attempt": 2,
        "status": "failed",
        "returncode": 1,
        "failure_class": "unclassified",
        "peak_scratch_bytes": 7,
        "study": None,
        "protocol": None,
        "detector": None,
        "category": None,
        "run_ref": "runs/0001/attempt-2",
    }


def test_campaign_attempts_are_numbered_per_job_and_a_timeout_is_an_attempt(tmp_path):
    config = {"study": "s-1", "protocol": "P-SEM", "detector": "iforest", "category": "C1"}
    log = lines(
        tmp_path / "study_a" / "attempts.jsonl",
        {"digest": "d1", "status": "timeout", "config": config, "peak_scratch_bytes": 3},
        {"digest": "d2", "status": "completed", "returncode": 0, "config": {"study": SECRET}},
        {"digest": "d1", "status": "completed", "returncode": 0, "config": "not a mapping"},
    )
    found = [row for _, row in rows(tmp_path, log)]
    assert [(r["job_id"], r["attempt"], r["line_no"]) for r in found] == [
        ("d1", 1, 1),
        ("d2", 1, 2),
        ("d1", 2, 3),
    ]
    assert {r["batch"] for r in found} == {"study_a"} and {r["kind"] for r in found} == {"campaign"}
    assert [found[0][k] for k in ("study", "protocol", "detector", "category")] == list(
        config.values()
    )
    assert found[0]["failure_class"] == "timeout" and found[0]["peak_scratch_bytes"] == 3
    assert found[1]["study"] is None and found[2]["study"] is None


def test_a_job_event_keeps_identifiers_times_and_a_relative_run_directory(tmp_path):
    event = {
        "timestamp": "2026-12-22T11:00:32.973Z",
        "event": "stage.failed",
        "pipeline_run_id": "demo",
        "stage": "0001",
        "attempt": 1,
        "final_status": "failed",
        "failure_class": "processing",
        "returncode": 1,
        "duration_s": 2,
        "trace_id": "abc",
        "run_dir": "/elsewhere/run",
        "attempt_dir": str(tmp_path / "ignored"),
        "message": SECRET,
        "reasons": [SECRET],
    }
    log = lines(tmp_path / "events.jsonl", event, {**event, "run_dir": None})
    first, second = [row for _, row in rows(tmp_path, log)]
    assert first.pop("digest") == tj._digest("events.jsonl", json.dumps(event))
    assert first == {
        "source": "events.jsonl",
        "evidence_class": "project_operational",
        "line_no": 1,
        "ts": "2026-12-22T11:00:32.973",
        "event": "stage.failed",
        "batch": "demo",
        "job_id": "0001",
        "attempt": 1,
        "final_status": "failed",
        "failure_class": "processing",
        "returncode": 1,
        "duration_s": 2.0,
        "trace_id": "abc",
        "run_ref": None,
    }
    assert second["run_ref"] == "ignored"


def test_values_of_the_wrong_type_or_shape_are_dropped():
    assert tj._token("a b") is None and tj._token("a/b") is None and tj._token(3) is None
    assert tj._token("x" * 128) and tj._token("x" * 129) is None
    assert tj._whole(True) is None and tj._whole(1.0) is None and tj._whole(4) == 4
    assert tj._number(False) is None and tj._number("1") is None and tj._number(1.5) == 1.5
    assert tj._run_ref("", Path("/r")) is None and tj._run_ref(None, Path("/r")) is None
    assert tj._run_ref("a/b", Path("/r").resolve()) == "a/b"
    assert tj._run_ref("../b", Path("/r").resolve()) is None


@pytest.mark.parametrize(
    "line,reason",
    [
        ("{torn", "not_json"),
        ("[1]", "unknown_shape"),
        ('{"status": "ok"}', "unknown_shape"),
        ('{"id": "a b", "status": "ok"}', "unknown_shape"),
        ('{"id": "a", "status": "great"}', "unknown_shape"),
        ('{"id": "a", "status": "ok", "auc": 0.9}', "unknown_shape"),
        ('{"digest": "a", "status": "completed", "scores": [1]}', "unknown_shape"),
        ('{"event": "run.started", "pipeline_run_id": "r"}', "unknown_shape"),
        ('{"event": "made up", "pipeline_run_id": "r", "timestamp": "t"}', "unknown_shape"),
    ],
)
def test_a_line_of_no_known_shape_is_counted_and_not_stored(tmp_path, line, reason):
    log = lines(tmp_path / "x.jsonl", "", line)
    [(table, row)] = rows(tmp_path, log)
    assert table == "job_rejected"
    assert row == {
        "source": "x.jsonl",
        "line_no": 2,
        "digest": tj._digest(line),
        "reason": reason,
    }


def test_a_seal_and_the_refusal_of_unknown_or_outside_sources(tmp_path):
    seal = tmp_path / "runs" / "attempt-1" / "STATUS.json"
    lines(seal, {"status": "failed", "reason": SECRET})
    assert rows(tmp_path, seal) == [
        (
            "job_seal",
            {
                "source": "runs/attempt-1/STATUS.json",
                "evidence_class": "project_operational",
                "digest": tj._digest("runs/attempt-1", "failed"),
                "run_ref": "runs/attempt-1",
                "status": "failed",
            },
        )
    ]
    seal.write_text('{"status": "maybe"}')
    with pytest.raises(tj.TelemetryError, match="unknown seal status"):
        rows(tmp_path, seal)
    with pytest.raises(tj.TelemetryError, match="outside the root"):
        rows(tmp_path / "runs", lines(tmp_path / "other.jsonl", "{}"))


def test_ingesting_twice_changes_nothing_and_a_rewritten_line_is_an_error(tmp_path, capsys):
    import duckdb

    log = lines(tmp_path / "l.jsonl", {"id": "a", "status": "ok", "attempt": 1}, "{torn")
    db = tmp_path / "t.duckdb"
    command = ["--db", str(db), "--root", str(tmp_path), str(log)]
    assert tj.main(command) == 0
    added = {"job_attempt": 1, "job_event": 0, "job_rejected": 1, "job_seal": 0}
    assert json.loads(capsys.readouterr().out) == added
    assert tj.main(command) == 0
    assert json.loads(capsys.readouterr().out) == dict.fromkeys(added, 0)
    lines(log, {"id": "b", "status": "ok", "attempt": 1})
    con = duckdb.connect(str(db))
    assert tj.ingest(con, [log], tmp_path)["job_attempt"] == 1
    assert con.execute("select job_id from job_attempt order by 1").fetchall() == [("a",), ("b",)]
    log.write_text(log.read_text().replace('"a"', '"z"'))
    with pytest.raises(tj.TelemetryError, match="has changed"):
        tj.ingest(con, [log], tmp_path)
