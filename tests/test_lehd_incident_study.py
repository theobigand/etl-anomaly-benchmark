"""A planted quarter-level fault is visible after correction and in the previous release."""

from __future__ import annotations

import pandas as pd

from tools import lehd_incident_study as li


def release(fault: float) -> pd.DataFrame:
    index = pd.MultiIndex.from_product(
        [["1", "2"], ["0"], [f"A{i:02d}" for i in range(20)], range(2015, 2022), [1, 2, 3, 4]],
        names=li.KEY,
    )
    table = pd.DataFrame({"Sep": 100.0, "Emp": 1000.0}, index=index)
    year, quarter = index.get_level_values("year"), index.get_level_values("quarter")
    table.loc[(year == 2020) & (quarter == 1), "Sep"] *= 1 - fault
    table.loc[(year == 2020) & (quarter == 2), "Emp"] *= 1 + fault
    return table


def test_planted_fault() -> None:
    got = li.study({"previous": release(0), "faulty": release(0.2), "corrected": release(0)})
    for measure in li.TARGETS:
        entry = got[measure]
        assert entry["visible"] and entry["against_previous_release"]["found"]
        assert entry["previous_to_corrected_share"] == 0
