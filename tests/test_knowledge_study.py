"""The knowledge-source study changes only where the constraints come from (synthetic data)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import protocol_engine as pe  # noqa: E402

from tools import knowledge_study as ks  # noqa: E402

CONFIG = {
    "seed": 3,
    "faults": 0,
    "budget": 0.05,
    "operator": "invalid_category",
    "severity": 0.0,
}


def _table(rows=10000):
    rng = np.random.default_rng(0)
    return pd.DataFrame(
        {"value": rng.normal(size=rows), "code": rng.choice(["AA", "BB", "CC"], size=rows)}
    )


def test_every_arm_is_listed_once():
    arms = ks.variants()
    assert len(arms) == len(set(arms)) == 5 + 2 * 2 * len(ks.dru.CLASSES)


def test_the_full_arm_is_the_engine_oracle_and_the_engine_is_restored():
    table, original = _table(), pe._tabular_rule_scores
    expected = pe.evaluate_data(
        "P-TAB",
        table,
        use_rule_baseline=True,
        rule_set="domain_oracle",
        **CONFIG,
    )["recall_at_k"]
    recall, flagged = ks.evaluate(CONFIG, table, "full", ks.dru.CLASSES)
    assert recall == expected and flagged == 0.0
    assert pe._tabular_rule_scores is original


def test_a_class_left_out_removes_what_only_it_sees():
    recall_all, _ = ks.evaluate(CONFIG, _table(), "train", ks.dru.CLASSES)
    recall_range, _ = ks.evaluate(CONFIG, _table(), "train", ("range",))
    assert recall_all == 1.0 and recall_range < recall_all


def test_interval_of_equal_values_is_that_value():
    assert ks.interval([0.5] * 4) == {"mean": 0.5, "lo90": 0.5, "hi90": 0.5, "n": 4}
