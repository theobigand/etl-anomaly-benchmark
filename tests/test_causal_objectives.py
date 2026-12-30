import numpy as np

from tools import causal_objectives as study


def test_thresholds_come_from_past_scores_only():
    stored = {"cal_a": np.arange(100.0), "eval_a": np.array([0.0, 98.5, 500.0])}
    label = np.r_[np.zeros(100), [0, 0, 1]]
    alert, labels = study.past_alerts(stored, [("a", 0, 100, 103)], label, 0.05)
    assert alert.tolist() == [False, True, True] and labels.tolist() == [False, False, True]


def test_the_rule_needs_two_comparable_datasets():
    one = {"comparable": True, "first_event": "a", "first_state": "b", "tau": 0.0}
    other = one | {"comparable": False}
    found = {n: {"0.01": x, "0.05": x} for n, x in (("m", one), ("i", other), ("p", other))}
    assert study.verdict(found) == "inconclusive"
