"""The convergence check on the sklearn autoencoder only (fast); the rule is what is tested."""

import numpy as np

from tools import detector_convergence as dc


def test_data_are_seeded_and_the_test_part_carries_five_percent_outliers():
    train, test, labels = dc.data(3, train=200, test=100)
    again = dc.data(3, train=200, test=100)
    assert np.array_equal(train.to_numpy(), again[0].to_numpy()) and labels.sum() == 5
    assert len(train) == 200 and test.shape == (100, 8)


def test_the_check_reports_each_rule_for_one_detector():
    result = dc.check(("autoencoder",), (1, 2), train=300, test=120)
    row = result["autoencoder"]
    assert set(row["per_seed"]) == {"1", "2"}
    assert row["reproducible"] is True
    assert row["converged_at_default"] == (row["max_auc_change_when_budget_x4"] < dc.TOLERANCE)
    assert row["rank_agreement_ok"] == (row["cross_seed_spearman_min"] >= dc.MIN_RANK_AGREEMENT)
