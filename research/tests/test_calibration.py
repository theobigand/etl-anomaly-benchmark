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
