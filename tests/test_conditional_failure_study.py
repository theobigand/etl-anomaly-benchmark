"""The comparisons on a table where one column determines another."""

from __future__ import annotations

import numpy as np
import pandas as pd

from tools import conditional_failure_study as cf


def test_corrupted_determined_column_is_separated_and_an_unmodelled_one_is_named() -> None:
    rng = np.random.default_rng(0)
    x = rng.integers(0, 4, 600)
    names = np.array([f"n{i}" for i in range(600)])
    good = pd.DataFrame({"x": x, "y": x * 10.0, "name": names})
    bad = good.copy()
    truth = np.zeros(600, dtype=bool)
    truth[:60] = True
    bad.loc[truth, "y"] += 17
    bad.loc[truth, "name"] = "zz"
    got = cf.columns_report(bad, good, good, truth, 13)
    assert got["y"]["separation"] > 0.9 and got["y"]["predictability"] > 0.9
    assert got["name"]["modelled"] is False
    assert cf.crossed_auc(bad, good, truth, 13) > 0.9


def test_a_draw_has_the_asked_share() -> None:
    truth = np.arange(1000) < 100
    at = cf.at_prevalence(truth, 0.5, 1)
    assert len(at) == 200 and truth[at].sum() == 100


def test_given_folds_are_not_truncated_in_table_order(monkeypatch):
    """Sorted fold positions would make the reference cap keep only the start of the table."""
    seen = []
    real = cf.fitted
    monkeypatch.setattr(
        cf, "fitted", lambda x, y, rows, *a: seen.append(rows) or real(x, y, rows, *a)
    )
    table = pd.DataFrame({"u": np.arange(200.0), "v": np.arange(200.0) * 2})
    halves = np.arange(100), np.arange(100, 200)
    cf.crossed_auc(table, table, np.arange(200) % 7 == 0, 1, [halves, halves[::-1]])
    assert seen and all((np.diff(rows) < 0).any() for rows in seen)
