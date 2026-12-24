import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import alternative_injectors as ai  # noqa: E402


def batch(n=40):
    rng = np.random.default_rng(0)
    return pd.DataFrame(
        {"_t": pd.date_range("2020-01-01", periods=n, freq="1h"), "a": rng.normal(10, 2, n)}
    )


CASES = [(m, level) for m in ai.MECHANISMS for level in range(3)]


@pytest.mark.parametrize(("mechanism", "level"), CASES)
def test_each_mechanism_changes_the_load_as_declared_and_keeps_the_input(mechanism, level):
    clean = batch()
    kept = clean.copy()
    out = ai.apply(clean, mechanism, level, np.random.default_rng(3), "_t")
    assert ai.validate(clean, out, mechanism, level, "_t") == []
    assert clean.equals(kept) and out["_t"].equals(clean["_t"])


def test_the_changes_are_pinned():
    clean = batch()
    rng = np.random.default_rng
    nulls = ai.apply(clean, "null_block", 0, rng(3), "_t").a
    at = np.flatnonzero(nulls.isna())
    assert len(at) == 4 and np.array_equal(at, np.arange(at[0], at[0] + 4))
    stuck = ai.apply(clean, "stuck_value", 1, rng(3), "_t").a
    moved = np.flatnonzero(stuck != clean.a)
    assert len(moved) == 19 and (stuck[moved] == clean.a[moved[0] - 1]).all()
    wide = ai.apply(clean, "spread_change", 1, rng(3), "_t").a
    assert wide.to_numpy() == pytest.approx(clean.a.mean() + 2 * (clean.a - clean.a.mean()))
    short = ai.apply(batch(5), "null_block", 0, rng(0), "_t").a
    assert int(short.isna().sum()) == 2  # never fewer than two rows
    assert ai.apply(clean, "null_block", 2, rng(0), "_t").a.isna().all()


def test_the_block_position_is_drawn_over_the_whole_load():
    firsts = {
        int(np.flatnonzero(ai.apply(batch(10), "null_block", 0, np.random.default_rng(s), "_t").a
                           .isna())[0])
        for s in range(200)
    }  # fmt: skip
    assert firsts == set(range(9))


def test_refusals_and_ineffective_loads():
    rng = np.random.default_rng(0)
    with pytest.raises(ValueError, match="unknown mechanism other"):
        ai.apply(batch(), "other", 0, rng, "_t")
    with pytest.raises(ai.Ineffective, match="constant"):
        ai.apply(batch().assign(a=1.0), "stuck_value", 0, rng, "_t")
    steps = batch(10).assign(a=[0.0] * 9 + [1.0])
    with pytest.raises(ai.Ineffective, match="stuck_value left column a unchanged"):
        ai.apply(steps, "stuck_value", 0, np.random.default_rng(1), "_t")
    constant = batch(10).assign(b=5.0)
    out = ai.apply(constant, "spread_change", 0, rng, "_t")
    assert out.b.equals(constant.b) and not out.a.equals(constant.a)


def test_the_validator_names_what_failed():
    clean = batch()
    out = ai.apply(clean, "null_block", 0, np.random.default_rng(3), "_t")
    assert ai.validate(clean, clean, "null_block", 0, "_t") == ["exactly_one_value_column_changed"]
    assert ai.validate(clean, out.iloc[1:], "null_block", 0, "_t") == ["shape_kept"]
    assert ai.validate(clean, out.rename(columns={"a": "z"}), "null_block", 0, "_t") == [
        "shape_kept"
    ]
    shifted = clean.assign(_t=clean._t + pd.Timedelta("1h"))
    assert ai.validate(clean, shifted, "null_block", 0, "_t") == [
        "exactly_one_value_column_changed"
    ]
    scattered = clean.copy()
    scattered.loc[[0, 10, 20, 30], "a"] = np.nan
    assert ai.validate(clean, scattered, "null_block", 0, "_t") == [
        "one_block_of_the_requested_size"
    ]
    swapped = clean.copy()
    swapped.loc[[0, 1], "a"] = swapped.loc[[1, 0], "a"].to_numpy()
    assert ai.validate(clean, swapped, "null_block", 0, "_t") == [
        "only_missing_values_added",
        "one_block_of_the_requested_size",
    ]
    assert ai.validate(clean, swapped, "stuck_value", 0, "_t") == ["changed_rows_hold_one_value"]
    far = clean.copy()
    far.loc[[0, 39], "a"] = 1.0
    assert ai.validate(clean, far, "stuck_value", 0, "_t") == [
        "within_one_block_of_the_requested_size"
    ]
    assert ai.validate(clean, clean.assign(a=clean.a + 1), "spread_change", 0, "_t") == [
        "mean_kept",
        "spread_scaled",
    ]


def test_the_ramp_rises_linearly_to_its_peak_inside_the_window():
    out, window = ai.ramp(np.zeros(8), 2, 4, 2.0)
    assert out.tolist() == [0, 0, 0.5, 1.0, 1.5, 2.0, 0, 0] and window == (2, 6)
    assert ai.ramp(np.zeros(4), 0, 4, -4.0)[0].tolist() == [-1.0, -2.0, -3.0, -4.0]
    assert ai.ramp(np.zeros(4), 2, 2, 1.0)[1] == (2, 4)
    for bad in ((-1, 2, 1.0), (0, 1, 1.0), (3, 2, 1.0), (0, 2, 0.0)):
        with pytest.raises(ai.Ineffective, match="ramp"):
            ai.ramp(np.zeros(4), *bad)


def test_integer_columns_take_nulls_and_fractional_ramps():
    clean = batch(10).assign(a=np.arange(10))
    out = ai.apply(clean, "null_block", 0, np.random.default_rng(0), "_t")
    assert int(out.a.isna().sum()) == 2
    assert ai.validate(clean, out, "null_block", 0, "_t") == []
    flat = batch(10).assign(a=np.arange(10))
    assert ai.apply(flat, "stuck_value", 0, np.random.default_rng(0), "_t").a.dtype == float
    assert ai.ramp(np.array([5, 5, 5]), 0, 2, 1.0)[0].tolist() == [5.5, 6.0, 5.0]


def test_a_two_row_block_is_valid_on_a_short_load():
    clean = batch(5)
    out = ai.apply(clean, "null_block", 0, np.random.default_rng(0), "_t")
    assert ai.validate(clean, out, "null_block", 0, "_t") == []


@pytest.mark.parametrize("rows", [[0, 1, 2, 30], [0, 10, 11, 12], [0, 1, 2, 4, 5, 6, 7, 8]])
def test_scattered_nulls_are_not_one_block(rows):
    clean = batch()
    out = clean.copy()
    out.loc[rows[:4], "a"] = np.nan
    assert ai.validate(clean, out, "null_block", 0, "_t") == ["one_block_of_the_requested_size"]


@pytest.mark.parametrize("rows", [[0, 1, 30], [0, 8], [0, 20, 21]])
def test_a_stuck_value_spread_wider_than_the_block_is_refused(rows):
    clean = batch()
    out = clean.copy()
    out.loc[rows, "a"] = 1.0
    assert ai.validate(clean, out, "stuck_value", 0, "_t") == [
        "within_one_block_of_the_requested_size"
    ]


def test_refusal_messages_are_exact():
    with pytest.raises(ai.Ineffective) as caught:
        ai.apply(batch().assign(a=1.0), "null_block", 0, np.random.default_rng(0), "_t")
    assert str(caught.value) == "every column is constant"
    with pytest.raises(ai.Ineffective) as caught:
        ai.ramp(np.zeros(4), 0, 1, 1.0)
    assert str(caught.value) == (
        "a ramp needs a window of two or more rows inside the series and a peak"
    )


def test_a_nullable_integer_column_with_a_missing_value_is_supported():
    values = pd.array([*range(1, 40), None], dtype="Int64")
    clean = batch().assign(a=values)
    out = ai.apply(clean, "null_block", 0, np.random.default_rng(3), "_t")
    assert ai.validate(clean, out, "null_block", 0, "_t") == []
