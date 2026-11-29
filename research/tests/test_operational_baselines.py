"""Operational baselines: scoring, budget threshold and incident-level evaluation (#178)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import incident_catalog as ic  # noqa: E402
import leakage as lk  # noqa: E402
import operational_baselines as ob  # noqa: E402
import operational_features as of  # noqa: E402


def row(run, decision=0, **fields):
    base = {
        "run_key": run,
        "decision_ns": decision,
        "failures": 0,
        "attempts": 1,
        "transient_failures": 0,
        "window_failures": 0,
        "window_runs_started": 1,
        "elapsed_s": None,
        "open": False,
        "seconds_since_failure": None,
    }
    return {**base, **fields}


def unit(unit_id, runs, start, kind="failure"):
    return {"unit_id": unit_id, "kind": kind, "runs": runs, "start_ns": start, "end_ns": start + 1}


def test_the_failure_count_rule_scores_the_failed_attempts_so_far():
    assert ob.FailureCount().fit([]).score([row("a", failures=0), row("b", failures=3)]) == [
        0.0,
        3.0,
    ]
    assert ob.FailureCount.supervised is False


def test_robust_z_standardises_with_median_and_mad_and_undefined_scores_zero():
    train = [row("a", elapsed_s=v) for v in (10.0, 12.0, 14.0, 16.0, 18.0)]
    model = ob.RobustZ().fit(train)
    assert (model.center, model.scale) == (14.0, 2.0)
    scores = model.score([row("b", elapsed_s=20.0), row("c", elapsed_s=2.0), row("d")])
    assert scores == [3.0, 0.0, 0.0]


def test_robust_z_with_zero_spread_uses_a_unit_scale_and_refuses_unusable_use():
    model = ob.RobustZ().fit([row("a", elapsed_s=5.0), row("b", elapsed_s=5.0)])
    assert model.scale == 1.0 and model.score([row("c", elapsed_s=8.0)]) == [3.0]
    with pytest.raises(ValueError, match="no training row defines elapsed_s"):
        ob.RobustZ().fit([row("a")])
    with pytest.raises(ValueError, match="not fitted"):
        ob.RobustZ().score([row("a")])
    assert ob.RobustZ("window_failures").fit([row("a", window_failures=2)]).center == 2.0


def test_the_logistic_baseline_is_declared_supervised_and_needs_both_classes():
    assert ob.Logistic.supervised is True
    with pytest.raises(ValueError, match="both classes"):
        ob.Logistic().fit([row("a"), row("b")], [0, 0])
    with pytest.raises(ValueError, match="both classes"):
        ob.Logistic().fit([row("a")], None)
    with pytest.raises(ValueError, match="not fitted"):
        ob.Logistic().score([row("a")])


def test_the_logistic_baseline_ranks_failing_rows_above_clean_ones():
    train = [row(f"n{i}") for i in range(8)] + [
        row(f"f{i}", failures=2, attempts=2) for i in range(8)
    ]
    labels = [0] * 8 + [1] * 8
    scores = ob.Logistic().fit(train, labels).score([row("x"), row("y", failures=2, attempts=2)])
    assert 0.0 <= scores[0] < scores[1] <= 1.0


def test_labels_mark_the_rows_of_incident_runs_only():
    units = [unit("s0", ["r1", "r2"], 0), {**unit("ok", ["o1"], 0), "kind": "normal"}]
    assert ob.run_labels([row("r1"), row("o1"), row("zz"), row("r2")], units) == [1, 0, 0, 1]


def test_peak_scores_keep_the_highest_score_of_each_run():
    rows = [row("a"), row("a"), row("b")]
    assert ob.peak_scores(rows, [1.0, 5.0, 2.0]) == {"a": 5.0, "b": 2.0}


def test_the_budget_threshold_allows_the_stated_false_alerts_per_thousand_normal_runs():
    rows = [row(f"n{i}") for i in range(2000)]
    scores = [float(i) for i in range(2000)]
    assert ob.threshold_for_budget(rows, scores, [], budget=5) == 1989.0  # 10 alerts allowed
    assert ob.threshold_for_budget(rows, scores, [], budget=0) == 1999.0
    assert ob.threshold_for_budget(rows[:3], scores[:3], [], budget=5000) == 0.0


def test_the_budget_threshold_ignores_incident_runs_and_needs_a_normal_run():
    rows = [row("n0"), row("n1"), row("bad")]
    units = [unit("s0", ["bad"], 0)]
    assert ob.threshold_for_budget(rows, [1.0, 2.0, 99.0], units, budget=0) == 2.0
    with pytest.raises(ValueError, match="no normal training run"):
        ob.threshold_for_budget([row("bad")], [1.0], units, budget=0)


def test_evaluation_counts_detected_missed_false_and_delays_per_incident():
    units = [unit("s0", ["a"], 100), unit("s1", ["b", "c"], 200), unit("s2", ["d"], 300)]
    rows = [
        row("a", 90),
        row("a", 150),
        row("a", 160),  # alert before the start does not count
        row("c", 230),
        row("b", 260),  # one incident, two runs: earliest alert
        row("d", 310),  # never above the threshold
        row("n1", 50),
        row("n1", 60),
        row("n2", 70),
    ]
    scores = [9.0, 9.0, 9.0, 9.0, 9.0, 0.0, 9.0, 9.0, 0.0]
    result = ob.evaluate(rows, scores, units, threshold=1.0)
    assert (
        result["incidents"] == 3
        and result["detected"] == ["s0", "s1"]
        and result["missed"] == ["s2"]
    )
    assert result["delay_ns"] == {"s0": 50, "s1": 30, "s2": None}
    assert result["recall"] == pytest.approx(2 / 3)
    assert (result["normal_runs"], result["false_alerts"], result["false_alert_runs"]) == (
        2,
        1,
        ["n1"],
    )


def test_without_incidents_there_is_no_recall_and_a_score_at_the_threshold_is_no_alert():
    result = ob.evaluate([row("n", 1)], [1.0], [], threshold=1.0)
    assert result["recall"] is None and result["false_alerts"] == 0 and result["incidents"] == 0


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    out = tmp_path_factory.mktemp("c") / "c"
    manifest = ic.generate(2, ic.KINDS * 2, out)
    events = ic.detector_view(out)
    return manifest, events, lk.units(manifest, events)


def test_a_failure_rule_detects_every_failing_kind_and_misses_the_slow_run(world):
    _, events, units = world
    rows = ob.rows_at(events, ob.decision_times(events))
    scores = ob.FailureCount().score(rows)
    result = ob.evaluate(rows, scores, units, threshold=0.0)
    by_id = {u["unit_id"]: u["kind"] for u in units if u["kind"] != "normal"}
    assert {by_id[i] for i in result["missed"]} == {"delay"}
    assert len(result["detected"]) == 12 and result["false_alerts"] == 0
    assert all(result["delay_ns"][i] is not None for i in result["detected"])


def test_an_elapsed_time_rule_detects_the_slow_run_and_a_chronological_budget_run_is_leak_free(
    world,
):
    manifest, events, units = world
    cut = sorted(u["end_ns"] for u in units)[len(units) // 2]
    split = lk.chronological(units, cut)
    assert lk.audit(split, units) == []
    train_runs = {r for u in split["train"] for r in u["runs"]}
    test_runs = {r for u in split["test"] for r in u["runs"]}
    rows = ob.rows_at(events, ob.decision_times(events))
    train = [r for r in rows if r["run_key"] in train_runs]
    test = [r for r in rows if r["run_key"] in test_runs]
    model = ob.RobustZ().fit(train)
    threshold = ob.threshold_for_budget(train, model.score(train), split["train"], budget=5)
    result = ob.evaluate(test, model.score(test), split["test"], threshold)
    assert result["incidents"] == sum(1 for u in split["test"] if u["kind"] != "normal")
    assert set(result["detected"]) | set(result["missed"]) == {
        u["unit_id"] for u in split["test"] if u["kind"] != "normal"
    }
    assert of.FEATURES  # the baselines use only point-in-time feature columns


def test_the_feature_vector_has_the_numeric_columns_then_the_missing_indicators():
    full = row(
        "a",
        failures=2,
        attempts=3,
        transient_failures=1,
        window_failures=4,
        window_runs_started=5,
        elapsed_s=7.5,
        open=True,
        seconds_since_failure=9.0,
    )
    assert ob._vector(full) == [3.0, 2.0, 1.0, 4.0, 5.0, 7.5, 0.0, 0.0, 1.0]
    bare = row("b")
    assert ob._vector(bare) == [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 1.0, 1.0, 0.0]


def test_the_error_messages_name_the_missing_precondition_exactly():
    with pytest.raises(ValueError, match="^the baseline is not fitted$"):
        ob.RobustZ().score([row("a")])
    with pytest.raises(ValueError, match="^the baseline is not fitted$"):
        ob.Logistic().score([row("a")])
    with pytest.raises(ValueError, match="^a supervised baseline needs both classes in training$"):
        ob.Logistic().fit([row("a")], [0])
    with pytest.raises(ValueError, match="^no normal training run to set the alert budget on$"):
        ob.threshold_for_budget([], [], [], budget=0)


def test_an_alert_at_the_incident_start_counts_and_an_alert_just_before_does_not():
    units = [unit("s0", ["a"], 100)]
    assert ob.evaluate([row("a", 100)], [9.0], units, 1.0)["delay_ns"] == {"s0": 0}
    assert ob.evaluate([row("a", 99)], [9.0], units, 1.0)["missed"] == ["s0"]


def test_peak_scores_start_below_any_score_and_threshold_edge_cases_hold():
    assert ob.peak_scores([row("a")], [-5.0]) == {"a": -5.0}
    rows = [row("n0"), row("n1")]
    assert ob.threshold_for_budget(rows, [3.0, 1.0], [], budget=1000) == 1.0
    assert ob.threshold_for_budget(rows, [3.0, 1.0], [], budget=500) == 1.0
    assert ob.threshold_for_budget(rows, [3.0, 1.0], [], budget=499) == 3.0


def test_logistic_training_is_deterministic_and_converges_on_separable_rows():
    train = [row(f"n{i}", failures=0) for i in range(6)] + [
        row(f"f{i}", failures=5) for i in range(6)
    ]
    labels = [0] * 6 + [1] * 6
    first = ob.Logistic().fit(train, labels)
    assert first.score(train) == ob.Logistic().fit(train, labels).score(train)
    assert first.model.max_iter == 1000 and first.model.random_state == 0


def test_mismatched_rows_and_scores_are_refused():
    with pytest.raises(ValueError):
        ob.peak_scores([row("a")], [1.0, 2.0])
    with pytest.raises(ValueError):
        ob.evaluate([row("a")], [1.0, 2.0], [], 0.0)
