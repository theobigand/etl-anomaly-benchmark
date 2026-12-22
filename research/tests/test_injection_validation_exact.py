"""Pinned check names and one targeted negative control per check of the injection validators."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import injection_mechanisms as im  # noqa: E402
import injection_validation as iv  # noqa: E402
import protocol_engine as pe  # noqa: E402
import test_injection_mechanisms as base  # noqa: E402

GENERAL = {
    "shape_and_columns_unchanged",
    "labels_unique_and_in_table",
    "every_labelled_row_changed",
    "no_unlabelled_row_changed",
    "requested_count_reached",
}
SPECIFIC = {
    "shift": {"one_numeric_column_changed", "shift_equals_severity_in_spreads"},
    "scale": {
        "one_numeric_column_changed",
        "value_equals_factor_times_original",
        "original_was_not_zero",
    },
    "disguised_missing": {
        "exactly_one_cell_per_row",
        "cell_not_missing_after",
        "placeholder_absent_elsewhere_in_column",
    },
    "misaligned_fields": {"two_columns_exchanged", "values_exchanged_up_to_integer_truncation"},
    "misaligned_fields_v2": {"two_columns_exchanged", "exchange_is_exact"},
    "embedded_value": {"exactly_one_cell_per_row", "another_value_of_the_row_is_appended"},
    "invalid_category": {
        "exactly_one_cell_per_row",
        "cell_was_text_and_stays_text",
        "new_code_never_held_by_the_column",
    },
    "malformed_format": {
        "exactly_one_cell_per_row",
        "cell_was_text_and_stays_text",
        "one_character_replaced_by_hash",
    },
    "shift_correlated": {
        "at_least_two_columns_changed",
        "same_columns_in_every_row",
        "displacement_norm_equals_severity",
        "identical_displacement_in_every_row",
    },
    "collective_shift": {
        "one_numeric_column_changed",
        "identical_shift_in_every_row",
        "shift_equals_severity_in_spreads",
        "rows_are_closer_than_random_groups",
    },
    "missing_random": {
        "exactly_one_cell_per_row",
        "cell_became_missing",
        "conditioning_column_untouched",
    },
    "missing_conditional": {
        "exactly_one_cell_per_row",
        "cell_became_missing",
        "conditioning_column_untouched",
        "rows_in_upper_quartile_of_condition",
    },
    "duplicate_row": {"row_equals_an_unlabelled_row", "row_differed_before"},
    "near_duplicate_row": {"exactly_one_cell_differs_from_a_source"},
    "order_violation": {
        "two_columns_exchanged",
        "same_pair_in_every_row",
        "values_exchanged",
        "pair_ordered_before_in_every_complete_row",
        "order_broken_in_labelled_rows",
    },
    "representation_variant": {
        "exactly_one_cell_per_row",
        "cell_was_text_and_stays_text",
        "same_text_up_to_case_and_trailing_space",
    },
    "text_typo": {
        "exactly_one_cell_per_row",
        "cell_was_text_and_stays_text",
        "two_adjacent_characters_exchanged",
    },
}
SEVERITY = {"shift": 4.0, "scale": 30.0, **base.SEVERITY}


def run(operator: str, data=None, count: int = 20, seed: int = 3):
    data = base.table() if data is None else data
    severity = SEVERITY.get(operator, 0.0)
    if operator in base.NEW:
        out, truth = base.apply(operator, data, seed, count)
    else:
        out, truth = pe._inject_test(
            "P-TAB", data, count, seed, operator=operator, severity=severity
        )
    return data, out, truth, severity


def check(operator, data, out, truth, severity=None, count=20, **extra):
    severity = SEVERITY.get(operator, 0.0) if severity is None else severity
    return iv.validate(operator, data, out, truth, severity, count, **extra)


def test_the_validated_operators_are_exactly_the_pinned_ones():
    assert set(SPECIFIC) == set(iv.VALIDATED)


@pytest.mark.parametrize("operator", iv.VALIDATED)
def test_each_validator_reports_exactly_its_pinned_checks(operator):
    data, out, truth, severity = run(operator)
    result = check(operator, data, out, truth, severity)
    assert result.passed and set(result.checks) == GENERAL | SPECIFIC[operator]
    assert result.operator == operator
    assert check(operator, data, out, truth, severity, count=None).checks.keys() == (
        set(result.checks) - {"requested_count_reached"}
    )


def test_an_unknown_operator_is_refused_by_name():
    with pytest.raises(KeyError, match="no validator for operator 'nothing'"):
        iv.validate("nothing", base.table(), base.table(), [])


def test_the_defaults_are_no_severity_no_count_and_the_registered_near_tolerance():
    data, out, truth, _ = run("shift")
    assert "requested_count_reached" not in iv.validate("shift", data, out, truth, 4.0).checks
    assert not iv.validate("shift", data, out, truth).passed  # severity defaults to zero
    data, out, truth, _ = run("near_duplicate_row")
    assert iv.validate("near_duplicate_row", data, out, truth).passed


def cell(data, out, truth):
    column = next(c for c in ("id", "country") if out.loc[truth[0], c] != data.loc[truth[0], c])
    return truth[0], column


def tamper_cell(frame, label, column, value):
    frame = frame.copy()
    frame.loc[label, column] = value
    return frame


def failed(operator, data, out, truth, **kwargs):
    return set(check(operator, data, out, truth, **kwargs).failed)


def test_a_second_changed_column_and_a_different_column_per_row_break_the_one_column_rule():
    for operator in ("shift", "scale", "collective_shift"):
        data, out, truth, _ = run(operator)
        column = next(c for c in out.columns if not out[c].equals(data[c]) and c in data)
        other = "low" if column != "low" else "high"
        bad = tamper_cell(out, truth[0], other, out.loc[truth[0], other] + 1.0)
        assert "one_numeric_column_changed" in failed(operator, data, bad, truth)
        split = data.copy()
        split.loc[truth[0], "a"] += 1.0
        split.loc[truth[1], "b"] += 1.0
        assert "one_numeric_column_changed" in failed(operator, data, split, truth[:2], count=2)


def test_a_relative_error_of_a_millionth_is_rejected_for_shift_scale_and_the_joint_shift():
    for operator in ("shift", "scale", "shift_correlated", "collective_shift"):
        data, out, truth, _ = run(operator)
        if operator == "shift_correlated":
            columns = [c for c in out.columns if c in data and not out[c].equals(data[c])]
            bad = out.copy()
            bad.loc[truth, columns] = data.loc[truth, columns] + (
                out.loc[truth, columns] - data.loc[truth, columns]
            ) * (1 + 1e-7)
            assert "displacement_norm_equals_severity" in failed(operator, data, bad, truth)
            continue
        column = next(c for c in out.columns if c in data and not out[c].equals(data[c]))
        bad = out.copy()
        bad.loc[truth, column] = data.loc[truth, column] + (
            out.loc[truth, column] - data.loc[truth, column]
        ) * (1 + 1e-7)
        name = (
            "value_equals_factor_times_original"
            if operator == "scale"
            else "shift_equals_severity_in_spreads"
        )
        assert name in failed(operator, data, bad, truth)


def test_the_scale_check_uses_the_registered_factor_and_rejects_a_zero_original():
    data, out, truth, _ = run("scale")
    column = next(c for c in out.columns if c in data and not out[c].equals(data[c]))
    ten = data.copy()
    ten.loc[truth, column] = data.loc[truth, column] * 10.0
    assert iv.validate("scale", data, ten, truth, 0.0, 20).passed
    assert "value_equals_factor_times_original" in failed("scale", data, ten, truth)
    one = data.copy()
    one.loc[truth[0], column] = 1.0
    scaled = one.copy()
    scaled.loc[truth, column] = one.loc[truth, column] * 30.0
    assert check("scale", one, scaled, truth).passed
    zero = one.copy()
    zero.loc[truth[0], column] = 0.0
    bad = zero.copy()
    bad.loc[truth, column] = zero.loc[truth, column] * 30.0
    bad.loc[truth[0], column] = 5.0
    assert "original_was_not_zero" in failed("scale", zero, bad, truth)


def test_a_joint_shift_of_two_columns_passes_and_one_column_or_mixed_columns_fail():
    data = base.table()[["a", "b", "id"]]
    out, truth = base.apply("shift_correlated", data)
    assert check("shift_correlated", data, out, truth).passed
    one = data.copy()
    one.loc[truth, "a"] = out.loc[truth, "a"]
    result = failed("shift_correlated", data, one, truth)
    assert result >= {"at_least_two_columns_changed", "displacement_norm_equals_severity"} or (
        "at_least_two_columns_changed" in result
    )
    assert (
        "displacement_norm_equals_severity"
        not in set(check("shift_correlated", data, one, truth).checks)
        or "identical_displacement_in_every_row"
        in set(check("shift_correlated", data, one, truth).checks)
        is False
    )
    mixed = out.copy()
    mixed.loc[truth[0], "b"] = data.loc[truth[0], "b"]
    assert "same_columns_in_every_row" in failed("shift_correlated", data, mixed, truth)
    data, out, truth, _ = run("shift_correlated")
    columns = [c for c in out.columns if c in data and not out[c].equals(data[c])]
    uneven = out.copy()
    uneven.loc[truth[1], columns[0]] += 0.5 * data[columns[0]].std()
    assert "identical_displacement_in_every_row" in failed("shift_correlated", data, uneven, truth)


def test_a_group_shift_needs_equal_shifts_and_checks_the_locality_only_from_three_rows():
    data, out, truth, _ = run("collective_shift")
    column = next(c for c in out.columns if c in data and not out[c].equals(data[c]))
    uneven = out.copy()
    uneven.loc[truth[1], column] += 0.5 * data[column].std()
    assert "identical_shift_in_every_row" in failed("collective_shift", data, uneven, truth)
    for count, present in ((2, False), (3, True), (4, True)):
        small, rows = base.apply("collective_shift", data, 3, count)
        keys = check("collective_shift", data, small, rows, count=count).checks
        assert ("rows_are_closer_than_random_groups" in keys) is present
    scattered = data.copy()
    rows = list(data.index[::40][:5])
    scattered.loc[rows, "a"] = data.loc[rows, "a"] + 4.0 * data["a"].std()
    assert "rows_are_closer_than_random_groups" in failed(
        "collective_shift", data, scattered, [str(r) for r in rows], count=5
    )


def test_a_blanked_cell_must_become_missing_and_leave_the_conditioning_column_alone():
    for operator in ("missing_random", "missing_conditional"):
        data, out, truth, _ = run(operator)
        column = next(
            c
            for c in out.columns
            if pd.isna(out.loc[truth[0], c]) and not pd.isna(data.loc[truth[0], c])
        )
        refilled = out.copy()
        refilled.loc[truth[0], column] = data.loc[truth[0], column]
        assert failed(operator, data, refilled, truth) >= {"every_labelled_row_changed"}
        value = out.copy()
        value[column] = value[column].astype(object)
        value.loc[truth[0], column] = "x"
        assert "cell_became_missing" in failed(operator, data, value, truth)
        condition = im.usable_numeric(data)[0]
        touched = out.copy()
        touched.loc[truth[0], condition] = np.nan
        assert "conditioning_column_untouched" in failed(operator, data, touched, truth)
    exact = pd.DataFrame(
        {"a": [1.0] * 8 + [5.0, 5.0], "t": list("abcdefghij")}, index=list("abcdefghij")
    )
    out = exact.copy()
    out.loc["a", "t"] = None
    assert check("missing_conditional", exact, out, ["a"], count=1).passed
    out2 = exact.copy()
    out2.loc["a", "a"] = np.nan
    assert "cell_became_missing" not in failed("missing_conditional", exact, out2, ["a"], count=1)
    below = exact.copy()
    below.loc["i", "a"] = 0.5
    changed = below.copy()
    changed.loc["i", "t"] = None
    assert "rows_in_upper_quartile_of_condition" in failed(
        "missing_conditional", below, changed, ["i"], count=1
    )


def test_a_duplicate_must_equal_an_unlabelled_row_and_a_near_copy_is_bounded_by_the_severity():
    data, out, truth, _ = run("duplicate_row")
    unchanged = out.copy()
    unchanged.loc[truth[0]] = data.loc[truth[0]]
    assert "every_labelled_row_changed" in failed("duplicate_row", data, unchanged, truth)
    novel = out.copy()
    novel.loc[truth[0], "a"] = 12345.0
    assert "row_equals_an_unlabelled_row" in failed("duplicate_row", data, novel, truth)
    data, out, truth, _ = run("near_duplicate_row")
    assert check("near_duplicate_row", data, out, truth, 0.05).passed
    bigger = im.near_duplicate_row(data, 3, 20, 0.075)
    assert "exactly_one_cell_differs_from_a_source" in failed(
        "near_duplicate_row", data, bigger[0], bigger[1], severity=0.05
    )
    assert iv.validate("near_duplicate_row", data, bigger[0], bigger[1], 0.0, 20).failed == [
        "exactly_one_cell_differs_from_a_source"
    ]
    exact, exact_rows = base.apply("duplicate_row", data)
    assert "exactly_one_cell_differs_from_a_source" in failed(
        "near_duplicate_row", data, exact, exact_rows, severity=0.05
    )


def test_the_order_validator_follows_the_pair_in_any_column_order_and_equal_rows():
    data = base.table()[["high", "low", "id"]]
    out, truth = base.apply("order_violation", data)
    assert check("order_violation", data, out, truth).passed
    tie = data.copy()
    tie.loc[tie.index[-1], "low"] = tie.loc[tie.index[-1], "high"]
    out, truth = base.apply("order_violation", tie)
    assert check("order_violation", tie, out, truth).passed
    data, out, truth, _ = run("order_violation")
    half = out.copy()
    half.loc[truth[0], "high"] = data.loc[truth[0], "high"] + 100.0
    assert "values_exchanged" in failed("order_violation", data, half, truth)
    violated = data.copy()
    violated.loc[violated.index[-1], ["low", "high"]] = [9.0, 1.0]
    out = violated.copy()
    out.loc[truth[0], ["low", "high"]] = violated.loc[truth[0], ["high", "low"]].to_numpy()
    assert "pair_ordered_before_in_every_complete_row" in failed(
        "order_violation", violated, out, truth[:1], count=1
    )
    flat = data.copy()
    flat["high"] = flat["low"]
    swapped = flat.copy()
    swapped.loc[truth, "low"] = flat.loc[truth, "low"] + 1.0
    swapped.loc[truth, "high"] = flat.loc[truth, "high"] + 2.0
    assert "pair_ordered_before_in_every_complete_row" in failed(
        "order_violation", flat, swapped, truth
    )
    data, out, truth, _ = run("order_violation")
    equal = out.copy()
    equal.loc[truth[0], ["low", "high"]] = data.loc[truth[0], "high"] + 1.0
    assert "order_broken_in_labelled_rows" in failed("order_violation", data, equal, truth)
    split = out.copy()
    split.loc[truth[1], ["low", "high"]] = data.loc[truth[1], ["low", "high"]].to_numpy()
    split.loc[truth[1], ["a", "low"]] = data.loc[truth[1], ["low", "a"]].to_numpy()
    assert "same_pair_in_every_row" in failed("order_violation", data, split, truth)


def test_each_text_validator_names_what_it_found_wrong():
    for operator in ("invalid_category", "malformed_format", "representation_variant", "text_typo"):
        data, out, truth, _ = run(operator)
        _, column = cell(data, out, truth)
        row = next(t for t in truth if out.loc[t, column] != data.loc[t, column])
        number = out.copy()
        number[column] = number[column].astype(object)
        number.loc[row, column] = 7
        result = check(operator, data, number, truth)
        assert "cell_was_text_and_stays_text" in result.failed
        assert set(result.checks) == GENERAL | {
            "exactly_one_cell_per_row",
            "cell_was_text_and_stays_text",
        }
    data, out, truth, _ = run("text_typo")
    blank = data.copy()
    blank.loc[truth[0], "id"] = np.nan
    changed = blank.copy()
    changed.loc[truth[0], "id"] = "ab"
    assert "cell_was_text_and_stays_text" in failed("text_typo", blank, changed, truth[:1], count=1)
    changed_in_category = iv.validate("invalid_category", blank, changed, truth[:1], 0.0, 1)
    assert changed_in_category.passed and changed_in_category.notes["replaced_missing_cells"] == 1
    data, out, truth, _ = run("invalid_category")
    held = out.copy()
    _, column = cell(data, out, truth)
    held.loc[truth[0], column] = next(
        v for v in data[column].unique() if v != data.loc[truth[0], column]
    )
    assert "new_code_never_held_by_the_column" in failed("invalid_category", data, held, truth)
    data, out, truth, _ = run("malformed_format")
    _, column = cell(data, out, truth)
    two = out.copy()
    two.loc[truth[0], column] = "##" + str(data.loc[truth[0], column])[2:]
    nohash = out.copy()
    nohash.loc[truth[0], column] = str(data.loc[truth[0], column])[:-1] + "!"
    longer = out.copy()
    longer.loc[truth[0], column] = str(data.loc[truth[0], column]) + "#"
    for bad in (two, nohash, longer):
        assert "one_character_replaced_by_hash" in failed("malformed_format", data, bad, truth)
    data, out, truth, _ = run("representation_variant")
    _, column = cell(data, out, truth)
    other = out.copy()
    other.loc[truth[0], column] = "zzz"
    assert "same_text_up_to_case_and_trailing_space" in failed(
        "representation_variant", data, other, truth
    )
    data, out, truth, _ = run("text_typo")
    _, column = cell(data, out, truth)
    for bad_value in ("zzzz", str(data.loc[truth[0], column])[::-1]):
        bad = out.copy()
        bad.loc[truth[0], column] = bad_value
        assert "two_adjacent_characters_exchanged" in failed("text_typo", data, bad, truth)


def test_the_general_checks_are_each_necessary():
    data, out, truth, severity = run("shift")
    assert "shape_and_columns_unchanged" in failed("shift", data, out.iloc[:-1], truth)
    renamed = out.rename(columns={"a": "z"})
    assert "shape_and_columns_unchanged" in failed("shift", data, renamed, truth)
    reindexed = out.copy()
    reindexed.index = [f"q{i}" for i in range(len(out))]
    assert "shape_and_columns_unchanged" in failed("shift", data, reindexed, truth)
    assert "labels_unique_and_in_table" in failed("shift", data, out, truth + truth[:1])
    assert "labels_unique_and_in_table" in failed("shift", data, out, [*truth[:-1], "absent"])
    result = check("shift", data, out, [])
    assert "every_labelled_row_changed" in result.failed
    assert iv.validate("shift", data, out, truth, severity, 21).failed == [
        "requested_count_reached"
    ]
    assert check("shift", data, out.iloc[:-1], truth).checks.keys() == {
        "shape_and_columns_unchanged",
        "labels_unique_and_in_table",
    }


def test_the_helpers_compare_missing_values_and_keys_exactly():
    assert iv._same(np.nan, None) and iv._same(1, 1.0) and not iv._same(1, 2)
    assert not iv._same(np.nan, 1) and not iv._same(1, np.nan)
    frame = pd.DataFrame({"a": [1.0, np.nan, 2.0], "b": ["x", None, "y"]})
    assert iv._keys(frame) == [(1.0, "x"), (None, None), (2.0, "y")]
    assert iv._keys(pd.DataFrame({"t": [None, ""]})) == [(None,), ("",)]
    assert iv._usable(
        pd.DataFrame({"a": [1, 2], "c": [1, 1], "f": [True, False], "t": ["x", "y"]})
    ) == ["a"]
    assert iv._usable(pd.DataFrame({"a": [1.0, np.nan, np.nan], "b": [1.0, 2.0, np.nan]})) == ["b"]
    assert iv._usable(pd.DataFrame({"a": [1.0, 2.0, np.nan]})) == ["a"]
    before = pd.DataFrame({"a": [1.0, np.nan]}, index=["p", "q"])
    after = pd.DataFrame({"a": [2.0, np.nan]}, index=["x", "y"])
    assert iv._diff(before, after).to_numpy().tolist() == [[True], [False]]


def test_defaults_and_the_severity_that_the_engine_passes_are_used():
    data, out, truth, _ = run("scale")
    column = next(c for c in out.columns if c in data and not out[c].equals(data[c]))
    ten = data.copy()
    ten.loc[truth, column] = data.loc[truth, column] * 10.0
    assert iv.validate("scale", data, ten, truth).passed  # the registered factor is 10
    data, out, truth, _ = run("near_duplicate_row")
    wide, rows = im.near_duplicate_row(data, 3, 20, 0.25)
    assert iv.validate("near_duplicate_row", data, wide, rows, 0.25, 20).passed
    assert not iv.validate("near_duplicate_row", data, wide, rows, 0.0, 20).passed


def test_a_row_with_two_changed_cells_fails_the_per_cell_checks_of_a_placeholder():
    data, out, truth, _ = run("disguised_missing")
    more = out.copy()
    changed = next(c for c in out.columns if out.loc[truth[0], c] != data.loc[truth[0], c])
    other = "id" if changed != "id" else "country"
    more.loc[truth[0], other] = "extra"
    result = failed("disguised_missing", data, more, truth)
    assert {"cell_not_missing_after", "placeholder_absent_elsewhere_in_column"} <= result


def test_an_equal_row_does_not_reverse_the_pair_and_the_pair_is_read_in_column_order():
    data = base.table()[["low", "high", "id"]]
    data.loc[data.index[-1], "low"] = data.loc[data.index[-1], "high"]
    out, truth = base.apply("order_violation", data)
    assert check("order_violation", data, out, truth).passed


def test_a_category_cell_that_was_not_text_is_refused():
    data, out, truth, _ = run("invalid_category")
    bad = out.copy()
    bad["a"] = bad["a"].astype(object)
    bad.loc[truth[0], "a"] = "ERR"
    bad.loc[truth[0], ["id", "country"]] = data.loc[truth[0], ["id", "country"]].to_numpy()
    assert "cell_was_text_and_stays_text" in failed("invalid_category", data, bad, truth)
    blank = data.copy()
    column = next(c for c in ("id", "country") if out.loc[truth[0], c] != data.loc[truth[0], c])
    blank.loc[truth[0], column] = None
    result = iv.validate("invalid_category", blank, out, truth, 0.0, 20)
    assert result.notes["replaced_missing_cells"] == 1


def test_values_that_cannot_be_compared_are_different_and_a_full_labelling_is_accepted():
    assert iv._same(pd.NA, 1) is False
    two = pd.DataFrame({"x": [1.0, 2.0], "y": [3.0, 4.0]}, index=["p", "q"])
    after = pd.DataFrame({"x": [3.0, 4.0], "y": [1.0, 2.0]}, index=["p", "q"])
    assert iv.validate("misaligned_fields", two, after, ["p", "q"], 0.0, 2).passed


def test_one_moved_value_and_one_unrelated_value_are_not_an_exchange():
    data = pd.DataFrame({"x": [1.0, 2.0], "y": [3.0, 4.0]}, index=["p", "q"])
    half = data.copy()
    half.loc["p", ["x", "y"]] = [9.0, 1.0]
    result = iv.validate("misaligned_fields", data, half, ["p"], 0.0, 1)
    assert "values_exchanged_up_to_integer_truncation" in result.failed
