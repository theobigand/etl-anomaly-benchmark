"""Point-in-time features: availability, no future information, undefined is not zero (#173)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import operational_features as of  # noqa: E402

S = of.SECOND


def ev(ts, event, run, **fields):
    return {"timestamp": ts * S, "event": event, "dag_run_id": run, **fields}


HISTORY = [
    ev(0, "run.started", "a"),
    ev(5, "run.completed", "a"),
    ev(100, "run.started", "b"),
    ev(102, "run.failed", "b", failure_class="infrastructure", transient=True),
    ev(110, "run.started", "b"),
    ev(112, "run.failed", "b", failure_class="processing", transient=False),
    ev(300, "run.started", "c"),
    ev(900, "run.completed", "c"),
]


def rows(decision_s, window_s=600.0):
    return {r["run_key"]: r for r in of.snapshot(HISTORY, decision_s * S, window_s)}


def test_a_run_appears_only_once_it_has_started_by_the_decision():
    assert (
        set(rows(50)) == {"a"}
        and set(rows(150)) == {"a", "b"}
        and set(rows(300)) == {"a", "b", "c"}
    )


def test_counts_use_only_events_up_to_the_decision_and_an_undefined_value_is_none():
    early = rows(101)["b"]
    assert (early["attempts"], early["failures"], early["open"]) == (1, 0, True)
    assert early["seconds_since_failure"] is None and early["last_failure_class"] is None
    assert early["elapsed_s"] == 1.0
    later = rows(150)["b"]
    assert (later["attempts"], later["failures"], later["transient_failures"]) == (2, 2, 1)
    assert later["last_failure_class"] == "processing" and later["seconds_since_failure"] == 38.0
    assert later["open"] is False and later["elapsed_s"] is None


def test_an_open_run_has_elapsed_time_and_no_outcome_until_its_terminal_event():
    assert rows(500)["c"]["open"] is True and rows(500)["c"]["elapsed_s"] == 200.0
    assert rows(900)["c"]["open"] is False


def test_window_counts_cover_the_trailing_window_across_runs():
    r = rows(150, window_s=100.0)["a"]
    assert (r["window_failures"], r["window_runs_started"]) == (2, 2)
    wide = rows(150, window_s=1000.0)["a"]
    assert (wide["window_failures"], wide["window_runs_started"]) == (2, 3)


def test_every_row_has_its_availability_time_which_is_never_after_the_decision():
    for decision in (50, 101, 150, 500, 1000):
        for row in of.snapshot(HISTORY, decision * S):
            assert row["available_at_ns"] <= decision * S
            assert set(row) == set(of.KEYS) | set(of.FEATURES)
    assert rows(150)["b"]["available_at_ns"] == 112 * S


def test_identifiers_are_join_keys_and_not_predictors():
    assert not set(of.KEYS) & set(of.FEATURES)
    assert "run_key" not in of.FEATURES


def test_the_snapshot_does_not_depend_on_the_input_order_or_on_later_events():
    shuffled = list(reversed(HISTORY))
    assert of.snapshot(shuffled, 150 * S) == of.snapshot(HISTORY, 150 * S)
    assert of.snapshot(HISTORY, 150 * S) == of.snapshot(HISTORY[:6], 150 * S)


def test_the_real_extractor_passes_the_leak_check_at_every_decision():
    for decision in (50, 101, 150, 500, 1000):
        assert of.leak_check(of.snapshot, HISTORY, decision * S) == []


def test_a_deliberately_leaky_extractor_is_caught():
    def leaky(events, decision_ns):
        out = of.snapshot(events, decision_ns)
        final = {of.run_key(e): e["event"] for e in events if e["event"].startswith("run.c")}
        for row in out:
            row["eventually_completed"] = row["run_key"] in final  # reads the future
        return out

    assert "rows change when events after the decision are removed" in of.leak_check(
        leaky, HISTORY, 500 * S
    )


def test_an_extractor_that_claims_availability_after_the_decision_is_caught():
    def late(events, decision_ns):
        out = of.snapshot(events, decision_ns)
        for row in out:
            row["available_at_ns"] = decision_ns + 1
        return out

    findings = of.leak_check(late, HISTORY, 150 * S)
    assert (
        "a: available after the decision" in findings
        and "b: available after the decision" in findings
    )


def test_events_without_any_run_id_are_ignored():
    stray = [{"timestamp": 1, "event": "run.started"}] + HISTORY
    assert of.snapshot(stray, 150 * S) == of.snapshot(HISTORY, 150 * S)


def test_extract_multimodal_features_respects_cutoff_defaults_and_exact_aggregations(tmp_path):
    import hashlib
    import json

    tel = tmp_path / "telemetry"
    tel.mkdir()

    def _write_jsonl(name, items):
        (tel / name).write_text("\n".join(json.dumps(x) for x in items) + ("\n" if items else ""))

    _write_jsonl(
        "context.jsonl",
        [
            {
                "episode_id": "ep1",
                "run_ids": ["r1"],
                "topology": "batch_elt",
                "stage": "load",
                "split": "train",
                "template_group": "tg_01",
                "incident_group": "ig_01",
                "unseen_template": False,
                "available_modalities": ["logs", "spans", "metrics", "data_quality"],
                "timestamp": 100,
                "decision_ns": 200,
            },
            {
                "episode_id": "ep2",
                "run_ids": ["r2"],
                "topology": "stream_elt",
                "stage": "extract",
                "split": "test",
                "template_group": "tg_02",
                "incident_group": "ig_02",
                "unseen_template": True,
                "available_modalities": [],
                "timestamp": 300,
                "decision_ns": 400,
            },
        ],
    )
    _write_jsonl(
        "logs.jsonl",
        [
            {
                "episode_id": "ep1",
                "timestamp": 150,
                "raw_text": "line1",
                "error_events": 2,
                "warning_events": 1,
                "retries_logged": 3,
            },
            {
                "episode_id": "ep1",
                "timestamp": 180,
                "raw_text": "line2",
                "error_events": 1,
                "warning_events": 4,
                "retries_logged": 2,
            },
            {
                "episode_id": "ep1",
                "timestamp": 250,
                "raw_text": "after_cutoff",
                "error_events": 99,
            },
        ],
    )
    _write_jsonl(
        "spans.jsonl",
        [
            {
                "episode_id": "ep1",
                "timestamp": 160,
                "duration_s": 4.5,
                "status_error": False,
                "child_spans": 2,
            },
            {
                "episode_id": "ep1",
                "timestamp": 190,
                "duration_s": 9.5,
                "status_error": True,
                "child_spans": 5,
            },
            {
                "episode_id": "ep1",
                "timestamp": 220,
                "duration_s": 99.0,
                "status_error": True,
                "child_spans": 50,
            },
        ],
    )
    _write_jsonl(
        "metrics.jsonl",
        [
            {
                "episode_id": "ep1",
                "timestamp": 170,
                "duration_s": 1.0,
                "mem_pct": 10.0,
                "cpu_pct": 20.0,
                "retries": 0,
                "rows_processed": 10,
                "exporter_drops": 0,
                "prev_duration_s": 2.0,
                "prev_mem_pct": 30.0,
                "prev_warn_count": 1,
            },
            {
                "episode_id": "ep1",
                "timestamp": 195,
                "duration_s": 12.5,
                "mem_pct": 85.0,
                "cpu_pct": 65.0,
                "retries": 4,
                "rows_processed": 500,
                "exporter_drops": 2,
                "prev_duration_s": 6.5,
                "prev_mem_pct": 70.0,
                "prev_warn_count": 3,
            },
        ],
    )
    _write_jsonl(
        "data_quality.jsonl",
        [
            {
                "episode_id": "ep1",
                "timestamp": 185,
                "null_fraction": 0.15,
                "duplicate_fraction": 0.05,
                "schema_drift_columns": 2,
                "constraint_fail_rate": 0.12,
                "freshness_lag_s": 1200.0,
                "psi_numeric_shift": 0.35,
                "prev_null_fraction": 0.02,
            }
        ],
    )

    rows = of.extract_multimodal_features(tmp_path)
    assert len(rows) == 2
    r1, r2 = rows[0], rows[1]
    assert r1["episode_id"] == "ep1"
    assert r1["run_ids"] == ["r1"]
    assert r1["topology"] == "batch_elt" and r1["stage"] == "load" and r1["split"] == "train"
    assert r1["template_group"] == "tg_01" and r1["incident_group"] == "ig_01"
    assert r1["unseen_template"] is False
    assert r1["available_modalities"] == ["logs", "spans", "metrics", "data_quality"]
    assert r1["decision_ns"] == 200 and r1["available_at_ns"] == 195
    assert r1["source_path"] == str(tel)
    assert r1["logs_text"] == "line1\nline2"
    assert r1["logs_structured"] == {
        "present": 1.0,
        "error_events": 3.0,
        "warning_events": 5.0,
        "retries_logged": 5.0,
    }
    assert r1["traces"] == {
        "present": 1.0,
        "span_duration_s": 9.5,
        "span_error": 1.0,
        "child_spans": 7.0,
    }
    assert r1["metrics"] == {
        "present": 1.0,
        "duration_s": 12.5,
        "mem_pct": 85.0,
        "cpu_pct": 65.0,
        "retries": 4.0,
        "rows_processed": 500.0,
        "exporter_drops": 2.0,
    }
    assert r1["pre_onset"] == {
        "prev_duration_s": 6.5,
        "prev_mem_pct": 70.0,
        "prev_warn_count": 3.0,
        "prev_null_fraction": 0.02,
    }
    assert r1["data_quality"] == {
        "present": 1.0,
        "null_fraction": 0.15,
        "duplicate_fraction": 0.05,
        "schema_drift_columns": 2.0,
        "constraint_fail_rate": 0.12,
        "freshness_lag_s": 1200.0,
        "psi_numeric_shift": 0.35,
    }
    expected_payload = json.dumps(
        {
            "ep": "ep1",
            "logs": r1["logs_text"],
            "metrics": r1["metrics"],
            "traces": r1["traces"],
            "dq": r1["data_quality"],
        },
        sort_keys=True,
    )
    assert r1["payload_digest"] == hashlib.sha256(expected_payload.encode()).hexdigest()

    # Missing modalities default cleanly to 0.0 and available_at_ns == context timestamp
    assert r2["available_at_ns"] == 300 and r2["logs_text"] == ""
    assert r2["logs_structured"] == {
        "present": 0.0,
        "error_events": 0.0,
        "warning_events": 0.0,
        "retries_logged": 0.0,
    }
    assert r2["traces"] == {
        "present": 0.0,
        "span_duration_s": 0.0,
        "span_error": 0.0,
        "child_spans": 0.0,
    }
    assert r2["metrics"]["present"] == 0.0 and r2["metrics"]["duration_s"] == 0.0
    assert r2["data_quality"]["present"] == 0.0 and r2["data_quality"]["null_fraction"] == 0.0
    assert (
        r2["pre_onset"]["prev_duration_s"] == 0.0 and r2["pre_onset"]["prev_null_fraction"] == 0.0
    )

    # Custom cutoff_by_episode overrides decision_ns and excludes records after cutoff
    early = of.extract_multimodal_features(tmp_path, cutoff_by_episode={"ep1": 170})
    assert early[0]["decision_ns"] == 170
    assert early[0]["available_at_ns"] == 170
    assert early[0]["logs_text"] == "line1"
    assert early[0]["traces"]["span_duration_s"] == 4.5
    assert early[0]["traces"]["span_error"] == 0.0
    assert early[0]["metrics"]["duration_s"] == 1.0
    assert early[0]["data_quality"]["present"] == 0.0
