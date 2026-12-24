import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import hybrid_pipeline as hp  # noqa: E402


def test_the_tail_counts_validation_scores_at_least_as_large():
    validation = np.array([3.0, 1.0, 2.0, 2.0])
    found = hp.tail(validation, np.array([0.0, 2.0, 2.5, 3.0, 4.0]))
    assert found.tolist() == [1.0, 0.8, 0.4, 0.4, 0.2]
    with pytest.raises(ValueError, match="needs validation"):
        hp.tail(np.array([]), np.array([1.0]))


def test_the_pipeline_score_follows_the_most_surprised_stage():
    validation = [np.array([0.0, 0.0, 0.0]), np.array([1.0, 2.0, 3.0])]
    scores = [np.array([0.0, 5.0, 0.0]), np.array([0.0, 0.0, 9.0])]
    assert hp.combine(validation, scores).tolist() == [0.0, 0.75, 0.75]
    with pytest.raises(ValueError):
        hp.combine(validation, scores[:1])


def test_alerts_exceed_the_validation_quantile_of_the_budget():
    validation = np.arange(101.0)
    assert hp.alerts(validation, np.array([95.0, 95.5]), 0.05).tolist() == [False, True]


def test_every_pipeline_starts_with_the_declared_rules_and_has_two_stages_or_more():
    assert set(hp.HYBRIDS) == {"rules+knn", "rules+iforest", "rules+distance+knn"}
    for name, stages in hp.HYBRIDS.items():
        assert stages[0] == "constraint_rules" and len(stages) == name.count("+") + 1
    assert hp.HYBRIDS["rules+iforest"][1] == "isolation_forest"


def test_the_refusal_is_named():
    with pytest.raises(ValueError) as caught:
        hp.tail(np.array([]), np.array([1.0]))
    assert str(caught.value) == "a tail probability needs validation scores"
