"""Row-level extraction faults of the taxonomy (D7 disguised missing, D10 misaligned)."""

from __future__ import annotations

import injection_rows as ir
import numpy as np
import pandas as pd
import pytest

from contracts.operator import FaultInjector


def _frame(n=40):
    rng = np.random.default_rng(0)
    return pd.DataFrame(
        {"a": rng.normal(10, 2, n), "b": rng.normal(50, 5, n), "c": rng.normal(-3, 1, n)}
    )


@pytest.mark.parametrize("operator", [ir.disguised_missing, ir.misaligned_fields])
def test_operators_meet_the_fault_injector_contract(operator):
    assert isinstance(operator, FaultInjector)
    frame = _frame()
    before = frame.copy()
    out, truth = operator(frame, 3, 5)
    pd.testing.assert_frame_equal(frame, before)  # the input is never modified
    assert len(truth) == 5 and len(set(truth)) == 5
    changed = {i for i in frame.index if not frame.loc[i].equals(out.loc[i])}
    assert changed == set(truth)  # only the named rows differ
    out2, truth2 = operator(frame, 3, 5)
    pd.testing.assert_frame_equal(out, out2)  # same seed, same result
    assert truth == truth2
    assert operator(frame, 4, 5)[1] != truth  # another seed, another draw


def test_disguised_missing_writes_a_sentinel_the_column_never_uses_in_one_cell_per_row():
    frame = _frame()
    frame.loc[0, "a"] = 0.0  # 0 is used by the column, so it cannot be the disguised sentinel for a
    out, truth = ir.disguised_missing(frame, 1, 8)
    for row in truth:
        diff = [c for c in frame.columns if frame.loc[row, c] != out.loc[row, c]]
        assert len(diff) == 1
        column = diff[0]
        value = out.loc[row, column]
        assert value in ir.SENTINELS
        assert value not in frame[column].to_numpy()
    assert not out.isna().any().any()  # disguised: the cell is not missing in the table's own sense


def test_disguised_missing_refuses_a_column_set_without_a_free_sentinel():
    frame = pd.DataFrame({"a": list(ir.SENTINELS) * 3})
    with pytest.raises(ValueError, match="no free sentinel"):
        ir.disguised_missing(frame, 1, 2)


def test_misaligned_fields_swaps_two_columns_inside_the_row_and_keeps_the_row_multiset():
    frame = _frame()
    out, truth = ir.misaligned_fields(frame, 2, 6)
    for row in truth:
        before, after = frame.loc[row].to_numpy(), out.loc[row].to_numpy()
        assert sorted(before) == sorted(after) and not np.array_equal(before, after)
        assert int((before != after).sum()) == 2  # exactly one swap


def test_the_count_must_fit_the_table():
    with pytest.raises(ValueError, match="count"):
        ir.misaligned_fields(_frame(5), 1, 6)
    with pytest.raises(ValueError, match="count"):
        ir.disguised_missing(_frame(5), 1, 0)
    with pytest.raises(ValueError, match="two columns"):
        ir.misaligned_fields(pd.DataFrame({"a": [1.0, 2.0, 3.0]}), 1, 1)


def test_rows_with_equal_values_are_not_selected_for_a_swap():
    frame = pd.DataFrame({"a": [1.0] * 10 + [1.0, 2.0], "b": [1.0] * 10 + [2.0, 1.0]})
    out, truth = ir.misaligned_fields(frame, 5, 2)
    assert sorted(truth) == [10, 11]
    assert list(out.loc[10]) == [2.0, 1.0]


def test_every_row_can_be_chosen_and_the_messages_are_exact():
    frame = _frame(6)
    assert sorted(ir.disguised_missing(frame, 1, 6)[1]) == list(frame.index)
    assert sorted(ir.misaligned_fields(frame, 1, 6)[1]) == list(frame.index)
    with pytest.raises(ValueError, match=r"^no free sentinel in any column$"):
        ir.disguised_missing(pd.DataFrame({"a": list(ir.SENTINELS)}), 1, 1)
    with pytest.raises(ValueError, match=r"^misaligned fields need at least two columns$"):
        ir.misaligned_fields(pd.DataFrame({"a": [1.0, 2.0]}), 1, 1)
    flat = pd.DataFrame({"a": [1.0, 1.0, 1.0], "b": [1.0, 1.0, 1.0]})
    with pytest.raises(
        ValueError, match=r"^count exceeds the rows whose two chosen fields differ$"
    ):
        ir.misaligned_fields(flat, 1, 1)
    with pytest.raises(ValueError, match=r"^count must be between 1 and the number of rows \(5\)$"):
        ir.disguised_missing(_frame(5), 1, 6)
