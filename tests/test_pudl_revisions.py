"""Per-load change counts between two releases."""

from __future__ import annotations

import pandas as pd

from tools import pudl_revisions as rv


def test_changed_gone_and_added_records_are_counted_by_month() -> None:
    before = pd.DataFrame(
        {"report_date": ["2020-01-01"] * 3, "plant": [1, 2, 3], "mwh": [1.0, 2.0, 3.0]}
    )
    after = pd.DataFrame(
        {"report_date": ["2020-01-01"] * 3, "plant": [1, 2, 4], "mwh": [1.0, 9.0, 4.0]}
    )
    loads = rv.per_load(before, after, ["report_date", "plant"])
    assert loads[["records", "changed", "added"]].to_numpy().tolist() == [[3, 2, 1]]
    out = rv.spread(loads.assign(pair="a"))
    assert out["loads_unchanged"] == 0 and out["pairs_holding_90pct"] == 1
