"""The comparison's decision rules and its error control on small simulations."""

import numpy as np
import pytest

from tools import confirmatory_designs as cd


def test_decision_rules_on_a_known_pvalue_vector():
    p = np.array([0.01, 0.02, 0.06])
    assert cd.decide("single", p).tolist() == [True, False, False]
    assert cd.decide("bonferroni", p).tolist() == [True, False, False]  # threshold 0.05 / 3
    assert cd.decide("holm", p).tolist() == [True, True, False]  # adjusted 0.03, 0.04, 0.06
    assert cd.decide("sequence", p).tolist() == [True, True, False]
    assert cd.decide("conjunctive", p).tolist() == [False, False, False]
    assert cd.decide("conjunctive", np.array([0.01, 0.02, 0.04])).tolist() == [True] * 3
    assert cd.decide("sequence", np.array([0.01, 0.2, 0.001])).tolist() == [True, False, False]
    with pytest.raises(ValueError):
        cd.decide("other", p)


@pytest.mark.parametrize("design", ["holm", "bonferroni", "single", "conjunctive"])
def test_familywise_error_is_controlled_under_the_global_null(design):
    out = cd.power(design, 60, 0.1, "null", 0.5, reps=600)
    assert out["familywise_error"] <= 0.05 + 0.03


def test_power_rises_with_clusters_and_conjunctive_is_the_hardest_claim():
    small = cd.power("holm", 30, 0.1, "all", 0.5, reps=400)
    large = cd.power("holm", 142, 0.1, "all", 0.5, reps=400)
    assert large["any"] > small["any"]
    conj = cd.power("conjunctive", 82, 0.1, "all", 0.5, reps=400)
    seq = cd.power("sequence", 82, 0.1, "all", 0.5, reps=400)
    assert conj["all_true_effects"] <= seq["any"] + 1e-9
