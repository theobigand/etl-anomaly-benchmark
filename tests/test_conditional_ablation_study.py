"""Entity splits, fixed-size arms and the single-column lookup."""

from __future__ import annotations

import numpy as np
import pandas as pd

from tools import conditional_ablation_study as ab


def test_no_entity_is_in_both_halves() -> None:
    table = pd.DataFrame({"plant": [1, 1, 2, 2, 3, 3], "report_year": [1, 2, 1, 2, 1, 2]})
    groups = ab.entities(table, ["plant", "report_year"])
    a, b = ab.split(groups, 0)
    assert len(a) + len(b) == 6 and not set(groups[a]) & set(groups[b])


def test_arms_have_the_asked_size_and_share() -> None:
    faulty = np.arange(1000) % 10 == 0
    pool = np.arange(1000)
    size = ab.common_size(pool, faulty)
    assert size == 200
    for share in ab.SHARES.values():
        rows = ab.arm(pool, faulty, share, size, np.random.default_rng(0))
        assert len(rows) == size and faulty[rows].mean() == share


def test_lookup_separates_a_wrong_name_determined_by_an_identifier() -> None:
    ids = np.repeat(np.arange(60), 10)
    fit = pd.DataFrame({"id": ids.astype(str), "name": [f"n{i}" for i in ids]})
    observed = fit.copy()
    observed.loc[:39, "name"] = "n59"
    truth = np.arange(len(fit)) < 40
    got = ab.representation(fit, observed, fit, truth)["name"]
    assert got["determinant"] == "id" and got["separation"] == 1.0
