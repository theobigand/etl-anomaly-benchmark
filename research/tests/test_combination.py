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
