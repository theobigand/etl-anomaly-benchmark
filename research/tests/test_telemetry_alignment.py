"""Telemetry alignment: duplicates, order, skew, delay and missing modalities (#174)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import telemetry_alignment as ta  # noqa: E402

T = "a" * 32


def log(ts, event, run="r", **extra):
    return {"timestamp": ts, "event": event, "dag_run_id": run, **extra}


def span(start, end, trace=T, span_id="s1"):
    return {"timestamp": start, "end": end, "trace_id": trace, "span_id": span_id}


def sample(ts, value=1.0):
    return {"ts_ns": ts, "value": value}


LOGS = [log(10, "run.started", trace_id=T), log(20, "run.completed", trace_id=T)]


def test_a_run_with_all_three_modalities_has_counts_and_availability():
    out = ta.align(LOGS, [span(10, 18), span(12, 14, span_id="s2")], [sample(15), sample(16)])
    (row,) = out["rows"]
    assert row == {
        "run_key": "r",
        "first_ns": 10,
        "last_ns": 20,
        "log_events": 2,
        "span_count": 2,
        "span_total_ns": 10,
        "metric_samples": 2,
        "modalities": {"logs": True, "traces": True, "metrics": True},
    }
    assert out["late"] == [] and out["manifest"]["runs"] == 1


def test_a_missing_modality_is_none_and_not_available_never_zero():
    (row,) = ta.align(LOGS, [], [])["rows"]
    assert row["span_count"] is None and row["span_total_ns"] is None
    assert row["metric_samples"] is None
    assert row["modalities"] == {"logs": True, "traces": False, "metrics": False}
    (outside,) = ta.align(LOGS, [], [sample(99)])["rows"]
    assert outside["metric_samples"] is None


def test_duplicates_are_removed_and_counted_per_modality():
    out = ta.align(LOGS + [dict(LOGS[0])], [span(10, 18), span(10, 18)], [sample(15), sample(15)])
    assert out["manifest"]["faults"]["duplicates"] == {"logs": 1, "traces": 1, "metrics": 1}
    assert out["rows"][0]["log_events"] == 2 and out["rows"][0]["span_count"] == 1
    assert out["rows"][0]["metric_samples"] == 1


def test_events_arriving_out_of_order_are_ordered_by_time_and_counted():
    shuffled = [LOGS[1], LOGS[0]]
    out = ta.align(shuffled, [], [])
    assert out["rows"][0]["first_ns"] == 10 and out["rows"][0]["last_ns"] == 20
    assert out["manifest"]["faults"]["out_of_order"] == {"logs": 1, "traces": 0, "metrics": 0}
    assert ta.align(LOGS, [], [])["manifest"]["faults"]["out_of_order"]["logs"] == 0


def test_a_source_clock_offset_is_subtracted_from_that_source_only():
    out = ta.align(LOGS, [span(110, 118)], [sample(115)], skew_ns={"traces": 100, "metrics": 100})
    (row,) = out["rows"]
    assert row["span_total_ns"] == 8 and row["span_count"] == 1 and row["metric_samples"] == 1
    assert row["first_ns"] == 10  # logs untouched
    assert out["manifest"]["config"]["skew_ns"] == {"logs": 0, "traces": 100, "metrics": 100}
    unskewed = ta.align(LOGS, [span(110, 118)], [sample(115)])["rows"][0]
    assert unskewed["metric_samples"] is None  # without the correction it falls outside the run


def test_the_skew_is_estimated_as_the_median_difference_of_paired_times():
    assert ta.estimate_skew([(10, 110), (20, 121), (30, 130), (40, 900)]) == 101
    assert ta.estimate_skew([(5, 5)]) == 0
    with pytest.raises(ValueError, match="no paired event"):
        ta.estimate_skew([])


def test_an_item_that_arrives_too_late_is_recorded_and_left_out_of_the_row():
    late = {**log(30, "run.failed", trace_id=T), "arrival_ns": 1000}
    out = ta.align(LOGS + [late], [], [], max_delay_ns=100)
    assert out["rows"][0]["log_events"] == 2 and out["rows"][0]["last_ns"] == 20
    assert [x["modality"] for x in out["late"]] == ["logs"] and out["late"][0][
        "event"
    ] == "run.failed"
    assert out["manifest"]["faults"]["late"] == {"logs": 1, "traces": 0, "metrics": 0}
    on_time = {**log(30, "run.failed"), "arrival_ns": 130}
    assert ta.align(LOGS + [on_time], [], [], max_delay_ns=100)["late"] == []
    assert ta.align(LOGS + [late], [], [])["late"] == []  # no delay limit configured


def test_late_spans_and_samples_are_excluded_too():
    out = ta.align(
        LOGS,
        [{**span(10, 18), "arrival_ns": 999}],
        [{**sample(15), "arrival_ns": 999}],
        max_delay_ns=10,
    )
    assert out["rows"][0]["span_count"] is None and out["rows"][0]["metric_samples"] is None
    assert {x["modality"] for x in out["late"]} == {"traces", "metrics"}


def test_the_manifest_digest_is_reproducible_and_changes_with_the_data_or_configuration():
    first = ta.align(LOGS, [span(10, 18)], [sample(15)])["manifest"]
    assert first == ta.align(LOGS, [span(10, 18)], [sample(15)])["manifest"]
    assert first["rows_sha256"] != ta.align(LOGS, [], [])["manifest"]["rows_sha256"]
    assert first["config"] == {
        "skew_ns": {"logs": 0, "traces": 0, "metrics": 0},
        "max_delay_ns": None,
    }
    assert len(first["rows_sha256"]) == 64


def test_events_without_a_run_are_not_rows_and_spans_are_matched_by_trace():
    stray = [{"timestamp": 5, "event": "run.started"}] + LOGS
    other = span(10, 18, trace="b" * 32)
    out = ta.align(stray, [other], [])
    assert out["manifest"]["runs"] == 1 and out["rows"][0]["span_count"] is None


def test_runs_are_listed_in_order_with_their_own_modalities():
    logs = LOGS + [
        log(30, "run.started", run="q", trace_id="c" * 32),
        log(40, "run.completed", run="q"),
    ]
    out = ta.align(logs, [span(30, 39, trace="c" * 32)], [])
    assert [r["run_key"] for r in out["rows"]] == ["q", "r"]
    assert out["rows"][0]["span_count"] == 1 and out["rows"][1]["span_count"] is None
