"""The budget curve is nested, and its pieces are computed as defined."""

import numpy as np

from tools import tuning_budget_study as tb


def test_budget_picks_the_best_validation_configuration_among_the_first_k():
    c = {"default": 0.5, "validation": [0.6, 0.9, 0.7, 0.95], "test": [0.55, 0.8, 0.9, 0.7]}
    assert tb.at_budget(c, 1) == (0.6, 0.55)
    assert tb.at_budget(c, 3) == (0.9, 0.8)
    assert tb.at_budget(c, 4) == (0.95, 0.7)


def test_failed_configurations_cannot_be_chosen():
    nan = float("nan")
    c = {"default": 0.5, "validation": [nan, 0.7], "test": [nan, 0.6]}
    assert tb.at_budget(c, 1) is None and tb.at_budget(c, 2) == (0.7, 0.6)


def test_summary_reports_optimism_and_share_beating_default():
    c1 = {"default": 0.5, "validation": [0.9] * 32, "test": [0.8] * 32}
    c2 = {"default": 0.9, "validation": [0.8] * 32, "test": [0.7] * 32}
    out = tb.summarise({"x": {"f": [c1, c2]}})["x"]
    assert out["budget_1"]["beats_default_share"] == 0.5
    assert np.isclose(out["budget_32"]["optimism"], 0.1) and out["budget_32"]["cells"] == 2
    assert np.isclose(out["random_configuration"], 0.75) and np.isclose(out["default"], 0.7)
