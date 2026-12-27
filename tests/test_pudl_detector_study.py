import numpy as np
import pandas as pd

from tools import pudl_detector_study as ds


def test_labels_follow_named_columns_only():
    before = pd.DataFrame({"id": [1, 2, 3], "v": [1.0, 2, 3], "w": [1.0, 1, 1]})
    after = before.assign(v=[1.0, 9, 3], w=[5.0, 1, 1])
    data, faulty = ds.labelled(before, after, ["id"], ("v",))
    assert faulty.tolist() == [False, True, False]
    assert data["v"].tolist() == [1.0, 2.0, 3.0]  # the faulty values, not the fixed ones


def test_arms_rank_an_obvious_fault_first():
    rng = np.random.default_rng(0)
    table = pd.DataFrame({"v": rng.normal(size=300), "k": ["a"] * 300})
    table.loc[7, "v"] = 40.0
    table.loc[7, "k"] = "zzz"
    found = ds.scores(table, 13)
    for arm in ("column_profile", "isolation_forest", "nearest_neighbour"):
        assert found[arm][7] == found[arm].max()
    truth = np.arange(300) == 7
    assert ds.measure(found["isolation_forest"], truth, 13)["auc"] == 1.0
