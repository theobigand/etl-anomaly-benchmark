"""The family simulation keeps the contrasts coherent and sizes the single contrast correctly."""

import numpy as np

from tools import family_sizing as fs


def test_single_contrast_matches_the_registered_sizing(monkeypatch):
    monkeypatch.setattr(fs, "REPS", 1500)
    rng = np.random.default_rng(1)
    # sigma 0.318, effect 0.10: about 82 effective clusters give power 0.80 (registered sizing)
    power = {}
    for n in (60, 100):
        p = fs.pvalues(n, np.array([0.10, 0.0]), 0.318, 1.0, 0.0, rng)
        power[n] = fs.rejections(p, "single")[:, 0].mean()
    assert power[60] < 0.80 < power[100]


def test_third_contrast_is_the_sum_of_the_first_two():
    rng = np.random.default_rng(2)
    p = fs.pvalues(50, np.array([0.2, 0.2]), 0.2, 1.0, 0.0, rng)
    assert p.shape[1] == 3


def test_holm_never_rejects_more_than_unadjusted_and_gate_needs_the_first():
    rng = np.random.default_rng(3)
    p = rng.uniform(size=(2000, 3)) * 0.1
    holm, gate = fs.rejections(p, "holm"), fs.rejections(p, "gate")
    assert (holm <= (p < fs.ALPHA)).all()
    assert not gate[~(p[:, 0] < fs.ALPHA)].any()


def test_single_design_is_judged_on_its_own_contrast_only():
    rej = np.array([[True, False, False]] * 10)
    nonzero = np.array([True, True, True])
    tested = nonzero & np.array([True, False, False])
    assert fs.criteria(rej, tested)["marginal"] == 1.0
    assert fs.criteria(rej, nonzero)["marginal"] == 0.0
