"""Registered fault operators with severity, and per-series scaling for P-TS (study v2)."""

from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd
import protocol_engine as pe
import pytest
import unit_executor as ue
import unit_scoring as us


def _tab(seed=0, n=2000):
    rng = np.random.default_rng(seed)
    x = rng.normal(50, 5, n)
    x[:300] = 0.0
    return pd.DataFrame({"x": x, "y": rng.normal(size=n)})


def test_scale_severity_sets_the_factor():
    frame = _tab()
    out, truth = pe._inject_test("P-TAB", frame, 20, 3, operator="scale", severity=3.0)
    rows = [int(t) for t in truth]
    assert np.allclose(out.loc[rows, "x"], frame.loc[rows, "x"] * 3.0)
    assert (frame.loc[rows, "x"] != 0).all()


def test_additive_shift_scales_with_column_spread_and_acts_on_zero_cells():
    frame = _tab()
    spread = float(frame["x"].std())
    out, truth = pe._inject_test("P-TAB", frame, 40, 5, operator="shift", severity=4.0)
    rows = [int(t) for t in truth]
    assert len(rows) == 40
    assert np.allclose(out.loc[rows, "x"] - frame.loc[rows, "x"], 4.0 * spread)
    assert pe.injected_units_changed("P-TAB", frame, out, truth)


def test_additive_shift_never_labels_a_missing_cell():
    frame = _tab()
    frame.loc[:1500, "x"] = np.nan
    out, truth = pe._inject_test("P-TAB", frame, 30, 2, operator="shift", severity=4.0)
    assert frame.loc[[int(t) for t in truth], "x"].notna().all()
    assert pe.injected_units_changed("P-TAB", frame, out, truth)


def test_ts_spike_changes_exactly_one_point_per_labelled_window():
    rng = np.random.default_rng(1)
    wide = pd.DataFrame({"a": rng.normal(size=400), "b": rng.normal(size=400) * 100})
    out, truth = pe._inject_test("P-TS", wide, 6, 9, operator="spike", severity=8.0)
    assert len(truth) == 6
    changed = (out.to_numpy() != wide.to_numpy()).sum()
    assert changed == 6
    assert pe.injected_units_changed("P-TS", wide, out, truth)


def test_ts_level_shift_severity_overrides_the_registered_six_sd():
    rng = np.random.default_rng(1)
    wide = pd.DataFrame({"a": rng.normal(size=400)})
    out, truth = pe._inject_test("P-TS", wide, 3, 9, operator="level_shift", severity=2.0)
    name, w = eval(truth[0])  # noqa: S307 - labels are (name, window) tuples written by the engine
    lo, hi = w * 10, (w + 1) * 10
    assert np.allclose(out["a"].iloc[lo:hi] - wide["a"].iloc[lo:hi], 2.0 * wide["a"].std())


def test_unknown_operator_is_refused():
    with pytest.raises(Exception, match="operator"):
        pe._inject_test("P-TAB", _tab(), 5, 1, operator="warp", severity=1.0)


def test_series_scaling_uses_training_statistics_only():
    train = pd.DataFrame({"a": np.arange(100.0), "b": np.full(100, 7.0)})
    test = pd.DataFrame({"a": np.arange(100.0) + 1000.0, "b": np.full(100, 7.0)})
    scaler = us.fit_series_scaler(train)
    assert scaler["b"] == (7.0, 1.0)  # constant series: unit scale, no division by zero
    assert scaler["a"][0] == pytest.approx(49.5)
    scaled = us.window_features(test, scaler=scaler)
    pooled = us.window_features(test)
    assert scaled.loc["('a', 0)", "mean"] == pytest.approx((1004.5 - 49.5) / train["a"].std(ddof=0))
    assert pooled.loc["('a', 0)", "mean"] == pytest.approx(1004.5)


def test_series_scaling_handles_missing_and_short_series():
    train = pd.DataFrame({"a": [np.nan] * 3, "b": [1.0, 2.0, 3.0]})
    scaler = us.fit_series_scaler(train)
    assert scaler["a"] == (0.0, 1.0)
    assert scaler["b"][1] > 0


def test_default_config_digest_is_unchanged_and_new_fields_change_it():
    base = ue.ExecutionConfig(protocol="P-TAB", detector="zscore", mode="real", purpose="pilot")
    legacy = {
        k: v
        for k, v in base.__dict__.items()
        if k
        not in (
            "operator",
            "severity",
            "preprocessing",
            "profile",
            "fit_cap",
            "representation",
            "rule_set",
            "prevalence",
            "contamination",
            "label_definition",
        )
    }
    legacy["groups"] = list(legacy["groups"])
    assert base.digest() == hashlib.sha256(json.dumps(legacy, sort_keys=True).encode()).hexdigest()
    other = ue.ExecutionConfig(
        protocol="P-TAB",
        detector="zscore",
        mode="real",
        purpose="pilot",
        operator="shift",
        severity=4.0,
    )
    assert other.digest() != base.digest()
