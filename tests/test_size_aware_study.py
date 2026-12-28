"""The size-aware scores read sizes, not the injected fault."""

import numpy as np

from tools import clustered_revision_study as cr
from tools import size_aware_study as sa


def load(rng, revised: float, n: int = 40):
    b = rng.uniform(100, 200, size=(n, 2))
    a = b.copy()
    at = rng.random(n) < revised
    a[at] *= 1 + rng.uniform(0.001, 0.003, size=(at.sum(), 1))
    both = np.ones(n, dtype=bool)
    return cr.Month(both, both, a, b, np.arange(n) % 4, 0)


def test_cell_size_is_bounded_and_ignores_values_near_zero():
    a = np.array([[0.001], [10.0], [np.nan], [5.0]])
    b = np.array([[0.0], [11.0], [1.0], [5.0]])
    assert np.allclose(sa.cell_size(a, b), [0.001, 1 / 11, 1.0, 0.0])


def test_every_load_revised_the_count_is_blind_and_the_unusual_size_is_not():
    rng = np.random.default_rng(0)
    pairs = [(p, [(i, load(rng, 0.5)) for i in range(100)], np.array([0, 1])) for p in "ab"]
    got = sa.summarise(sa.replay(pairs, seeds=(1,)))
    rows = got[(got["fault"] == "change_0.1") & (got["share"] == 0.05)]
    rows = rows[rows["point"] == "percentile_5"].set_index("score")
    assert rows.loc["unusual", "recall"] > 0.9 and rows.loc["unusual", "far"] < 0.1
    assert rows.loc["count", "recall"] < 0.5
    strict = got[got["score"] == "strict"]
    assert (strict["far"] == 1.0).all()
