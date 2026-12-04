"""Injection covers the units that k and P are counted on, scales with the series, and must bite."""

from __future__ import annotations

import fault_protocols as fp
import numpy as np
import obs_failures as of
import pandas as pd
import protocol_engine as pe
import pytest
import unit_runner as ur

from etl_benchmark.quality.rules import ZScoreDetector


def _wide(n_series: int, windows: int, scale: float = 1.0) -> pd.DataFrame:
    rng = np.random.default_rng(1)
    data = {
        f"s{i}": rng.normal(100 * i, scale * (i + 1), windows * ur.WINDOW) for i in range(n_series)
    }
    return pd.DataFrame(data)


def test_ts_positives_are_spread_over_all_series_and_windows():
    test = _wide(6, 40)
    out, truth = pe._inject_test("P-TS", test, 30, seed=3)
    series = {t.split("'")[1] for t in truth}
    assert len(truth) == 30 and len(series) > 1
    for t in truth:
        name, w = eval(t)  # noqa: S307 - ids are str((series, window)) produced above
        before = test[name].to_numpy()[w * ur.WINDOW : (w + 1) * ur.WINDOW]
        after = out[name].to_numpy()[w * ur.WINDOW : (w + 1) * ur.WINDOW]
        assert not np.allclose(before, after)


def test_ts_shift_scales_with_the_series_spread():
    test = _wide(2, 40)
    out, truth = pe._inject_test("P-TS", test, 4, seed=3)
    for t in truth:
        name, w = eval(t)  # noqa: S307
        sl = slice(w * ur.WINDOW, (w + 1) * ur.WINDOW)
        shift = float((out[name].to_numpy()[sl] - test[name].to_numpy()[sl]).mean())
        assert shift == pytest.approx(6.0 * test[name].std(), rel=1e-6)


def test_ts_faults_beyond_the_unit_count_are_refused():
    with pytest.raises(fp.ProtocolError):
        pe._inject_test("P-TS", _wide(2, 3), 50, seed=1)


def test_tab_scale_uses_the_first_non_constant_numeric_column():
    rng = np.random.default_rng(0)
    frame = pd.DataFrame(
        {"const": np.zeros(3000), "x": rng.normal(size=3000), "y": rng.normal(size=3000)}
    )
    out, truth = pe._inject_test("P-TAB", frame, 20, seed=2)
    changed = (out["x"] != frame["x"]).sum()
    assert changed == 20 and (out["const"] == frame["const"]).all() and len(truth) == 20


def test_a_noop_injection_becomes_a_processing_failure(monkeypatch):
    frame = pd.DataFrame({"x": np.random.default_rng(0).normal(size=3000)})
    monkeypatch.setattr(
        pe,
        "_inject_test",
        lambda _p, td, _f, _s, _path=None, *_extra: (td.copy(), [str(i) for i in td.index[:2]]),
    )
    with pytest.raises(of.ProcessingFailure, match="injection_effective"):
        pe.evaluate_data("P-TAB", frame, ZScoreDetector, faults=2, budget=0.15)
