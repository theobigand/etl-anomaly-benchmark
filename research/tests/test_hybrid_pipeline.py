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


def test_one_stage_gives_the_conformal_p_value_and_ties_count_against_alerting():
    validation = np.array([1.0, 2.0, 2.0, 3.0])
    found = hp.conformal_p([validation], [np.array([0.0, 2.0, 3.0, 4.0])])
    assert found.tolist() == [1.0, 0.8, 0.4, 0.2]
    assert hp.conformal_p([np.zeros(19)], [np.array([0.0, 1.0])]).tolist() == [1.0, 0.05]


def test_the_pooled_rank_ranks_the_load_and_the_validation_loads_the_same_way():
    validation = [np.array([1.0, 2.0, 3.0]), np.array([3.0, 2.0, 1.0])]
    # above the maximum of one stage only: the validation load at the other maximum is as extreme
    assert hp.conformal_p(validation, [np.array([9.0]), np.array([0.0])]).tolist() == [0.5]
    assert hp.conformal_p(validation, [np.array([9.0]), np.array([9.0])]).tolist() == [0.25]
    assert hp.conformal_p(validation, [np.array([0.0]), np.array([0.0])]).tolist() == [1.0]
    for bad in ([np.zeros(2), np.zeros(3)], [np.zeros(0), np.zeros(0)]):
        with pytest.raises(
            ValueError,
            match="^a pooled rank needs the same non-empty validation loads for every stage$",
        ):
            hp.conformal_p(bad, [np.zeros(1), np.zeros(1)])


def test_the_false_alert_probability_of_the_pooled_rank_stays_within_the_budget():
    rng = np.random.default_rng(0)
    hits = []
    for _ in range(400):
        draws = rng.normal(size=(3, 40))
        p = hp.conformal_p(list(draws[:, :39]), list(draws[:, 39:]))
        hits.append(p[0] <= 0.05)
    assert np.mean(hits) <= 0.08


def test_recall_at_a_false_alert_rate_reads_the_roc_curve():
    faulty = np.array([False, False, False, False, True, True])
    scores = np.array([4.0, 2.0, 1.0, 0.0, 5.0, 3.0])
    assert hp.recall_at_false_alert_rate(faulty, scores, 0.0) == 0.5
    assert hp.recall_at_false_alert_rate(faulty, scores, 0.25) == 1.0
    assert hp.recall_at_false_alert_rate(faulty, scores, 0.125) == 0.5
    tied = np.zeros(6)
    assert hp.recall_at_false_alert_rate(faulty, tied, 0.05) == pytest.approx(0.05)
    with pytest.raises(ValueError, match="^a ROC curve needs both classes$"):
        hp.recall_at_false_alert_rate(np.zeros(3), np.zeros(3), 0.1)


def test_the_pooled_rank_needs_one_validation_set_per_stage():
    with pytest.raises(ValueError, match="shorter than argument"):
        hp.conformal_p([np.zeros(2), np.zeros(2)], [np.zeros(1)])


def test_recall_interpolates_inside_a_tie_and_accepts_counts_as_labels():
    faulty = np.array([0, 0, 0, 0, 1, 1])
    scores = np.array([2.0, 1.0, 1.0, 1.0, 2.0, 1.0])
    # points (0.25, 0.5) and (1, 1); a rate of 0.5 is one third of the way
    assert hp.recall_at_false_alert_rate(faulty, scores, 0.5) == pytest.approx(2 / 3)
    assert hp.recall_at_false_alert_rate(faulty, scores, 2.0) == 1.0
