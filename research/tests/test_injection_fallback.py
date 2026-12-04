"""Rule v2: a draw that includes a no-op unit falls back to units where the operator acts."""

from __future__ import annotations

import fault_protocols as fp
import numpy as np
import pandas as pd
import protocol_engine as pe
import unit_runner as ur


def test_tab_draw_without_noop_units_is_identical_to_the_original_draw():
    frame = pd.DataFrame({"x": np.random.default_rng(0).normal(5, 1, 3000) + 10})
    out, truth = pe._inject_test("P-TAB", frame, 20, seed=4)
    expected, rows = fp.inject_scale(frame.reset_index(drop=True), "x", 20, 10.0, 4)
    assert truth == sorted(str(frame.index[r]) for r in rows)
    assert out["x"].tolist() == expected["x"].tolist()


def test_tab_zero_and_missing_cells_are_never_labelled():
    rng = np.random.default_rng(1)
    x = rng.normal(5, 1, 3000)
    x[:2400] = 0.0
    x[2400:2500] = np.nan
    frame = pd.DataFrame({"x": x, "y": rng.normal(size=3000)})
    out, truth = pe._inject_test("P-TAB", frame, 60, seed=4)
    labelled = frame.loc[[int(t) for t in truth], "x"]
    assert len(truth) == 60 and (labelled.notna() & (labelled != 0)).all()
    assert (out.loc[labelled.index, "x"] == labelled * 10).all()
    assert pe.injected_units_changed("P-TAB", frame, out, truth)


def test_ts_windows_without_observed_values_are_never_labelled():
    rng = np.random.default_rng(2)
    wide = pd.DataFrame({"a": rng.normal(size=1000), "b": rng.normal(size=1000)})
    wide.loc[:799, "a"] = np.nan  # series a is missing in its first 80 windows
    out, truth = pe._inject_test("P-TS", wide, 30, seed=7)
    assert len(truth) == 30
    assert pe.injected_units_changed("P-TS", wide, out, truth)


def test_seq_traces_whose_swap_is_a_noop_are_never_labelled():
    traces = {f"t{i}": ["a", "a", "a", "a"] for i in range(60)}
    traces.update({f"u{i}": ["a", "b", "c", "d"] for i in range(40)})
    out, truth = pe._inject_test("P-SEQ", traces, 10, seed=3)
    assert len(truth) == 10 and all(t.startswith("u") for t in truth)
    assert pe.injected_units_changed("P-SEQ", traces, out, truth)


def test_window_size_constant_is_unchanged():
    assert ur.WINDOW == 10
