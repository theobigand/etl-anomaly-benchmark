import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "research")]

from tools import dataset_descriptors as dd  # noqa: E402
from tools import performance_map as pm  # noqa: E402


def run(cluster, method, auroc, operator="scale", **extra):
    row = {
        "cluster": cluster,
        "group": f"g{cluster}",
        "curator": "x" if cluster < "c3" else "y",
        "operator": operator,
        "method": method,
        "auroc": auroc,
        "protocol": "P-TAB",
        "superseded": False,
        "prevalence": 0.0,
        "contamination": 0.0,
        "label_definition": "intended",
        "profile": "registered",
    }
    return row | extra


def test_runs_are_averaged_per_cluster_and_comparisons_use_complete_clusters_only():
    rows = [run("c1", "knn", 0.6), run("c1", "knn", 0.8), run("c1", "lof", 0.5)]
    rows += [run("c2", "knn", 0.9), run("c3", "knn", 0.7), run("c3", "lof", 0.9)]
    rows += [run("c4", "knn", 0.1, contamination=0.05), run("c5", "knn", 0.1, superseded=True)]
    values = pm.per_cluster(pm.base_runs(pd.DataFrame(rows)))
    wide = pm.complete(values, "scale", ("knn", "lof"))
    assert list(wide.index) == ["c1", "c3"] and wide.loc["c1", "knn"] == 0.7
    assert pm.complete(values, "scale", ("knn", "vae")).empty
    found = pm.cells(wide, 3, 2)
    knn = next(c for c in found if c["method"] == "knn")
    assert knn["clusters_dropped"] == 1 and knn["auroc"]["mean"] == 0.7
    assert np.isclose(knn["standing"]["mean"], 0.0)
    assert pm.cells(wide, 3, 3) == []


def test_intervals_need_three_clusters_and_thirds_split_by_rank():
    assert pm.interval(np.array([0.5, 0.7]))["lo90"] is None
    three = pm.interval(np.array([0.5, 0.7, 0.9]))
    assert three["lo90"] < three["mean"] < three["hi90"]
    assert pm.thirds(pd.Series([5, 1, 3, 2, 6, 4])).tolist() == [2, 0, 1, 0, 2, 1]


def test_variants_are_paired_with_their_default_and_curators_are_counted():
    rows = [run("c1", "knn", 0.6), run("c1", "knn_tuned", 0.7), run("c4", "knn", 0.5)]
    rows += [run("c4", "knn_tuned", 0.8), run("c4", "vae_lean", 0.8)]
    values = pm.per_cluster(pm.base_runs(pd.DataFrame(rows)))
    (pair,) = pm.variant_pairs(values)
    assert (pair["method"], pair["variant"], pair["clusters"]) == ("knn", "tuned", 2)
    assert np.isclose(pair["mean"], 0.2)
    note = pm.origin_note(pd.DataFrame(rows), ["c1", "c4"])
    assert note == {"clusters": 2, "curators": 2, "largest_curator_share": 0.5}


def test_descriptors_read_no_label_and_handle_text_columns():
    table = pd.DataFrame({"a": [0.0, 1.0, 2.0, 3.0], "b": [0.0, 2.0, 4.0, 6.0], "t": list("xxyy")})
    table.loc[0, "t"] = None
    out = dd.describe(table)
    assert out["rows"] == 4 and out["columns"] == 3 and out["numeric_share"] == 2 / 3
    assert out["missing_share"] == 1 / 12 and out["zero_share"] == 2 / 8
    assert np.isclose(out["dependence"], 1.0) and out["cardinality"] == 1.0
    assert set(out) == set(dd.NAMES)
