"""Operational scores never read the corrected release, and a gross wrong cell is ranked first."""

import numpy as np
import pandas as pd

from tools import ons_detector_study as study
from tools import ons_incident_study as ons


def release(seed: int, wrong: float | None = None) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    periods = [f"{y} Q{q}" for y in range(1960, 2020) for q in range(1, 5)]
    table = pd.DataFrame(
        100 + rng.normal(0, 1, (len(periods), 30)).round(1),
        index=periods,
        columns=[f"S{i:03d}" for i in range(30)],
    )
    table.iloc[:, :] = 100 + np.random.default_rng(0).normal(0, 1, table.shape).round(1)
    if wrong is not None:
        table.loc["1990 Q2", "S003"] = wrong
    return table


def test_a_gross_cell_is_found_and_the_correction_does_not_enter_the_scores():
    tables = {v: release(v) for v in range(1, 5)} | {5: release(5, 900.0), 6: release(6)}
    case = ons.case("ct", 5, 1990, 1990)
    got = study.score_incident(case, "S003", tables)
    row = got["results"]["alone/zscore"]
    assert got["evaluable_cells"] == 1 and row["auc"] > 0.999 and row["paired"] == 1.0
    changed = release(6)
    changed["S007"] *= 1.5
    other = study.score_incident(case, "S003", tables | {6: changed})
    for name, values in got["results"].items():
        # thresholds and recall come from the publication and the release before it only
        assert other["results"][name]["recall_1pct"] == values["recall_1pct"], name


def test_auc_counts_ties_as_half():
    assert study.auc(np.array([1.0]), np.array([1.0, 0.0])) == 0.75
