"""Equivalence comparison: pinned values, symmetry, invariances and input validation."""

from __future__ import annotations

import numpy as np
import pytest
from equivalence_comparison import _decide, compare, hierarchical, rope_mass, tost

D = {"a": 0.04, "b": -0.02, "c": 0.01, "d": 0.07, "e": -0.05, "f": 0.00}
C = {"a": "x", "b": "x", "c": "y", "d": "y", "e": "z", "f": "z"}
SMALL = {"draws": 40, "burn_in": 7}


def test_tost_pinned_values():
    r = tost(list(D.values()), 0.1)
    assert r == pytest.approx(
        {
            "equivalent": True,
            "margin": 0.1,
            "mean": 0.008333333333333333,
            "n": 6,
            "p_lower": 0.000781886111088431,
            "p_tost": 0.0016385280019418616,
            "p_upper": 0.0016385280019418616,
            "se": 0.017400510848184256,
        },
        rel=1e-9,
    )
    assert r["equivalent"] is True


def test_tost_is_symmetric_and_scale_free():
    values = [0.04, -0.02, 0.01, 0.07, -0.05, 0.0]
    a, b = tost(values, 0.1), tost([-v for v in values], 0.1)
    assert a["p_lower"] == pytest.approx(b["p_upper"]) and a["p_upper"] == pytest.approx(
        b["p_lower"]
    )
    scaled = tost([v * 10 for v in values], 1.0)
    assert scaled["p_tost"] == pytest.approx(a["p_tost"])
    assert a["p_tost"] == max(a["p_lower"], a["p_upper"])


def test_tost_rejects_a_shifted_mean_and_a_wide_spread():
    assert tost([0.3, 0.31, 0.29, 0.3], 0.1)["equivalent"] is False
    assert tost([0.5, -0.5, 0.4, -0.4], 0.1)["equivalent"] is False


def test_tost_threshold_is_strictly_below_alpha():
    r = tost(list(D.values()), 0.1)
    assert tost(list(D.values()), 0.1, alpha=r["p_tost"])["equivalent"] is False
    assert tost(list(D.values()), 0.1, alpha=r["p_tost"] * 1.01)["equivalent"] is True


def test_tost_with_no_spread_depends_on_the_margin_only():
    inside = tost([0.25, 0.25, 0.25], 0.5)
    assert inside["se"] == 0.0 and inside["equivalent"] is True
    assert (inside["p_lower"], inside["p_upper"], inside["p_tost"]) == (0.0, 0.0, 0.0)
    above = tost([0.25, 0.25, 0.25], 0.125)
    assert above["equivalent"] is False
    assert (above["p_lower"], above["p_upper"], above["p_tost"]) == (0.0, 1.0, 1.0)
    below = tost([-0.25, -0.25, -0.25], 0.125)
    assert (below["p_lower"], below["p_upper"], below["p_tost"]) == (1.0, 0.0, 1.0)
    edge = tost([0.25, 0.25], 0.25)
    assert (edge["p_lower"], edge["p_upper"]) == (0.0, 1.0)


@pytest.mark.parametrize("margin", [0.0, -0.1])
def test_a_non_positive_margin_is_refused(margin):
    with pytest.raises(ValueError, match="^the equivalence margin must be positive$"):
        tost([0.1, 0.2], margin)
    with pytest.raises(ValueError, match="^the equivalence margin must be positive$"):
        hierarchical(D, C, margin, 1)


def test_fewer_than_two_units_are_refused():
    with pytest.raises(ValueError, match="^at least two units are needed$"):
        tost([0.1], 0.1)
    with pytest.raises(ValueError, match="^at least two units are needed$"):
        hierarchical({"a": 0.1}, {"a": "x"}, 0.1, 1)


def test_hierarchical_pinned_values():
    r = hierarchical(D, C, 0.1, 3, **SMALL)
    assert r["credible_interval95"] == pytest.approx(
        [-0.09042254064873924, 0.08616589090941], rel=1e-9
    )
    assert r["mean"] == pytest.approx(0.010343637529039624, rel=1e-9)
    assert (r["curators"], r["decision"], r["draws"], r["margin"], r["seed"]) == (
        3,
        "equivalent",
        40,
        0.1,
        3,
    )
    assert r["rope_mass"] == pytest.approx(0.975)
    assert hierarchical(D, C, 0.1, 4, **SMALL)["mean"] == pytest.approx(0.015597720653888824)


def test_hierarchical_one_curator_pinned_and_undecided():
    r = hierarchical(D, dict.fromkeys(D, "one"), 0.1, 3, **SMALL)
    assert r["curators"] == 1 and r["decision"] == "undecided"
    assert r["mean"] == pytest.approx(0.04191242581642588)
    assert r["rope_mass"] == pytest.approx(0.55)
    assert r["credible_interval95"] == pytest.approx([-0.20960586625149918, 0.29383105416262617])


def test_hierarchical_shift_moves_the_posterior_and_decides_different():
    shifted = hierarchical({k: v + 1 for k, v in D.items()}, C, 0.1, 3, **SMALL)
    assert shifted["decision"] == "different" and shifted["rope_mass"] == 0.0
    assert shifted["mean"] == pytest.approx(1.0103436375290396)
    below = hierarchical({k: v - 1 for k, v in D.items()}, C, 0.1, 3, **SMALL)
    assert below["decision"] == "different"


def test_hierarchical_is_deterministic_and_seed_dependent():
    assert hierarchical(D, C, 0.1, 3, **SMALL) == hierarchical(D, C, 0.1, 3, **SMALL)
    assert (
        hierarchical(D, C, 0.1, 3, **SMALL)["mean"] != hierarchical(D, C, 0.1, 5, **SMALL)["mean"]
    )


def test_hierarchical_defaults_are_the_registered_sampler_length():
    r = hierarchical(D, C, 0.1, 3)
    assert r["draws"] == 20_000
    assert r["credible_interval95"][0] < r["mean"] < r["credible_interval95"][1]


def test_compare_reports_both_approaches_on_the_same_differences():
    r = compare(D, C, 0.1, 3)
    assert set(r) == {"bayesian", "frequentist_clusters", "frequentist_curator_means"}
    assert r["frequentist_clusters"]["n"] == 6 and r["frequentist_curator_means"]["n"] == 3
    assert r["frequentist_curator_means"]["mean"] == pytest.approx(0.008333333333333333)
    assert r["bayesian"]["curators"] == 3 and r["bayesian"]["seed"] == 3
    assert r["frequentist_clusters"] == tost(list(D.values()), 0.1)


def test_tost_lower_edge_is_not_equivalent_and_integers_are_accepted():
    edge = tost([-0.25, -0.25], 0.25)
    assert (edge["p_lower"], edge["p_upper"]) == (1.0, 0.0)
    assert tost([1, 2, 3], 5)["mean"] == 2.0


def test_hierarchical_works_with_exactly_two_units_and_integer_differences():
    r = hierarchical({"a": 0.0, "b": 0.0}, {"a": "x", "b": "y"}, 0.5, 1, draws=30, burn_in=5)
    assert r["curators"] == 2 and r["draws"] == 30
    assert hierarchical({"a": 1, "b": 2}, {"a": "x", "b": "x"}, 5, 1, **SMALL)["curators"] == 1


def test_decision_boundaries_are_strict():
    assert _decide(-0.1, 0.1, 0.1) == "undecided"
    assert _decide(-0.09, 0.1, 0.1) == "undecided"
    assert _decide(-0.1, 0.09, 0.1) == "undecided"
    assert _decide(-0.09, 0.09, 0.1) == "equivalent"
    assert _decide(-0.5, -0.1, 0.1) == "undecided"
    assert _decide(-0.5, -0.11, 0.1) == "different"
    assert _decide(0.1, 0.5, 0.1) == "undecided"
    assert _decide(0.11, 0.5, 0.1) == "different"
    assert _decide(0.2, 0.5, 0.1) == "different"
    assert _decide(-0.5, 0.5, 0.1) == "undecided"


def test_rope_mass_counts_only_draws_strictly_inside():
    draws = np.array([-0.1, -0.05, 0.0, 0.05, 0.1])
    assert rope_mass(draws, 0.1) == pytest.approx(0.6)
