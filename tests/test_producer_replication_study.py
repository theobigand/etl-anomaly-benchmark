"""Operating points, published log and replay on a small invented series."""

from __future__ import annotations

import numpy as np
import pandas as pd

from tools import producer_replication_study as pr


def test_matched_cut_holds_the_budget() -> None:
    clean = np.array([0.0] * 17 + [0.1, 0.2, 0.3])
    assert (clean > pr.matched_cut(clean, 0.05)).mean() <= 0.05
    assert pr.matched_cut(clean, 0.10) == 0.1
    assert pr.matched_cut(np.zeros(10), 0.01) == 0.0


def test_break_even_only_when_there_is_a_trade() -> None:
    # strict finds 0.5 more and raises 0.05 more false alerts, at 10 % faulty loads
    assert np.isclose(pr.break_even(1.0, 0.10, 0.5, 0.05, 0.1), 0.9)
    assert pr.break_even(1.0, 0.05, 0.5, 0.05, 0.1) is None


def test_published_log_keeps_the_window_and_the_us_files() -> None:
    errata = pd.DataFrame(
        {
            "Update Date": ["04/01/2021", "4/1/2021", "04/01/2020"],
            "File": ["a_US.csv", "a_global.csv", "a_US.csv"],
            "Location": ["X, Y, US"] * 3,
            "Field Updated": ["3/1/2021;3/2/2021", "3/3/2021", "3/4/2021"],
        }
    )
    records = pd.DataFrame(
        {
            "report_date": [f"2021-03-0{d}" for d in (1, 2, 3, 4)],
            "Combined_Key": ["X, Y, US"] * 4,
            "__kid": [1.0, 2.0, 3.0, 4.0],
        }
    )
    listed, counts = pr.published_log(errata, records, "2021-01-01T00:00:00Z", "2021-07-01")
    assert sorted(listed) == [1.0, 2.0] and counts == {"entries": 2, "matched": 2}


def version(change: float) -> pd.DataFrame:
    rows = []
    for load in range(4):
        for i in range(60):
            rows.append((f"2020-0{load + 1}-01", str(i), str(i % 3), 100.0 + i))
    out = pd.DataFrame(rows, columns=["report_date", "unit", "energy_source_code", "total"])
    out.loc[[0, 1, 2], "total"] += change
    return out


def test_replay_and_summary_on_an_invented_series(tmp_path) -> None:
    versions = {"a": version(0), "b": version(5), "c": version(9)}
    raw, described = pr.replay(
        "toy",
        "toy",
        ["report_date", "unit", "energy_source_code"],
        "total",
        list(versions),
        lambda v: versions[v],
        tmp_path,
    )
    assert [d["loads_any_material"] for d in described] == [0.25, 0.25]
    assert described[0]["revised_keys_repeating"] == 1.0
    table = pr.summarise(raw)
    mine = table[(table["method"] == "complete") & (table["tau"] == 0.001)]
    assert (mine["far"] == 0).all()
    strict = table[(table["method"] == "record") & (table["point"] == "strict")]
    found = strict[(strict["fault"] == "times_0.0005") & (strict["tau"] == 0.001)]
    assert (found["recall"] == found["far"]).all()
    assert not pr.over_pairs(table.assign(series="toy", producer="toy")).empty
