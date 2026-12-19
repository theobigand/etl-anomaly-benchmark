"""The calibration procedures on hand-made share vectors and one small cell."""

import math

import numpy as np
import pytest

from tools import relational_calibration_study as rc


def test_registered_and_pooled_quantiles_use_their_own_loads():
    ref, val = np.array([0.0, 0.0, 0.1]), np.array([0.0, 0.02, 0.04, 0.06])
    assert rc.threshold("registered", ref, val) == pytest.approx(np.quantile(val, 0.95))
    assert rc.threshold("pooled_quantile", ref, val) == pytest.approx(
        np.quantile(np.concatenate([ref, val]), 0.95)
    )


def test_conformal_is_infinite_below_nineteen_loads_and_an_order_statistic_above():
    small = np.arange(18) / 100
    assert rc.threshold("conformal", small[:9], small[9:]) == math.inf
    pooled = np.arange(19) / 100  # ceil(20 * 0.95) = 19: the largest of 19
    assert rc.threshold("conformal", pooled[:8], pooled[8:]) == pytest.approx(0.18)


def test_binomial_bound_grows_with_the_observed_natural_rate_and_rejects_unknown_names():
    low = rc.threshold("binomial_bound", np.zeros(8), np.zeros(8))
    high = rc.threshold("binomial_bound", np.full(8, 0.05), np.full(8, 0.05))
    assert 0 <= low < high <= 1
    with pytest.raises(ValueError):
        rc.threshold("other", np.zeros(2), np.zeros(2))


def test_a_cell_reports_every_procedure_and_is_seeded():
    a, b = rc.cell(40, "constant", 1, 3), rc.cell(40, "constant", 1, 3)
    assert a == b and set(a) == set(rc.PROCEDURES)
    assert all(0 <= v["far"] <= 1 and 0 <= v["recall"] <= 1 for v in a.values())
