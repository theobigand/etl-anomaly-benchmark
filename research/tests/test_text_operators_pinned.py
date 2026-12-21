"""Exact behavior of the text fault operators and the shared selection helpers."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import injection_rows as ir  # noqa: E402


def test_text_columns_need_text_or_categories_with_two_distinct_values():
    data = pd.DataFrame(
        {
            "num": [1.0, 2.0, 3.0],
            "flag": [True, False, True],
            "one": ["a", "a", None],
            "two": ["a", "b", None],
            "three": ["a", "b", "c"],
            "cat": pd.Categorical(["x", "y", "x"]),
        }
    )
    assert ir.text_columns(data) == ["two", "three", "cat"]


def test_text_picks_draw_distinct_rows_and_refuse_a_table_without_text():
    data = pd.DataFrame({"t": ["a", "b"] * 5}, index=list("abcdefghij"))
    _, columns, rows = ir._text_picks(data, 3, 10)
    assert columns == ["t"] and sorted(rows) == list("abcdefghij")
    with pytest.raises(
        ValueError, match="^no text or categorical column with two distinct values$"
    ):
        ir._text_picks(pd.DataFrame({"n": range(10)}), 0, 2)


def test_invalid_category_lengthens_a_code_the_column_already_holds():
    values = ["ERR_0", "ERR_0_", "ERR_0__", "x", "y", "z"]
    data = pd.DataFrame({"t": values})
    out, rows = ir.invalid_category(data, 4, 1)
    new = out.loc[rows[0], "t"]
    assert new == "ERR_0___" and new not in values
    assert out.drop(index=rows).equals(data.drop(index=rows))


def test_invalid_category_numbers_its_codes_from_zero():
    data = pd.DataFrame({"t": list("abcdefgh")})
    out, rows = ir.invalid_category(data, 1, 3)
    assert sorted(out.loc[rows, "t"]) == ["ERR_0", "ERR_1", "ERR_2"]


def test_malformed_format_replaces_the_middle_character_by_a_hash():
    data = pd.DataFrame({"t": ["abcd", "abc", "ab", "wxyz"] * 3})
    out, rows = ir.malformed_format(data, 2, 12)
    changed = {data.loc[r, "t"]: out.loc[r, "t"] for r in rows}
    assert changed == {"abcd": "ab#d", "abc": "a#c", "ab": "a#", "wxyz": "wx#z"}
    assert len(rows) == 12


def test_malformed_format_skips_short_missing_and_unchangeable_cells_and_keeps_going():
    cells = [None, "a", "", "##", "abcdef", "uvwxyz", "abcd", "wxyz", "abcde", "mnop"] * 2
    data = pd.DataFrame({"t": cells, "u": cells[::-1]})
    for seed in range(8):
        out, rows = ir.malformed_format(data, seed, 2)
        assert len(rows) == 2
        for row in rows:
            changed = [
                c
                for c in ("t", "u")
                if not pd.isna(data.loc[row, c]) and out.loc[row, c] != data.loc[row, c]
            ]
            assert len(changed) == 1
            assert not pd.isna(data.loc[row, changed[0]]) and "#" in out.loc[row, changed[0]]
    untouched = data.copy()
    out, rows = ir.malformed_format(data, 0, 2)
    assert data.equals(untouched) and data.isna().sum().sum() == out.isna().sum().sum()


def test_malformed_format_tries_four_candidates_per_requested_fault_and_no_more():
    cells = ["a"] * 20
    cells[7] = "abcdef"
    data = pd.DataFrame({"t": cells, "u": cells})
    with pytest.raises(
        ValueError, match="^count exceeds the rows with a text cell of two or more characters$"
    ):
        ir.malformed_format(data, 1, 1)


def test_malformed_format_refuses_a_count_the_table_cannot_carry():
    data = pd.DataFrame({"t": ["a", "b", "c", "d"] * 3, "u": ["x", "y"] * 6})
    with pytest.raises(ValueError, match="^count exceeds the rows with a text cell"):
        ir.malformed_format(data, 0, 3)


def test_misaligned_fields_never_changes_the_table_it_is_given():
    data = pd.DataFrame(np.arange(40, dtype=float).reshape(10, 4), columns=list("abcd"))
    before = data.copy()
    out, rows = ir.misaligned_fields(data, 0, 3)
    assert data.equals(before) and len(rows) == 3 and not out.equals(before)
