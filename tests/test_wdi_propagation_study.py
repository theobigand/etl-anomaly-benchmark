"""A uniform unit fault shows at its joint, and not when only affected years are read."""

import io
import zipfile

import pandas as pd

from tools import wdi_propagation_study as wdi


def test_the_step_check_needs_an_unaffected_year():
    index = pd.MultiIndex.from_tuples([("JPN", "NV.IND.TOTL.CN")], names=["country", "indicator"])
    table = pd.DataFrame([[10.0, 11.0, 12000.0, 13000.0]], index=index, columns=range(2008, 2012))
    assert wdi.step(table).loc[("JPN", "NV.IND.TOTL.CN"), 2010]
    assert not wdi.step(table, 2010).to_numpy().any()


def test_the_data_sheet_is_read_without_a_spreadsheet_library():
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'

    def row(number, values):
        cells = "".join(
            f'<c r="{letter}{number}" t="inlineStr"><is><t>{value}</t></is></c>'
            for letter, value in values.items()
        )
        return f'<row r="{number}">{cells}</row>'

    header = {"A": "Country Code", "B": "Indicator Code", "C": "2010", "D": "2011"}
    body = row(1, header) + row(2, {"A": "JPN", "B": "NV.IND.TOTL.CN", "D": "5"})
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as book:
        book.writestr("xl/worksheets/sheet1.xml", f"<worksheet {ns}>{body}</worksheet>")
    with zipfile.ZipFile(data) as book:
        table = wdi.data_of(book)
    assert table.loc[("JPN", "NV.IND.TOTL.CN"), 2011] == 5.0 and pd.isna(table.iloc[0][2010])


def test_scaling_every_amount_in_every_year_leaves_the_internal_checks_unmoved():
    codes = ["NY.GDP.MKTP.CN", *wdi.PARTS["value_added"][0]]
    values = [[100.0] * 16, [20.0] * 16, [30.0] * 16, [40.0] * 16]
    country = pd.DataFrame(values, index=codes, columns=wdi.YEARS)
    whole = wdi.injected(country, "every_amount", wdi.YEARS, 1000.0)
    got = wdi.statistics(whole, country, wdi.YEARS)
    assert got["step"] == 0.0 and got["previous_release"] > 6
    before = wdi.statistics(country, country, wdi.YEARS)
    assert got["parts_and_whole"] == before["parts_and_whole"]


def test_the_peer_comparison_turns_round_once_most_countries_are_affected():
    clean = pd.DataFrame(
        {"change": [0.0, 0.1, 0.0, 0.1, 0.0], "step": [0.1] * 5},
        index=list("abcde"),
    )
    rows = clean.assign(change=clean["change"] + [7.0, 7.0, 7.0, 7.0, 0.0])
    assert wdi.flags(rows, clean)["peer_comparison"].tolist() == [False] * 4 + [True]


def test_a_persistent_fault_in_the_history_moves_the_ratio_check_and_not_the_step():
    codes = ["NY.GDP.MKTP.CN", *wdi.PARTS["value_added"][0], *wdi.PARTS["expenditure"][0]]
    values = [[100.0] * 16] + [[v] * 16 for v in (20, 30, 50, 70, 25, 5)]
    country = pd.DataFrame(values, index=codes, columns=wdi.YEARS)
    tables = {"a": (country, country), "b": (country, country)}
    clean, dirty = wdi.history(tables, set()), wdi.history(tables, {"a"})
    assert dirty["parts_and_whole"].max() > 2 > clean["parts_and_whole"].max()
    assert dirty.loc["a", "step"].iloc[-1] == 0.0
