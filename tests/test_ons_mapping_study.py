import numpy as np
import pandas as pd

from tools import ons_mapping_study as study
from tools.ons_table_mapping import coicop_relations, esa_relations


def test_accounts_codes_give_sums_one_level_down_on_the_same_side():
    codes = ["D.2", "D.21", "D.211", "D.214", "D.29", "D.2", "D.21"]
    sides = ["Resources"] * 5 + ["Uses"] * 2
    ids = ["AAAA", "BBBB", "CCCC", "DDDD", "EEEE", "FFFF", "GGGG"]
    found = {r["series"]: r["parts"] for r in esa_relations("1", codes, sides, ids)}
    assert found == {"AAAA": ["BBBB", "EEEE"], "BBBB": ["CCCC", "DDDD"]}


def test_classification_codes_and_turnover_labels():
    rows = [["", "01", "01.1", "01.2"], ["", "AAAA", "BBBB", "CCCC"]]
    assert coicop_relations("s", rows, 1)[0]["parts"] == ["BBBB", "CCCC"]
    titles = {
        "T": "UKProdTO: 10.4 - Oils TOTAL (£m)",
        "H": "UKProdTO: 10.4 - Oils HOME (£m)",
        "E": "UKProdTO: 10.4 - Oils EXPORT (£m)",
    }
    assert study.turnover_relations(titles)[0]["parts"] == ["H", "E"]


def test_a_relation_broken_in_the_preceding_release_is_screened_out():
    table = pd.DataFrame({"A": [9.0], "B": [1.0], "C": [1.0]}, index=["2000"])
    relation = {"kind": "classification", "series": "A", "parts": ["B", "C"]}
    assert not study.holds(table, relation)
    assert study.holds(table.assign(A=2.0), relation)


def test_localisation_shares_ties_and_weights_unchanged_values():
    assert study.localisation(np.array([1.0, 1.0]), np.array([0.0, 0.0]), 10) == 1.0
    # one wrong value tied with one unchanged value that stands for three
    assert study.localisation(np.array([1.0]), np.array([1.0]), 3) == 0.25
