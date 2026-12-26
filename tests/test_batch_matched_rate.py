"""Cutoffs of the matched false-alert comparison (issue #522), on hand-made scores."""

import math

import numpy as np

from tools import batch_matched_rate as bm


def test_the_rank_cutoff_needs_nineteen_clean_scores():
    assert bm.rank_cutoff(np.arange(1.0, 21.0)) == 20.0
    assert bm.rank_cutoff(np.arange(1.0, 20.0)) == 19.0
    assert bm.rank_cutoff(np.arange(1.0, 19.0)) == math.inf


def test_the_matched_cutoff_takes_the_largest_attainable_rate_not_above_the_target():
    clean = np.arange(1.0, 29.0)
    cut = bm.matched_cutoff(clean, 0.05)
    assert (clean > cut).mean() == 1 / 28
    tied = np.array([0.0] * 9 + [1.0])
    assert bm.matched_cutoff(tied, 0.05) == 1.0
    assert bm.matched_cutoff(tied, 0.10) == 0.0
    assert bm.matched_cutoff(tied, 1.0) == -math.inf


def test_rates_count_alerts_strictly_above_the_cutoff():
    scores = np.array([0.0, 1.0, 2.0, 3.0])
    faulty = np.array([False, False, True, True])
    assert bm.rates(scores, faulty, 2.0) == (0.5, 0.0)
