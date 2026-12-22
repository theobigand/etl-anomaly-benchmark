import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "research")]

from tools import selection_poc as sp  # noqa: E402


def test_the_held_out_curator_never_informs_its_own_choice():
    clusters = [f"c{i}" for i in range(12)]
    curator = pd.Series(["a"] * 6 + ["b"] * 6, index=clusters)
    table = pd.DataFrame({"m1": [0.9] * 6 + [0.1] * 6, "m2": [0.5] * 12}, index=clusters)
    described = pd.DataFrame({"rows": [1.0] * 6 + [2.0] * 6}, index=clusters)
    chosen = sp.select(table, described, curator)
    assert set(chosen.loc[clusters[:6], "choice"]) == {"m2"}
    assert set(chosen.loc[clusters[6:], "choice"]) == {"m1"}
    out = sp.evaluate(table, chosen)
    assert np.isclose(out["regret"]["selector"]["mean"], 0.4)
    assert out["selector_minus_single_best"]["mean"] == 0 and out["curators"] == 2


def test_descriptor_ranks_come_from_training_values_and_missing_is_the_middle():
    train = pd.DataFrame({"x": [10.0, 20.0, 30.0, 40.0]})
    rows = pd.DataFrame({"x": [5.0, 25.0, np.nan]})
    assert sp.ranks_against(train, rows)[:, 0].tolist() == [0.0, 0.5, 0.5]
