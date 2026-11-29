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
