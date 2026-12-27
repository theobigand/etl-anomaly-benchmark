import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))

from tools import value_swap_study as vs


def _table(n=400):
    rng = np.random.default_rng(0)
    city = rng.choice(["paris", "lyon", "nice"], n)
    zone = pd.Series(city).map({"paris": "a", "lyon": "b", "nice": "c"})
    return pd.DataFrame({"city": city, "zone": zone, "noise": rng.choice(["x", "y"], n)})


def test_a_swap_writes_another_legal_level_and_labels_exactly_the_changed_rows():
    table = _table()
    out, truth = vs.swap(table, table, "zone", seed=1, count=20)
    changed = [str(i) for i in table.index[out["zone"] != table["zone"]]]
    assert changed == truth and len(truth) == 20
    assert set(out["zone"]) <= set(table["zone"])


def test_predictability_separates_a_determined_column_from_noise():
    table = _table()
    x = vs.Encoder(table)(table)
    assert vs.lift(x.drop(columns="zone"), x["zone"].to_numpy(), 0) > 0.95
    assert vs.lift(x.drop(columns="noise"), x["noise"].to_numpy(), 0) < 0.2
    assert [vs.band(v) for v in (0.9, 0.05, 0.3)] == ["predictable", "unpredictable", "partly"]


def test_an_unknown_level_is_maximally_surprising():
    table = _table()
    x = vs.Encoder(table)(table)
    fitted = vs.model(0).fit(x.drop(columns="zone"), x["zone"].to_numpy())
    s = vs.surprise(fitted, x.drop(columns="zone").head(2), np.array([x["zone"].iloc[0], 99]))
    assert s[0] < 0.1 < 20 < s[1]
