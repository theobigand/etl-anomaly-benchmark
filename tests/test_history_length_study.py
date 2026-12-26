import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))

from tools import history_length_study as hl


def test_theory_matches_simulation_on_exchangeable_scores():
    rng = np.random.default_rng(0)
    pooled = rng.random(400)
    found = hl.exchangeable(pooled, 40, 200, [np.array([2.0])], rng)
    assert abs(found[0] - (1 - 39 / 41)) < 0.02
    assert abs(found[1] - hl.theory(40, 200)) < 0.08
    assert found[2] == 1.0


def test_a_trend_raises_the_rate_of_a_recent_history_but_not_of_an_exchangeable_one():
    scores = np.arange(300.0)
    rate = hl.measure(hl.rank_cutoff(scores[:100][-40:]), scores[100:], [scores[:1]])[0]
    mixed = hl.exchangeable(scores, 40, 200, [scores[:1]], np.random.default_rng(1))[0]
    assert rate == 1.0 and mixed < 0.1
