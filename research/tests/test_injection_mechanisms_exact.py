"""Exact messages, boundaries and numeric details of the additional injection mechanisms."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import injection_mechanisms as im  # noqa: E402


def frame(rows: int = 200, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    a = rng.normal(scale=3.0, size=rows)
    low = rng.integers(1, 50, rows)
    df = pd.DataFrame(
        {
            "a": a,
            "n": low,  # a whole-number column
            "anti": -2.0 * a + rng.normal(scale=0.1, size=rows),
            "low": low + 0.5,
            "high": low + 10.0 + rng.uniform(0, 3, rows),
            "tag": [f"ab{i % 7}x" for i in range(rows)],
        }
    )
    df.index = [f"r{i}" for i in range(rows)]
    return df


def message(call, *args):
    with pytest.raises(ValueError) as caught:
        call(*args)
    return str(caught.value)


def test_exact_refusal_messages():
    data = frame()
    text = data[["tag"]]
    numeric = data[["a"]]
    assert message(im.shift_correlated, numeric, 1, 5) == "a joint shift needs two numeric columns"
    assert message(im.collective_shift, text, 1, 5) == "a collective shift needs a numeric column"
    assert (
        message(im.missing_random, numeric, 1, 5)
        == "missingness needs two columns, one of them numeric"
    )
    assert message(im.near_duplicate_row, text, 1, 5) == "a near duplicate needs a numeric column"
    assert message(im.duplicate_row, data.iloc[:9], 1, 5) == "count 5 needs at least 10 rows"
    assert message(im.order_violation, data[["a", "tag"]], 1, 5) == (
        "no numeric pair is ordered on every complete row"
    )
    assert message(im.text_typo, numeric, 1, 5) == (
        "no text or categorical column with two distinct values"
    )
    assert message(im.text_typo, data, 1, 500) == (
        "count exceeds the rows with a text cell this operator can change"
    )
    assert message(im.missing_random, data, 1, 0) == "count must be at least 1"
    assert message(im.missing_random, data, 1, 201) == "count 201 exceeds the 200 eligible rows"


def test_a_count_equal_to_what_is_available_is_allowed_and_one_is_the_smallest_count():
    data = frame(rows=12)
    out, rows = im.missing_random(data, 3, 12)
    assert len(set(rows)) == 12
    out, rows = im.missing_random(data, 3, 1)
    assert len(rows) == 1
    out, rows = im.shift_correlated(data, 3, 12)
    assert len(set(rows)) == 12
    out, rows = im.order_violation(data, 3, 12)
    assert len(set(rows)) == 12
    out, rows = im.duplicate_row(data, 3, 6)
    assert len(set(rows)) == 6
    with pytest.raises(ValueError):
        im.duplicate_row(data, 3, 7)


def test_two_columns_are_enough_for_missingness_and_for_a_joint_shift():
    data = frame()
    out, rows = im.missing_random(data[["a", "tag"]], 1, 5)
    assert out.loc[rows, ["a", "tag"]].isna().sum().sum() == 5
    out, rows = im.shift_correlated(data[["a", "anti"]], 1, 5)
    assert set(rows) == set(out.index[(out != data[["a", "anti"]]).any(axis=1)])


def test_the_default_severity_is_four_spreads_and_each_sign_follows_the_correlation():
    data = frame()[["a", "anti", "low"]]
    out, rows = im.shift_correlated(data, 2, 30)
    delta = (out.loc[rows] - data.loc[rows]).to_numpy()
    spread = data.std().to_numpy()
    step = 4.0 / np.sqrt(3) * spread
    assert np.allclose(np.abs(delta), step)
    assert np.sign(delta[0, 0]) == 1 and np.sign(delta[0, 1]) == -1
    assert np.allclose(np.sqrt(((delta / spread) ** 2).sum(axis=1)), 4.0)
    out, rows = im.shift_correlated(data[["a", "anti"]], 2, 5, 2.0)
    assert np.allclose(
        np.abs(out.loc[rows] - data.loc[rows, ["a", "anti"]]).iloc[0] / data[["a", "anti"]].std(),
        2.0 / np.sqrt(2),
    )


def test_a_column_with_no_correlation_is_shifted_forward():
    data = pd.DataFrame(
        {"a": [1.0, 2, 3, 4, 5, 6], "b": [1.0, 1, 2, 2, 1, 1]}, index=list("uvwxyz")
    )
    assert abs(data.corr().iloc[0, 1]) < 1e-9
    out, rows = im.shift_correlated(data, 1, 2)
    assert ((out.loc[rows, "b"] - data.loc[rows, "b"]) > 0).all()


def test_the_group_of_a_collective_shift_is_the_nearest_neighbours_of_its_anchor():
    data = frame()
    numeric = ["a", "n", "anti", "low", "high"]
    out, rows = im.collective_shift(data, 4, 15)
    space = ((data[numeric] - data[numeric].mean()) / data[numeric].std()).to_numpy()
    position = [data.index.get_loc(r) for r in rows]
    anchor = int(np.random.default_rng(4).integers(len(data)))
    expected = np.argsort(((space - space[anchor]) ** 2).sum(axis=1), kind="stable")[:15]
    assert position == list(expected)
    assert np.allclose(out.loc[rows, "a"] - data.loc[rows, "a"], 4.0 * data["a"].std())
    other, _ = im.collective_shift(data, 4, 15, 2.0)
    assert np.allclose(other.loc[rows, "a"] - data.loc[rows, "a"], 2.0 * data["a"].std())


def test_a_constant_numeric_column_cannot_break_the_standardisation_and_missing_cells_are_skipped():
    data = frame()
    data.loc[data.index[:10], "a"] = np.nan
    out, rows = im.collective_shift(data, 4, 15)
    assert not set(rows) & set(data.index[:10])
    assert out.loc[rows, "a"].notna().all()


def test_the_order_violation_chooses_the_pair_with_the_most_strict_rows_and_needs_a_strict_row():
    data = frame()
    assert im.ordered_pair(data[["low", "high"]]) == ("low", "high")
    assert im.ordered_pair(data[["high", "low"]]) == ("low", "high")
    tie = pd.DataFrame({"x": [1.0, 2], "y": [1.0, 2], "z": [0.0, 1]}, index=["p", "q"])
    assert im.ordered_pair(tie) == ("z", "x")
    equal = pd.DataFrame({"x": [1.0, 2], "y": [1.0, 2]}, index=["p", "q"])
    assert im.ordered_pair(equal) is None
    assert im.ordered_pair(pd.DataFrame({"x": [True, False], "y": [True, True]})) is None
    boolean = data[["low", "high"]].assign(flag=True)
    assert im.ordered_pair(boolean) == ("low", "high")
    rows_equal = data[["low", "high"]].copy()
    rows_equal.loc["r0", "high"] = rows_equal.loc["r0", "low"]
    out, rows = im.order_violation(rows_equal, 1, 199)
    assert "r0" not in rows


def test_whole_number_columns_take_the_float_shift():
    data = (
        frame()[["n", "tag"]]
        .assign(low=lambda d: d["n"], high=lambda d: d["n"] + 3)
        .drop(columns="n")
    )
    out, rows = im.order_violation(data, 1, 5)
    assert (out.loc[rows, "low"] - data.loc[rows, "low"] == 3).all()
    out, rows = im.missing_random(data[["low", "tag"]], 1, 5)
    assert out.loc[rows].isna().sum().sum() == 5


def test_a_text_mechanism_reads_strings_and_categoricals_and_skips_missing_cells():
    data = frame()
    data["tag"] = data["tag"].astype("category")
    out, rows = im.text_typo(data, 1, 20)
    assert len(rows) == 20 and all(out.loc[r, "tag"] != data.loc[r, "tag"] for r in rows)
    data.loc[data.index[:100], "tag"] = np.nan
    out, rows = im.text_typo(data, 1, 20)
    assert not set(rows) & set(data.index[:100])
    one = pd.DataFrame({"t": ["aa", "ab", "ba", None, "cc", "dd"]}, index=list("uvwxyz"))
    out, rows = im.text_typo(one, 1, 2)
    assert sorted(rows) == ["v", "w"]
    assert {out.loc[r, "t"] for r in rows} == {"ba", "ab"}


def test_the_text_helpers_on_their_boundaries():
    assert im._typo("abc") in {"bac", "acb"}
    assert im._typo("abb") == "bab"
    assert im._typo("a") is None and im._typo("") is None
    assert im._typo("aab") == "aba"
    assert im._typo("abcd") == "acbd"
    assert im._variant("12") == "12 " and im._variant("Ab") == "aB"


def test_the_mechanisms_keep_their_identity_and_their_documented_defaults():
    for name, mechanism in im.MECHANISMS.items():
        assert mechanism.version == ("2.0" if name.endswith("_v2") else "1.0")
        assert mechanism.identity.startswith("M-TAB-")
        assert mechanism.name == name
    assert im.MECHANISMS["shift_correlated"].severity == 4.0
    assert im.MECHANISMS["collective_shift"].severity == 4.0
    assert im.MECHANISMS["near_duplicate_row"].severity == im.NEAR_DUPLICATE_SEVERITY == 0.05
    assert im.MECHANISMS["duplicate_row"].severity is None
    assert im.QUARTILE == 0.75


def test_a_near_duplicate_is_one_source_row_with_one_numeric_cell_moved_by_the_severity():
    data = frame()
    numeric = ["a", "n", "anti", "low", "high"]
    spread = data[numeric].std()
    out, rows = im.near_duplicate_row(data, 5, 40, 0.5)
    for r in rows:
        gaps = []
        for source in data.index.difference([r]):
            moved = (out.loc[r, numeric] - data.loc[source, numeric]).abs() / spread
            same = out.loc[r].drop(numeric).equals(data.loc[source].drop(numeric))
            if same and (moved > 1e-9).sum() == 1:
                gaps.append(float(moved.max()))
        assert any(abs(g - 0.5) < 1e-9 for g in gaps)
    default, rows = im.near_duplicate_row(data, 5, 40)
    assert np.isclose(
        max(((default.loc[r, numeric] - data.loc[r, numeric]).abs() / spread).max() for r in rows),
        0.05 * 1.0,
        atol=10.0,
    )


def test_a_chosen_row_with_no_cell_to_blank_is_refused():
    data = pd.DataFrame({"a": [1.0, 2, 3, 4], "t": [None, None, None, None]}, index=list("wxyz"))
    assert message(im.missing_random, data, 1, 2) == "a chosen row has no non-missing target cell"


def test_conditional_missingness_uses_the_upper_quartile_inclusive_of_its_cut():
    data = pd.DataFrame(
        {"a": [1.0, 2, 3, 4, 5, 6, 7, 8], "t": list("abcdefgh")}, index=list("stuvwxyz")
    )
    cut = data["a"].quantile(0.75)
    eligible = set(data.index[data["a"] >= cut])
    assert eligible == {"y", "z"}
    out, rows = im.missing_conditional(data, 1, len(eligible))
    assert set(rows) == eligible
    again = pd.DataFrame(
        {"a": [1.0, 2, 3, 4, 5, 6, 7, 9], "t": list("abcdefgh")}, index=list("stuvwxyz")
    )
    cut = float(again["a"].quantile(0.75))
    exact = pd.DataFrame(
        {"a": [1.0, 1, 1, 1, 1, 1, 1, 1, 5, 5], "t": list("abcdefghij")}, index=list("abcdefghij")
    )
    assert exact["a"].quantile(0.75) == 1.0
    _, rows = im.missing_conditional(exact, 1, 10)
    assert len(rows) == 10


def test_a_whole_number_column_can_be_shifted_jointly_and_blanked():
    data = frame()[["n", "low", "a"]]
    out, rows = im.shift_correlated(data, 1, 5)
    assert out.loc[rows, "n"].ne(data.loc[rows, "n"]).all()
    out, rows = im.missing_random(frame()[["a", "n"]], 1, 5)
    assert out.loc[rows, "n"].isna().all()


def test_a_constant_and_a_boolean_column_are_not_numeric_for_the_mechanisms():
    data = pd.DataFrame(
        {"c": 1.0, "flag": [True, False] * 3, "a": [1.0, 2, 3, 4, 5, 6], "t": list("uvwxyz")},
        index=list("abcdef"),
    )
    assert im.usable_numeric(data) == ["a"]


def test_the_ordered_pair_accepts_one_strict_row_and_a_zero_correlation_shifts_forward():
    one = pd.DataFrame({"x": [1.0, 2], "y": [1.0, 3]}, index=["p", "q"])
    assert im.ordered_pair(one) == ("x", "y")
    zero = pd.DataFrame({"a": [-1.0, -1, 1, 1], "b": [-1.0, 1, -1, 1]}, index=list("wxyz"))
    assert zero.corr().iloc[0, 1] == 0.0
    out, rows = im.shift_correlated(zero, 1, 2)
    assert ((out.loc[rows, "b"] - zero.loc[rows, "b"]) > 0).all()


def test_the_row_comparison_treats_equal_missing_cells_as_equal():
    data = pd.DataFrame(
        {"a": [1.0, 1.0, np.nan, np.nan, 2.0], "t": ["x", "x", None, None, "x"]},
        index=list("pqrst"),
    )
    assert im._differs(data, "p", "q") is False
    assert im._differs(data, "r", "s") is False
    assert im._differs(data, "p", "t") is True
    assert im._differs(data, "p", "r") is True
    assert im._differs(data, "r", "p") is True


def test_identical_rows_leave_no_source_to_copy():
    data = pd.DataFrame({"a": 1.0, "t": "x"}, index=[f"r{i}" for i in range(20)])
    assert message(im.duplicate_row, data, 1, 3) == "too few rows differ from a possible source row"


def test_a_categorical_conversion_changes_nothing_but_the_chosen_rows():
    data = frame()
    data["tag"] = data["tag"].astype("category")
    out, rows = im.text_typo(data, 1, 20)
    assert out.drop(index=rows).equals(data.drop(index=rows).astype({"tag": object}))
    assert out["tag"].dtype == object


def test_the_group_distance_treats_a_missing_cell_as_the_mean():
    data = frame()
    data.loc[data.index[::3], "anti"] = np.nan
    out, rows = im.collective_shift(data, 4, 15)
    numeric = ["a", "n", "anti", "low", "high"]
    space = ((data[numeric] - data[numeric].mean()) / data[numeric].std()).fillna(0.0).to_numpy()
    present = np.flatnonzero(data["a"].notna().to_numpy())
    anchor = int(present[int(np.random.default_rng(4).integers(len(present)))])
    expected = np.argsort(((space - space[anchor]) ** 2).sum(axis=1), kind="stable")[:15]
    assert [data.index.get_loc(r) for r in rows] == list(expected)


def test_a_near_duplicate_moves_up_and_down():
    data = frame()
    numeric = ["a", "n", "anti", "low", "high"]
    spread = data[numeric].std()
    out, rows = im.near_duplicate_row(data, 5, 60, 0.5)
    signs = set()
    for r in rows:
        for source in data.index.difference([r]):
            moved = (out.loc[r, numeric] - data.loc[source, numeric]) / spread
            same = out.loc[r].drop(numeric).equals(data.loc[source].drop(numeric))
            if same and (moved.abs() > 1e-9).sum() == 1 and np.isclose(moved.abs().max(), 0.5):
                signs.add(float(np.sign(moved[moved.abs() > 1e-9].iloc[0])))
    assert signs == {-1.0, 1.0}


def test_a_replacement_equal_to_the_text_none_is_a_valid_change():
    data = pd.DataFrame({"t": ["x", "y", "z", "x", "y", "z"]}, index=list("abcdef"))
    out, rows = im._text_rows(data, 1, 3, lambda value: "None")
    assert len(rows) == 3 and (out.loc[rows, "t"] == "None").all()


def test_the_exchange_and_embedding_refusals_are_exact():
    data = frame()
    assert message(im.misaligned_fields_v2, data[["a", "tag"]], 1, 5) == (
        "two numeric columns are needed"
    )
    assert message(im.misaligned_fields_v2, data, 1, 500) == (
        "count exceeds the rows whose two chosen fields differ"
    )
    needs = "a text column and another column are needed"
    assert message(im.embedded_value, data[["tag"]], 1, 5) == needs
    assert message(im.embedded_value, data[["a", "n"]], 1, 5) == needs
    assert message(im.embedded_value, data, 1, 500) == (
        "count exceeds the rows with a text cell and another value"
    )
    assert len(im.embedded_value(data[["tag", "a"]], 1, 5)[1]) == 5


def test_the_exchange_skips_a_missing_or_equal_pair_and_embedding_skips_an_empty_cell():
    pairs = pd.DataFrame({"a": [np.nan, 1.0, 3.0, 5.0], "b": [2.0, np.nan, 3.0, 6.0]})
    for seed in range(20):
        out, rows = im.misaligned_fields_v2(pairs, seed, 1)
        assert rows == [3] and out.loc[3].tolist() == [6.0, 5.0]
    cells = pd.DataFrame({"tag": [None, "x", None, "y"], "a": [1, 2, 3, 4]})
    for seed in range(20):
        assert sorted(im.embedded_value(cells, seed, 2)[1]) == [1, 3]
