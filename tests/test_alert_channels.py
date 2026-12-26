"""Budget split of the alert channels (issue #524), on hand-made scores."""

import numpy as np

from tools import alert_channels as ac


def test_a_cutoff_lets_at_most_k_clean_scores_alert_and_ties_never_alert():
    clean = np.array([0.0, 0.0, 0.0, 1.0, 1.0, 2.0])
    assert [int((clean > ac.cutoff(clean, k)).sum()) for k in range(4)] == [0, 1, 1, 3]


def test_overlapping_alerts_count_once_and_free_budget():
    clean = np.arange(20.0)
    faulty = np.zeros(20, dtype=bool)
    faulty[:2] = True
    rules, model = np.zeros(20), np.zeros(20)
    rules[0] = model[1] = 18.5
    assert ac.split(clean, clean, [(rules, model, faulty)], 1) == (1, 1)


def test_the_channel_that_finds_the_faults_takes_the_budget():
    rules_clean = np.arange(40.0)
    model_clean = rules_clean[::-1].copy()
    faulty = np.zeros(40, dtype=bool)
    faulty[:2] = True
    silent = np.zeros(40)
    model = np.zeros(40)
    model[:2] = 37.5
    assert ac.split(rules_clean, model_clean, [(silent, model, faulty)], 2) == (0, 2)


def test_each_dataset_keeps_its_own_means():
    row = {"budget": 0.05, "policy": "p", "false_alert_rate": 0.0}
    out = ac.by_dataset({"a": [row | {"recall": 0.0}, row | {"recall": 1.0}]})
    assert out == {"a": {"0.05|p": [0.5, 0.0]}}
