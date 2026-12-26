"""Cutoffs of the calibration study (issue #523), on hand-made scores."""

import math

import numpy as np

from tools import calibration_study as cs


def test_rank_cutoffs_exist_from_nineteen_observations():
    assert [cs.rank_index(n) for n in (16, 18, 19, 20, 21)] == [None, None, 19, 20, 21]
    assert cs.rank_index(40) == 39
    assert cs.rank_cutoff(np.arange(18.0)) == math.inf


def test_online_cutoffs_never_read_the_scored_load_or_later():
    history = np.random.default_rng(0).random(80)
    changed = history.copy()
    changed[50:] = 100.0
    for method in (
        lambda h: cs.rolling(h, 40, 20, "rank"),
        lambda h: cs.rolling(h, 40, 20, "linear"),
        lambda h: cs.censored(h, 40, 20),
        lambda h: cs.weighted(h, 40, 20),
        lambda h: cs.adaptive(h[:40], h[40:]),
    ):
        assert np.array_equal(method(history)[:11], method(changed)[:11])


def test_the_rolling_window_is_the_n_scores_before_the_load():
    history = np.arange(30.0)
    assert cs.rolling(history, 25, 20, "rank").tolist() == [24.0, 25.0, 26.0, 27.0, 28.0]


def test_weighted_with_a_very_long_half_life_is_the_rank_cutoff():
    history = np.random.default_rng(1).permutation(60).astype(float)
    got = cs.weighted(history, 40, 10**9)
    assert got[0] == cs.rank_cutoff(history[:40])


def test_adaptive_tightens_after_quiet_loads_and_loosens_after_alerts():
    validation = np.arange(1.0, 101.0)
    quiet = cs.adaptive(validation, np.zeros(200))
    loud = cs.adaptive(validation, np.full(10, 1000.0))
    assert quiet[-1] < quiet[0] and loud[-1] > loud[0]


def test_measure_reports_abstention_as_no_alert():
    cut = np.full(4, math.inf)
    assert cs.measure(cut, np.arange(4.0), np.array([True, False, False, False])) == [0.0, 0.0, 1.0]
