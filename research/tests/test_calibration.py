import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import calibration as cal  # noqa: E402


def shifted(n=2000, at=1000):
    rng = np.random.default_rng(0)
    scores = rng.normal(size=n)
    scores[at:] += 5
    return scores, scores > 2.33


@pytest.mark.parametrize("method", cal.METHODS)
def test_no_method_reads_a_later_score(method):
    scores, fixed = shifted()
    full = cal.calibrate(scores, fixed, 50, method)
    changed = scores.copy()
    changed[1500:] = -100
    part = cal.calibrate(changed, fixed, 50, method)
    assert (full["alerts"][:1500] == part["alerts"][:1500]).all()


@pytest.mark.parametrize("method", [m for m in cal.METHODS if m != "fixed"])
def test_warm_up_keeps_the_stored_alerts(method):
    scores, fixed = shifted()
    out = cal.calibrate(scores, fixed, 50, method)
    assert (out["alerts"][:100] == fixed[:100]).all() and np.isnan(out["threshold"][:100]).all()


def test_rolling_recalibration_absorbs_a_level_shift_that_the_fixed_threshold_does_not():
    scores, fixed = shifted()
    late = slice(1600, None)
    assert cal.calibrate(scores, fixed, 50, "fixed")["alerts"][late].mean() > 0.9
    for method in ("rolling7", "on_drift"):
        assert cal.calibrate(scores, fixed, 50, method)["alerts"][late].mean() < 0.05


def test_censoring_locks_up_after_a_shift():
    scores, fixed = shifted()
    out = cal.calibrate(scores, fixed, 50, "censored7")
    assert out["alerts"][1600:].mean() > 0.9


def test_thresholds_are_past_quantiles_and_weights_favour_recent_scores():
    scores = np.arange(400.0)
    none = np.zeros(400, dtype=bool)
    out = cal.calibrate(scores, none, 100, "rolling30")
    assert out["threshold"][100] == np.quantile(scores[:100], 0.99)
    assert cal.weighted_quantile(np.array([1.0, 2.0, 3.0]), np.ones(3), 0.5) == 2.0
    assert cal.weighted_quantile(np.array([9.0, 1.0]), np.array([0.01, 1.0]), 0.9) == 1.0


def test_missing_scores_never_alert_and_unknown_methods_are_refused():
    scores, fixed = shifted()
    scores[1500] = np.nan
    assert not cal.calibrate(scores, fixed, 50, "rolling7")["alerts"][1500]
    with pytest.raises(ValueError):
        cal.calibrate(scores, fixed, 50, "other")


def test_oracle_holds_the_target_on_normal_rows():
    scores, _ = shifted()
    alerts = cal.oracle(scores, np.zeros(2000, dtype=bool), 500)
    assert alerts.mean() == pytest.approx(0.01)


def series():
    rng = np.random.default_rng(7)
    scores = rng.normal(size=960)
    scores[240:] += 1.0
    scores[600:] *= 1.5
    scores[[5, 300, 301]] = np.nan
    return scores


@pytest.mark.parametrize(
    ("method", "alerts", "thresholds"),
    [
        ("fixed", 175, 0.0),
        ("rolling7", 31, 2851.878346),
        ("rolling30", 47, 2603.673703),
        ("exponential", 32, 2814.906703),
        ("censored7", 273, 993.33622),
        ("on_drift", 32, 2638.097848),
        ("feedback", 36, 2737.268721),
    ],
)
def test_every_method_is_pinned_on_a_drifting_series(method, alerts, thresholds):
    scores = series()
    out = cal.calibrate(scores, np.nan_to_num(scores) > 2.0, 24, method)
    assert set(out) == {"alerts", "threshold"} and out["alerts"].dtype == bool
    assert int(out["alerts"].sum()) == alerts
    assert round(float(np.nansum(out["threshold"])), 6) == thresholds


def test_the_oracle_is_pinned_and_an_unknown_method_is_named():
    labels = np.zeros(960, bool)
    labels[::11] = True
    alerts = cal.oracle(series(), labels, 24)
    assert alerts.dtype == bool and int(alerts.sum()) == 46
    assert np.flatnonzero(alerts)[:6].tolist() == [7, 34, 44, 49, 79, 103]
    with pytest.raises(ValueError) as caught:
        cal.calibrate(series(), labels, 24, "other")
    assert str(caught.value) == f"method is one of {cal.METHODS}"


def test_the_weighted_quantile_takes_the_first_row_that_reaches_the_share():
    values, even = np.array([3.0, 1.0, 2.0, 4.0]), np.ones(4)
    assert cal.weighted_quantile(values, even, 0.5) == 2.0  # exactly half the weight
    assert cal.weighted_quantile(values, even, 0.5000001) == 3.0
    assert cal.weighted_quantile(values, even, 1.0) == 4.0


@pytest.mark.parametrize("method", [m for m in cal.METHODS if m not in ("fixed", "on_drift")])
def test_a_score_equal_to_the_threshold_does_not_alert(method):
    out = cal.calibrate(np.ones(240), np.zeros(240, bool), 24, method, warmup=100)
    assert not out["alerts"].any() and out["threshold"][-1] == 1.0


def test_inputs_are_converted_to_numbers_and_flags():
    scores = [float(i % 7) for i in range(72)]
    scores[50] = None
    fixed, labels = [0, 1] * 36, [0] * 71 + [1]
    out = cal.calibrate(scores, fixed, 24, "rolling7", warmup=24)
    assert out["alerts"].dtype == bool and not out["alerts"][50]
    alerts = cal.oracle(scores, labels, 24)
    assert alerts.dtype == bool and not alerts[50]


def test_the_oracle_starts_at_the_first_row_and_ignores_ties():
    scores = np.zeros(48)
    scores[0] = 9.0
    alerts = cal.oracle(scores, np.zeros(48, bool), 24)
    assert np.flatnonzero(alerts).tolist() == [0]


def test_feedback_stays_a_quantile_level_under_constant_alerting():
    rising = np.arange(2400, dtype=float)
    out = cal.calibrate(rising, np.zeros(2400, bool), 24, "feedback", warmup=24)
    assert out["alerts"][24:].all()
    assert out["threshold"][-1] == rising[: 2400 - 24][-30 * 24 :].max()


def test_the_drift_reference_is_the_first_seven_days():
    rng = np.random.default_rng(1)
    scores = rng.normal(size=24 * 24)
    scores[24 * 7 :] += 0.8
    out = cal.calibrate(scores, np.zeros(len(scores), bool), 24, "on_drift", warmup=24 * 8)
    assert int(out["alerts"].sum()) == 9
    assert round(float(np.nansum(out["threshold"])), 6) == 1080.168228


def test_the_drift_null_resamples_one_day_windows_of_the_first_seven_days(monkeypatch):
    calls, real = [], cal.ut.ks_statistic
    monkeypatch.setattr(cal.ut, "ks_statistic", lambda a, b: calls.append(b) or real(a, b))
    scores = np.random.default_rng(3).normal(size=24 * 12)
    cal.calibrate(scores, np.zeros(len(scores), bool), 24, "on_drift", warmup=24 * 8)
    starts = np.random.default_rng(0).integers(0, 24 * 7 - 24 + 1, cal.ut.DRIFT_RESAMPLES)
    for start, sample in zip(starts, calls[: cal.ut.DRIFT_RESAMPLES], strict=True):
        assert np.array_equal(sample, np.sort(scores[start : start + 24]))


def test_a_distance_equal_to_the_null_threshold_is_not_drift(monkeypatch):
    monkeypatch.setattr(cal.ut, "ks_statistic", lambda a, b: 0.5)
    scores = np.arange(240.0)
    out = cal.calibrate(scores, np.zeros(240, bool), 24, "on_drift")
    assert np.isnan(out["threshold"]).all() and not out["alerts"].any()


def test_a_level_above_one_is_clamped_to_the_largest_value():
    assert cal.weighted_quantile(np.array([2.0, 5.0]), np.ones(2), 1.5) == 5.0


def test_feedback_clips_a_level_that_drifts_below_the_smallest_quantile():
    out = cal.calibrate(np.ones(240), np.zeros(240, bool), 24, "feedback", quantile=0.0)
    assert out["threshold"][-1] == 1.0 and not out["alerts"].any()


def test_the_oracle_reads_integer_labels_as_flags():
    scores = np.arange(48.0)[::-1].copy()
    labels = [1, 0] * 24
    assert np.array_equal(
        cal.oracle(scores, labels, 24), cal.oracle(scores, np.array(labels, bool), 24)
    )
