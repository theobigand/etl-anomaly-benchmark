"""Protocol engine: exact behaviour of the fault operators, their fallback and the change check."""

from __future__ import annotations

import math

import fault_protocols as fp
import numpy as np
import obs_failures as of
import pandas as pd
import protocol_engine as pe
import pytest
import unit_runner as ur


def _spy(monkeypatch, name):
    calls = []
    real = getattr(fp, name)

    def wrapper(*args, **kwargs):
        calls.append(args)
        return real(*args, **kwargs)

    monkeypatch.setattr(fp, name, wrapper)
    return calls


# ---- tabular: column choice, index and the effective-cell rule ------------------------------


def test_tabular_injection_skips_bool_constant_and_nan_only_columns_but_keeps_two_valued_ones():
    n = 40
    frame = pd.DataFrame(
        {
            "flag": [i % 2 == 0 for i in range(n)],
            "const": [1.0] * (n - 5) + [np.nan] * 5,
            "two": [1.0, 2.0] * (n // 2),
            "wide": np.arange(n, dtype=float) + 1,
        }
    )
    out, _ = pe._inject_test("P-TAB", frame, 3, 7, operator="scale", severity=3.0)
    assert [c for c in frame if not out[c].equals(frame[c])] == ["two"]


def test_tabular_injection_keeps_the_original_index_and_adds_no_column():
    index = [f"r{i}" for i in range(30)]
    frame = pd.DataFrame({"a": np.arange(1.0, 31.0), "b": np.arange(30.0)}, index=index)
    out, truth = pe._inject_test("P-TAB", frame, 2, 5)
    assert list(out.columns) == ["a", "b"] and list(out.index) == index
    assert len(truth) == 2 and all(t in index for t in truth)


def test_shift_may_label_zero_cells_forwards_the_seed_and_leaves_other_columns_alone(monkeypatch):
    n, faults, seed = 40, 2, 9
    draw = fp.choose_within(list(range(n)), faults, seed)
    a = np.arange(1, n + 1)
    a[draw] = 0
    frame = pd.DataFrame({"a": a, "b": np.arange(n) * 2 + 1})
    calls = _spy(monkeypatch, "choose_within")
    out, truth = pe._inject_test("P-TAB", frame, faults, seed, operator="shift", severity=2.0)
    assert truth == sorted(str(i) for i in draw)
    assert [c[2] for c in calls] == [seed, seed]
    assert out["b"].tolist() == frame["b"].tolist()
    assert out["a"].dtype == float
    std = float(frame["a"].std())
    for i in draw:
        assert math.isclose(out["a"].iloc[i], 2.0 * std)


def test_scale_keeps_the_first_draw_when_every_drawn_cell_is_effective():
    n, faults, seed = 40, 2, 4
    draw = fp.choose_within(list(range(n)), faults, seed)
    a = np.arange(1.0, n + 1)
    a[[i for i in range(n) if i not in draw][:3]] = 0.0
    frame = pd.DataFrame({"a": a})
    _, truth = pe._inject_test("P-TAB", frame, faults, seed, operator="scale", severity=3.0)
    assert truth == sorted(str(i) for i in draw)


# ---- relational: the child keeps its columns and index --------------------------------------


def test_relational_injection_keeps_child_columns_and_index():
    parent = pd.DataFrame({"parent_id": range(10), "w": 1.0})
    index = [f"c{i}" for i in range(30)]
    child = pd.DataFrame({"parent_id": [i % 10 for i in range(30)], "q": 1.0}, index=index)
    out, truth = pe._inject_test("P-REL", {"parent": parent, "child": child}, 3, 2)
    assert list(out["child"].columns) == ["parent_id", "q"]
    assert list(out["child"].index) == index
    assert len(truth) == 3 and all(t in index for t in truth)


# ---- time series: which windows count as observed, and the spike geometry -------------------


def _series(n_win=3, columns=("c0", "c1")):
    n = n_win * ur.WINDOW
    return pd.DataFrame({c: np.arange(n, dtype=float) + 10 * k for k, c in enumerate(columns)})


def _mid_nan_frame(keep):
    frame = _series()
    mid = ur.WINDOW // 2
    for column in frame.columns:
        for w in range(len(frame) // ur.WINDOW):
            if (column, w) != keep:
                frame.loc[w * ur.WINDOW + mid, column] = np.nan
    return frame


def _pairs(frame):
    return [(str(c), w) for c in frame.columns for w in range(len(frame) // ur.WINDOW)]


def test_an_effective_window_draw_is_kept_without_fallback(monkeypatch):
    frame, faults, seed = _series(), 2, 3
    pairs = _pairs(frame)
    draw = fp.choose_within(list(range(len(pairs))), faults, seed)
    calls = _spy(monkeypatch, "choose_within")
    _, truth = pe._inject_test("P-TS", frame, faults, seed, operator="level_shift", severity=2.0)
    assert truth == sorted(str(pairs[i]) for i in draw)
    assert len(calls) == 1


def _outside_draw(frame, faults, seed):
    pairs = _pairs(frame)
    draw = fp.choose_within(list(range(len(pairs))), faults, seed)
    return draw, next(p for i, p in enumerate(pairs) if i not in draw), pairs


def test_a_spike_needs_its_middle_cell_observed_and_falls_back_with_the_seed(monkeypatch):
    seed = 4
    draw, keep, pairs = _outside_draw(_series(), 1, seed)
    frame = _mid_nan_frame(keep)
    calls = _spy(monkeypatch, "choose_within")
    _, truth = pe._inject_test("P-TS", frame, 1, seed, operator="spike", severity=4.0)
    assert truth == [str(keep)]
    assert [c[2] for c in calls] == [seed, seed]


def test_a_level_shift_only_needs_one_observed_cell_in_the_window():
    seed = 4
    draw, keep, pairs = _outside_draw(_series(), 1, seed)
    frame = _mid_nan_frame(keep)
    _, truth = pe._inject_test("P-TS", frame, 1, seed, operator="level_shift", severity=2.0)
    assert truth == sorted(str(pairs[i]) for i in draw)


@pytest.mark.parametrize(("severity", "factor"), [(0.0, 8.0), (4.0, 4.0)])
def test_a_spike_moves_one_middle_cell_by_severity_times_the_series_spread(severity, factor):
    frame = _series()
    out, truth = pe._inject_test("P-TS", frame, 1, 2, operator="spike", severity=severity)
    moved = [
        (c, i)
        for c in frame.columns
        for i in range(len(frame))
        if out[c].iloc[i] != frame[c].iloc[i]
    ]
    assert len(moved) == 1
    column, row = moved[0]
    assert row % ur.WINDOW == ur.WINDOW // 2
    assert math.isclose(
        out[column].iloc[row] - frame[column].iloc[row], factor * frame[column].std()
    )
    assert truth == [str((column, row // ur.WINDOW))]


# ---- sequences ----------------------------------------------------------------------------


@pytest.mark.parametrize("seed", [3, 5])
def test_drop_event_starts_at_the_seed_modulo_the_room_left(seed, monkeypatch):
    data = {"t": list("abcde")}
    calls = _spy(monkeypatch, "choose_within")
    out, truth = pe._inject_test("P-SEQ", data, 1, seed, operator="drop_event", severity=2.0)
    start = seed % 4
    expected = list("abcde")
    del expected[start : start + 2]
    assert out["t"] == expected and truth == ["t"]
    assert [c[2] for c in calls] == [seed]
    assert data == {"t": list("abcde")}


@pytest.mark.parametrize("severity", [0.0, 0.5, 1.5, -1.0])
def test_drop_event_needs_a_whole_positive_number_of_events(severity):
    message = "^drop_event severity is a whole number of events, 1 or more$"
    with pytest.raises(of.InapplicableFailure, match=message):
        pe._inject_test(
            "P-SEQ", {"t": list("abcde")}, 1, 0, operator="drop_event", severity=severity
        )


@pytest.mark.parametrize(
    ("seed", "expected"), [(0, ["b", "a", "a"]), (1, ["a", "a", "b"]), (2, ["b", "a", "a"])]
)
def test_a_swap_exchanges_the_pair_chosen_by_the_seed(seed, expected):
    out, truth = pe._inject_test("P-SEQ", {"t": list("aba")}, 1, seed)
    assert out["t"] == expected and truth == ["t"]


def test_a_swap_at_the_end_of_a_longer_trace():
    out, _ = pe._inject_test("P-SEQ", {"t": list("abcd")}, 1, 2)
    assert out["t"] == list("abdc")


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_a_two_event_trace_can_be_swapped(seed):
    out, truth = pe._inject_test("P-SEQ", {"t": ["x", "y"]}, 1, seed)
    assert out["t"] == ["y", "x"] and truth == ["t"]


def test_a_one_event_trace_is_never_labelled_and_the_fallback_picks_a_swappable_one():
    data = {"s": ["x"], "t": ["x", "y"]}
    seed = next(s for s in range(50) if fp.choose_within(["s", "t"], 1, s) == ["s"])
    out, truth = pe._inject_test("P-SEQ", data, 1, seed)
    assert truth == ["t"] and out["t"] == ["y", "x"] and out["s"] == ["x"]


# ---- nested ---------------------------------------------------------------------------------


def test_type_change_has_a_single_severity_and_forwards_the_seed(monkeypatch):
    records = [{"id": i, "meta": {"owner": {"name": f"o{i}", "n": i + 1}}} for i in range(40)]
    with pytest.raises(of.InapplicableFailure, match="^type_change has a single severity, 1$"):
        pe._inject_test("P-NEST", records, 3, 1, operator="type_change", severity=2.0)
    calls = _spy(monkeypatch, "corrupt_path")
    pe._inject_test("P-NEST", records, 3, 17, operator="type_change", severity=1.0)
    assert calls[0][4] == 17


# ---- the change check -----------------------------------------------------------------------


def test_two_nan_cells_do_not_differ_and_other_pairs_follow_inequality():
    nan = float("nan")
    assert pe._differs(nan, nan) is False
    assert pe._differs(1.0, nan) is True
    assert pe._differs("a", "a") is False and pe._differs(1, 2) is True


def test_a_label_outside_the_units_is_not_a_changed_unit():
    frame = pd.DataFrame({"a": [1.0, 2.0]})
    assert pe.injected_units_changed("P-TAB", frame, frame.assign(a=[9.0, 2.0]), ["0"]) is True
    assert pe.injected_units_changed("P-TAB", frame, frame, ["missing"]) is False


def test_a_changed_check_refuses_frames_of_different_width():
    before = pd.DataFrame({"a": [1.0, 2.0], "b": [3.0, 4.0]})
    with pytest.raises(ValueError):
        pe.injected_units_changed("P-TAB", before, before[["a"]], ["0"])
