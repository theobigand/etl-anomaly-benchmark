"""The sensitivity sweep reports the original rule and every grid rule on shared sketches."""

import numpy as np
import pandas as pd

from tools import duplication_sensitivity as ds


def frame(seed, extra=0):
    rng = np.random.default_rng(seed)
    d = {f"c{i}": rng.normal(size=300) for i in range(4)}
    d["idx"] = np.arange(300)
    return pd.DataFrame(d)


def test_copy_flagged_under_every_rule_and_dense_index_only_under_original():
    a = frame(1)
    copy = a.copy()
    other = frame(2)
    other["idx"] = np.arange(300)  # shares only the dense index with the others
    tables = {n: ds.column_sketches(f) for n, f in {"x/a": a, "x/copy": copy, "x/o": other}.items()}
    role = {"x/a": "candidate", "x/copy": "reference", "x/o": "candidate"}
    out = ds.build(tables, role)
    assert len(out["runs"]) == 2 * 2 * 3 * 3
    assert "x/a" in out["flagged_under_every_rule"]
    assert "x/o" not in out["flagged_under_every_rule"]
    assert out["original_rule"]["rule"] == ds.ORIGINAL


def test_cluster_impact_drops_copies_of_exposed_tables_and_merges_linked_candidates():
    role = {
        "flat/a.csv": "candidate",
        "flat/b.csv": "candidate",
        "flat/c.csv": "candidate",
        "pool/1.csv": "reference",
    }
    records = [{"group": g, "cluster_best": g, "cluster_cautious": g} for g in ("a", "b", "c", "d")]
    related = [["flat/a.csv", "flat/b.csv", 5], ["flat/c.csv", "pool/1.csv", 5]]
    out = ds.cluster_impact(related, role, records)
    assert out["records_left_as_copies_of_exposed_tables"] == 1
    assert out["clusters_cautious"] == 2  # a+b merged, d alone; c removed
