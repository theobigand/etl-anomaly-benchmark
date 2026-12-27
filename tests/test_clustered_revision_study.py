"""Replay scores on a hand-built month with one revised record."""

from __future__ import annotations

import numpy as np
import pandas as pd

from tools import clustered_revision_study as cr


def month() -> cr.Month:
    keys = list(range(30))
    before = pd.DataFrame(
        {"report_date": "2020-01-01", "plant": keys, "energy_source_code": "NG", "mwh": 10.0}
    )
    after = before.copy()
    after.loc[0, "mwh"] = 12.0
    ((_, m),) = cr.months(before, after, ["report_date", "plant", "energy_source_code"], "mwh")
    return m


def states(m: cr.Month, kind: str | None) -> dict:
    rng = np.random.default_rng(0)
    logs = cr.logs_of(m, rng)
    out = (m.old, m.a, np.zeros(len(m.old), dtype=int))
    if kind:
        out = cr.faulted(m, kind, 0.2, rng)
    return {(tau, name): value for tau, name, value in cr.score(m, *out, logs)}


def test_a_revision_is_disagreement_the_log_calls_cannot_tell() -> None:
    clean = states(month(), None)
    assert clean[0.0, "record"] > 0 and clean[0.0, "key"] == 0
    assert clean[0.0, "log"] == cr.CANNOT_TELL


def test_a_fault_off_the_log_is_reported_and_tolerance_hides_small_differences() -> None:
    assert states(month(), "scaled")[0.0, "log"] == cr.FAULT
    assert states(month(), "missing_tail")[0.0, "key"] > 0
    assert states(month(), "duplicates")[0.0, "log"] == cr.FAULT
    assert cr.disagrees(np.array([[1.0]]), np.array([[1.0005]]), 1e-3).tolist() == [False]
