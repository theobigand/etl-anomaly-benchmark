"""The real-source calibration study runs per key and keeps natural orphans unlabelled."""

import numpy as np
import pandas as pd

from tools import relational_real_study as rs

rf = rs.rf


def make(rate, rows=6000, parents=200, seed=0):
    rng = np.random.default_rng(seed)
    ids = [f"p{i}" for i in range(parents)]
    child = pd.DataFrame({"pid": rng.choice(ids, rows)})
    child.loc[rng.random(rows) < rate, "pid"] = "gone"
    return {"c": child, "p": pd.DataFrame({"pid": ids})}


FK = rf.ForeignKey(child="c", columns=("pid",), parent="p", parent_columns=("pid",))


def test_study_key_reports_every_procedure_and_loads():
    out = rs.study_key(FK, make(0.03), 40, 5)
    assert out["loads"] == 40 and out["rows_per_load"] == 150
    assert set(out["procedures"]) == set(rs.cal.PROCEDURES)
    p = out["procedures"]["registered"]
    assert 0.0 <= p["far_mean"] <= 1.0 and p["recall_2"] >= p["recall_1"] - 0.2


def test_conformal_alerts_less_than_registered_on_clean_loads():
    out = rs.study_key(FK, make(0.03), 100, 10)["procedures"]
    assert out["conformal"]["far_mean"] <= out["registered"]["far_mean"] + 0.02


def test_group_id_names_view_and_key():
    entry = {"view": "v", "child": "a.x", "parent": "b.x"}
    assert rs.group_id(entry) == "v:a.x->b.x"


def test_summarize_counts_keys_and_failures():
    one = rs.study_key(FK, make(0.03), 40, 3)
    two = rs.study_key(FK, make(0.05, seed=1), 40, 3)
    key = lambda by: {"group": "g", "natural_share": 0.03, "by_loads": {"40": by, "100": by}}  # noqa: E731
    results = {"keys": [key(one), key(two), {"group": "x", "failed": "boom"}]}
    out = rs.summarize(results)
    assert out["40"]["keys"] == 2 and out["40"]["failed_keys"] == 1
    assert set(out["100"]["registered"]) >= {"far_median", "recall_level1_median"}
