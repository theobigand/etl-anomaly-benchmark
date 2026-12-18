"""D7 and D10 reach the P-TAB engine path as operators without a severity parameter."""

from __future__ import annotations

import numpy as np
import obs_failures as of
import pandas as pd
import protocol_engine as pe
import pytest
import unit_executor as ue

ROW_OPERATORS = ("disguised_missing", "misaligned_fields")


def _frame(n=300, seed=0):
    rng = np.random.default_rng(seed)
    return pd.DataFrame(
        {
            "a": rng.normal(50, 5, n),
            "b": rng.normal(10, 2, n),
            "label": rng.choice(["x", "y"], n),
            "flag": rng.random(n) > 0.5,
        },
        index=[f"r{i}" for i in range(n)],
    )


def _config(operator, severity=0.0):
    return ue.ExecutionConfig(
        protocol="P-TAB", detector="zscore", operator=operator, severity=severity
    )


@pytest.mark.parametrize("operator", ROW_OPERATORS)
def test_the_operators_are_registered_for_the_tabular_protocol_only(operator):
    assert operator in pe.OPERATORS["P-TAB"]
    assert all(operator not in ops for p, ops in pe.OPERATORS.items() if p != "P-TAB")


@pytest.mark.parametrize("operator", ROW_OPERATORS)
def test_truth_is_the_changed_rows_and_the_run_is_deterministic(operator):
    frame = _frame()
    before = frame.copy()
    out, truth = pe._inject_test("P-TAB", frame, 12, 4, operator=operator)
    again, truth_again = pe._inject_test("P-TAB", frame, 12, 4, operator=operator)
    assert frame.equals(before) and out.equals(again) and truth == truth_again
    assert len(truth) == 12 and pe.injected_units_changed("P-TAB", frame, out, truth)
    changed = {str(i) for i in frame.index if not frame.loc[i].equals(out.loc[i])}
    assert changed == set(truth)
    assert list(out.columns) == list(frame.columns) and (out.dtypes == frame.dtypes).all()


@pytest.mark.parametrize("operator", ROW_OPERATORS)
def test_only_numeric_columns_are_touched(operator):
    frame = _frame()
    out, _ = pe._inject_test("P-TAB", frame, 25, 1, operator=operator)
    assert out["label"].equals(frame["label"]) and out["flag"].equals(frame["flag"])


def test_a_disguised_missing_cell_is_not_a_null_and_a_swap_keeps_the_row_values():
    frame = _frame()
    out, truth = pe._inject_test("P-TAB", frame, 10, 2, operator="disguised_missing")
    assert out.isna().sum().sum() == frame.isna().sum().sum()
    swapped, rows = pe._inject_test("P-TAB", frame, 10, 2, operator="misaligned_fields")
    for r in rows:
        assert sorted(swapped.loc[r, ["a", "b"]]) == sorted(frame.loc[r, ["a", "b"]])


def test_a_table_without_enough_numeric_columns_is_inapplicable():
    one = _frame()[["a", "label"]]
    with pytest.raises(
        of.InapplicableFailure, match=r"^misaligned_fields needs 2 numeric column\(s\), found 1$"
    ):
        pe._inject_test("P-TAB", one, 3, 0, operator="misaligned_fields")
    none = _frame()[["label", "flag"]]
    with pytest.raises(
        of.InapplicableFailure, match=r"^disguised_missing needs 1 numeric column\(s\), found 0$"
    ):
        pe._inject_test("P-TAB", none, 3, 0, operator="disguised_missing")


def test_more_faults_than_rows_is_inapplicable():
    with pytest.raises(
        of.InapplicableFailure,
        match=r"^disguised_missing: count must be between 1 and the number of rows \(5\)$",
    ):
        pe._inject_test("P-TAB", _frame(5), 6, 0, operator="disguised_missing")


def test_a_boolean_column_is_not_numeric_for_these_operators():
    only_flags = _frame()[["a", "flag"]]
    with pytest.raises(of.InapplicableFailure, match="found 1$"):
        pe._inject_test("P-TAB", only_flags, 3, 0, operator="misaligned_fields")


def test_integer_columns_keep_their_dtype():
    frame = pd.DataFrame({"a": np.arange(60), "b": np.arange(60) * 2}, index=range(60))
    out, _ = pe._inject_test("P-TAB", frame, 5, 1, operator="misaligned_fields")
    assert (out.dtypes == frame.dtypes).all()


@pytest.mark.parametrize("operator", ROW_OPERATORS)
def test_these_operators_take_no_severity(operator):
    ue.validate_config(_config(operator))
    with pytest.raises(ValueError, match="^an operator without a severity has severity 0"):
        ue.validate_config(_config(operator, 2.0))


def test_other_operators_still_need_a_positive_severity_and_registered_none():
    with pytest.raises(ValueError, match="any other needs a positive severity"):
        ue.validate_config(_config("scale", 0.0))
    with pytest.raises(ValueError, match="^an operator without a severity has severity 0"):
        ue.validate_config(_config("registered", 1.0))


@pytest.mark.parametrize("operator", ROW_OPERATORS)
def test_the_engine_evaluates_a_run_with_the_operator(operator):
    result = pe.evaluate_data(
        "P-TAB", _frame(400), None, seed=3, faults=15, operator=operator, use_rule_baseline=True
    )
    assert len(result["detail"]["truth"]) == 15 and result["positives"] == 15
    assert all(result["checks"].values())


def test_a_sentinel_that_does_not_fit_the_column_type_leaves_the_column_widened():
    frame = pd.DataFrame({"u": np.arange(1, 61, dtype="uint8")}, index=range(60))
    out, truth = pe._inject_test("P-TAB", frame, 4, 0, operator="disguised_missing")
    assert len(truth) == 4
    assert out["u"].dtype == np.float64
    assert (out["u"] == -999.0).sum() == 4
