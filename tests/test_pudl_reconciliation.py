import zipfile

import pandas as pd

from tools import pudl_reconciliation as rc


def test_a_lost_line_breaks_the_form_identity_only_where_it_mattered():
    lines = {
        "non_utility_property": 5.0,
        "special_funds": 10.0,
        "total_other_property_and_investments": 15.0,
    }
    rows = [
        {"unit": unit, "line": line, "ending_balance": value}
        for unit in ("whole", "lost")
        for line, value in lines.items()
        if not (unit == "lost" and line == "non_utility_property")
    ]
    assert rc.broken_identities(pd.DataFrame(rows), ["unit"]) == {"lost"}


def test_conservation_flags_lost_and_not_moved_generation():
    def totals(values):
        return pd.Series(
            values, index=pd.MultiIndex.from_tuples([(1, 2020), (2, 2020)]), dtype=float
        )

    assert rc.apart(totals([100, 50]), totals([100, 80])) == {(2, 2020)}
    assert rc.apart(totals([100.5, 80]), totals([100, 80])) == set()


def test_a_flag_on_the_fixed_release_counts_against_the_check():
    found = rc.judge({1, 2}, {1, 2}, {1, 2, 3, 4}, {3}, {1, 2, 3, 4})
    assert (found["recall"], found["precision"], found["finds"]) == (1.0, 1.0, False)


def test_swapped_balances_break_the_roll_forward():
    table = pd.DataFrame(
        {
            "starting_balance": [10.0, 17.0],
            "ending_balance": [17.0, 10.0],
            "increase_in_other_regulatory_liabilities": [7.0, 7.0],
            "decrease_in_other_regulatory_liabilities": [None, None],
        }
    ).astype("float64")
    assert rc.broken_roll_forward(table).tolist() == [False, True]


def test_an_infinite_value_is_treated_as_missing_by_the_conditional_model():
    table = pd.DataFrame(
        {"a": [float(i % 7) for i in range(200)], "b": [float(i % 7) for i in range(200)]}
    )
    table.loc[3, "a"] = float("inf")
    table["empty"] = float("nan")
    table.loc[0:1, "empty"] = [1.0, 2.0]
    assert len(rc.conditional_scores(table, 13)) == 200


def test_a_trailing_delimiter_does_not_shift_the_raw_columns(tmp_path):
    with zipfile.ZipFile(tmp_path / "rus12-2020.zip", "w") as archive:
        archive.writestr("x_BalanceSheet.csv", "RUSBorrowerId,BorrowerName,Year\nAL1,Coop,2020,\n")
    row = rc.raw_balance_sheets(tmp_path, "rus12").iloc[0]
    assert (row["RUSBorrowerId"], row["Year"]) == ("AL1", "2020")
