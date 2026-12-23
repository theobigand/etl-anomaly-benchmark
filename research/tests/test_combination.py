import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import combination as cb  # noqa: E402

SCORES = pd.DataFrame({"a": [1.0, 2, 3, 4], "b": [10.0, 20, 30, 40], "c": [4.0, 3, 2, 1]})


def test_ranks_ignore_scale_and_put_missing_scores_last():
    assert cb.ranks(SCORES)["a"].tolist() == cb.ranks(SCORES)["b"].tolist()
    assert cb.ranks(pd.DataFrame({"a": [np.nan, 0.0]}))["a"].tolist() == [0.5, 1.0]


def test_every_rule_gives_the_expected_order():
    assert cb.combine(SCORES, "mean_rank").is_monotonic_increasing
    assert cb.combine(SCORES, "median_rank").tolist() == [0.25, 0.5, 0.75, 1.0]
    assert cb.combine(SCORES, "max_rank").tolist() == [1.0, 0.75, 0.75, 1.0]
    assert cb.combine(SCORES, "trimmed_rank").tolist() == [0.25, 0.5, 0.75, 1.0]
    two = SCORES[["a", "c"]]
    assert cb.combine(two, "trimmed_rank").tolist() == cb.combine(two, "mean_rank").tolist()
    with pytest.raises(ValueError):
        cb.combine(SCORES, "other")


def test_redundant_members_are_dropped_and_dissenters_get_no_weight():
    assert cb.decorrelated(cb.ranks(SCORES)) == ["a", "c"]
    weights = cb.agreement_weights(cb.ranks(SCORES.assign(d=SCORES["a"])))
    assert weights["c"] == 0 and weights["a"] == weights["b"] == weights["d"] > 0
    assert cb.agreement_weights(cb.ranks(SCORES)).tolist() == [1, 1, 1]  # nobody agrees
    assert cb.combine(SCORES[["a", "b"]], "agreement").tolist() == [0.25, 0.5, 0.75, 1.0]


def test_screened_rows_come_first_and_keep_the_learned_order():
    out = cb.screened(pd.Series([0, 1, 0, 1]), pd.Series([9.0, 1, 8, 2]))
    assert out.rank(ascending=False).tolist() == [3, 2, 4, 1]


def four():
    rng = np.random.default_rng(3)
    base = rng.normal(size=12)
    return pd.DataFrame(
        {
            "a": base,
            "b": base + rng.normal(size=12) * 0.3,
            "c": rng.normal(size=12),
            "d": -base + rng.normal(size=12),
        }
    )


@pytest.mark.parametrize(
    ("rule", "twelfths"),
    [
        ("mean_rank", [7, 5.25, 8.5, 3.75, 5.25, 8.75, 4, 5.25, 5.75, 8.5, 8.75, 7.25]),
        ("median_rank", [8, 4, 9.5, 4, 5.5, 8, 2, 6, 5, 10, 9.5, 7.5]),
        ("max_rank", [11, 12, 12, 4, 6, 11, 11, 7, 10, 12, 10, 9]),
        ("trimmed_rank", [8, 4, 9.5, 4, 5.5, 8, 2, 6, 5, 10, 9.5, 7.5]),
    ],
)
def test_rank_rules_are_pinned(rule, twelfths):
    assert (cb.combine(four(), rule) * 12).round(4).tolist() == twelfths


def test_weighted_and_decorrelated_rules_are_pinned():
    frame = four()
    assert cb.combine(frame, "agreement").round(6).tolist() == [
        0.771709, 0.228291, 0.853291, 0.309174, 0.420868, 0.739146,
        0.142507, 0.462535, 0.419118, 0.903361, 0.705882, 0.544118,
    ]  # fmt: skip
    assert cb.decorrelated(cb.ranks(frame)) == ["a", "c", "d"]
    assert cb.combine(frame, "decorrelated").round(6).tolist() == [
        0.472222, 0.555556, 0.694444, 0.305556, 0.416667, 0.75,
        0.388889, 0.388889, 0.555556, 0.611111, 0.694444, 0.666667,
    ]  # fmt: skip
    assert cb.agreement_weights(cb.ranks(frame)).round(6).tolist() == [
        0.205128, 0.188811, 0.160839, 0.0,
    ]  # fmt: skip
    with pytest.raises(ValueError) as caught:
        cb.combine(frame, "other")
    assert str(caught.value) == f"rule is one of {cb.RULES}"


def test_members_exactly_at_the_redundancy_limit_are_kept():
    ranked = cb.ranks(four()[["a", "b"]])
    limit = float(ranked.corr().loc["a", "b"])
    assert cb.decorrelated(ranked, limit) == ["a", "b"]


def test_a_missing_rule_score_is_not_a_flag_and_a_missing_learned_score_ranks_last():
    out = cb.screened(pd.Series([np.nan, 0.0, 1.0]), pd.Series([np.nan, 5.0, 1.0]))
    assert out.round(6).tolist() == [round(1 / 3, 6), 1.0, round(1 + 2 / 3, 6)]


def test_a_constant_member_gets_no_weight_and_two_agreeing_members_weigh_one():
    ranked = cb.ranks(pd.DataFrame({"a": [1.0, 2, 3], "b": [1.0, 2, 3], "c": [5.0, 5, 5]}))
    assert cb.agreement_weights(ranked).round(6).tolist() == [0.5, 0.5, 0.0]
    two = cb.ranks(SCORES[["a", "b"]])
    assert cb.agreement_weights(two).round(6).tolist() == [1.0, 1.0]
