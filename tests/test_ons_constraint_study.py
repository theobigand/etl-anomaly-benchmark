"""Relations come from titles, and a broken one marks exactly the cells it holds."""

import numpy as np
import pandas as pd

from tools import ons_constraint_study as con


def test_titles_give_the_documented_relations():
    titles = {
        "A": "01 Food CP SA £m",
        "B": "01.1 Bread CP SA £m",
        "C": "01.2 Drinks CP SA £m",
        "D": "01 Food CVM SA £m",
        "E": "01 Food IDEF SA 2019=100",
        "F": "Deposits level end period CP £m",
    }
    got = con.relations("ct", titles)
    assert sorted(r["series"] for r in got if r["kind"] == "temporal_sum") == list("ABCD")
    assert [r for r in got if r["kind"] == "classification"] == [
        {"kind": "classification", "series": "A", "parts": ["B", "C"]}
    ]
    assert [r["series"] for r in got if r["kind"] == "deflator"] == ["E"]


def test_rounding_is_allowed_and_a_wrong_part_is_not():
    periods = ["2000", "2001"] + [f"{y} Q{q}" for y in (2000, 2001) for q in (1, 2, 3, 4)]
    table = pd.DataFrame({"A": [41.0, 40.0] + [10.0] * 4 + [10.0, 10.0, 10.0, 30.0]}, index=periods)
    got = con.residuals(table, [{"kind": "temporal_sum", "series": "A"}])["temporal_sum"]["A"]
    # one unit of rounding in 2000 is allowed; 2001 is twenty out
    assert got[["2000", "2000 Q1"]].max() <= 1 and got[["2001", "2001 Q4"]].min() > 1
    deflator = pd.DataFrame({"I": [200.0], "P": [500.0], "V": [250.0]}, index=["2000"])
    rel = [{"kind": "deflator", "series": "I", "current": "P", "volume": "V"}]
    assert np.nanmax(con.residuals(deflator, rel)["deflator"].to_numpy()) == 0


def test_a_relation_the_previous_release_already_broke_is_screened_post_hoc():
    periods = ["2000"] + [f"2000 Q{q}" for q in (1, 2, 3, 4)]
    wrong_total = pd.DataFrame({"A": [90.0] + [10.0] * 4}, index=periods)
    right = pd.DataFrame({"A": [40.0] + [10.0] * 4}, index=periods)
    wrong = wrong_total != right
    got = con.diagnose(
        {1: wrong_total, 2: wrong_total, 3: right},
        2,
        [{"kind": "temporal_sum", "series": "A"}],
        wrong,
        wrong,
    )
    assert got["as_registered"]["breaks_only_when_faulty"] == 1
    assert got["post_hoc_screened"]["covered_wrong"] == 0
