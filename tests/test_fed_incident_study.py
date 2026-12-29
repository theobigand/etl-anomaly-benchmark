"""The checks answer to different objectives: a stale run is a state, a jump is an event."""

import pandas as pd

from tools import fed_incident_study as fed


def weekly(values):
    return pd.Series(values, index=pd.date_range("2020-01-02", periods=len(values), freq="7D"))


def test_a_stale_value_is_found_by_its_run_and_scored_by_objective():
    truth = [3.0 + 0.01 * i for i in range(60)]
    stale = truth[:50] + [truth[49]] * 6 + truth[56:]
    values = weekly(stale)
    dates = values.index[fed.differs(values, weekly(truth)).to_numpy()]
    got, _, limit = fed.flags(fed.runs(values), dates.min())
    row = fed.score(got, dates, values.index[values.index >= dates.min()])
    assert (
        limit == 1.0
        and len(dates) == 6
        and row["faulty_flagged"] == row["faulty_cells"] == len(dates)
    )
    assert row["flagged"] == len(dates) and not row["recovery_flagged"]


def test_the_cross_series_check_orients_both_quoting_conventions():
    euro, yen = [1.0, 1.1], [100.0, 90.9090909090909]
    columns = {f"DEXUSEU{i}": euro for i in range(5)} | {f"DEXJPUS{i}": yen for i in range(5)}
    usd = {c: c.startswith("DEXUS") for c in columns}
    table = pd.DataFrame(columns | {"INDEX": [120.0, 120.0 / 1.1]})
    assert fed.across(table, usd)["INDEX"].iloc[1] < 1e-9


def test_the_panel_rule_counts_merged_notices_once():
    results = [{"key": k, "merge": "same", "primary_cells": 10} for k in ("a", "b", "c", "d", "e")]
    assert fed.panel(results, False)["passes"] and not fed.panel(results, True)["passes"]
