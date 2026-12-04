"""Registered positive-count rule and eligibility floors for real pilot runs (D-12)."""

from __future__ import annotations

import numpy as np
import obs_failures as of
import pandas as pd
import protocol_engine as pe
import pytest
import unit_executor as ex

from etl_benchmark.quality.rules import ZScoreDetector


def _frame(rows: int) -> pd.DataFrame:
    rng = np.random.default_rng(0)
    return pd.DataFrame({"a": rng.normal(size=rows), "b": rng.normal(size=rows)})


def test_registered_rule_sets_positives_to_max_of_floor_and_alert_count():
    out = pe.evaluate_data("P-TAB", _frame(8000), ZScoreDetector, faults=0, budget=0.01)
    assert out["k"] == out["units_scored"] // 100 and 10 <= out["k"] < 20
    assert out["positives"] == 20
    assert out["max_recall"] == pytest.approx(out["k"] / 20)
    big = pe.evaluate_data("P-TAB", _frame(40000), ZScoreDetector, faults=0, budget=0.01)
    assert big["k"] > 20 and big["positives"] == big["k"] and big["max_recall"] == 1.0


def test_registered_rule_refuses_a_group_below_the_test_unit_floor():
    with pytest.raises(of.InapplicableFailure, match="below_floor"):
        pe.evaluate_data("P-TAB", _frame(3000), ZScoreDetector, faults=0, budget=0.01)


def test_fixed_fault_count_path_is_unchanged():
    out = pe.evaluate_data("P-TAB", _frame(400), ZScoreDetector, faults=2, budget=0.15)
    assert out["positives"] == 2


def test_real_config_must_use_registered_rule_and_one_percent_budget():
    real = {"mode": "real", "groups": ("g",), "study": "s", "purpose": "pilot"}
    ex.validate_config(ex.ExecutionConfig("P-TAB", "zscore", faults=0, budget=0.01, **real))
    for kwargs in ({"faults": 2, "budget": 0.01}, {"faults": 0, "budget": 0.15}):
        with pytest.raises(ValueError, match="registered"):
            ex.validate_config(ex.ExecutionConfig("P-TAB", "zscore", **kwargs, **real))
    with pytest.raises(of.DataQualityFailure):
        ex.validate_config(ex.ExecutionConfig("P-TAB", "zscore", faults=0))
