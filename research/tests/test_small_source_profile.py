"""Small-source profile of the exploratory extension E4: wider test share, higher alert budget.

The registered profile (70/15/15, 1 percent budget, at least 1,000 test units and 10 alerts) is
unchanged and stays the only profile of any confirmatory run. The small-source profile exists so
that groups below the registered size floor can be evaluated exploratorily, with its own budget;
results of the two profiles are never pooled.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict

import campaign_runner as cr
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


def test_the_small_source_profile_is_declared_with_its_own_floors():
    profile = pe.PROFILES["small_source"]
    assert profile.fractions == (0.5, 0.1, 0.4)
    assert (profile.min_test_units, profile.min_positives, profile.min_alerts) == (100, 10, 10)
    assert profile.budget == 0.10
    registered = pe.PROFILES["registered"]
    assert registered.fractions == pe.SPLIT_FRACTIONS and registered.budget == 0.01
    assert (registered.min_test_units, registered.min_positives, registered.min_alerts) == (
        pe.MIN_TEST_UNITS,
        pe.MIN_POSITIVES,
        pe.MIN_ALERTS,
    )


def test_small_source_positives_follow_max_of_floor_and_alert_count():
    assert pe.registered_positives(100, 0.10, profile="small_source") == 10
    assert pe.registered_positives(400, 0.10, profile="small_source") == 40
    with pytest.raises(of.InapplicableFailure, match="below_floor"):
        pe.registered_positives(99, 0.10, profile="small_source")


def test_the_registered_rule_is_unchanged_by_the_new_profile():
    assert pe.registered_positives(1500, 0.01) == 20
    with pytest.raises(of.InapplicableFailure, match="below_floor"):
        pe.registered_positives(500, 0.01)
    with pytest.raises(of.InapplicableFailure, match="below_floor"):
        pe.registered_positives(500, 0.01, profile="registered")


def test_an_unknown_profile_is_rejected():
    with pytest.raises(ValueError, match="profile"):
        pe.registered_positives(500, 0.10, profile="made_up")


def test_the_partition_plan_follows_the_profile_fractions():
    plan = pe.plan_partitions("P-TAB", 250, profile="small_source")
    assert (plan["train"], plan["validation"], plan["test"]) == (125, 25, 100)
    assert pe.plan_partitions("P-TAB", 250)["test"] == 38


def test_the_floor_check_uses_the_profile():
    assert pe.meets_floor("P-TAB", 250, "small_source")
    assert not pe.meets_floor("P-TAB", 246, "small_source")
    assert not pe.meets_floor("P-TAB", 250, "registered")
    assert pe.meets_floor("P-TAB", 6667, "registered")
    assert not pe.meets_floor("P-TS", 250, "small_source")  # 25 windows, far below 100 test windows


def test_evaluate_data_uses_the_profile_split_budget_and_positive_rule():
    out = pe.evaluate_data(
        "P-TAB", _frame(300), ZScoreDetector, faults=0, budget=0.10, profile="small_source"
    )
    test_units = out["partitions"]["test_units"]
    assert 100 <= test_units <= 140 and out["units_scored"] == test_units
    assert out["k"] == test_units // 10 and out["positives"] == max(10, out["k"])
    assert out["partitions"]["train_units"] > out["partitions"]["test_units"]


def test_evaluate_data_refuses_a_source_below_the_small_source_floor():
    with pytest.raises(of.InapplicableFailure, match="below_floor"):
        pe.evaluate_data(
            "P-TAB", _frame(120), ZScoreDetector, faults=0, budget=0.10, profile="small_source"
        )


def test_real_small_source_config_requires_its_own_budget():
    real = {"mode": "real", "groups": ("g",), "study": "s", "purpose": "exploratory"}
    ex.validate_config(
        ex.ExecutionConfig("P-TAB", "zscore", faults=0, budget=0.10, profile="small_source", **real)
    )
    for kwargs in (
        {"faults": 0, "budget": 0.01, "profile": "small_source"},
        {"faults": 0, "budget": 0.10, "profile": "registered"},
        {"faults": 3, "budget": 0.10, "profile": "small_source"},
    ):
        with pytest.raises(ValueError, match="registered|profile"):
            ex.validate_config(ex.ExecutionConfig("P-TAB", "zscore", **kwargs, **real))
    with pytest.raises(ValueError, match="profile"):
        ex.validate_config(ex.ExecutionConfig("P-TAB", "zscore", profile="nope", **real))


def test_the_profile_changes_the_digest_but_the_default_keeps_old_digests():
    base = ex.ExecutionConfig("P-TAB", "zscore")
    record = asdict(base)
    for key in (
        "operator",
        "severity",
        "preprocessing",
        "profile",
        "fit_cap",
        "representation",
        "rule_set",
        "prevalence",
        "contamination",
        "label_definition",
    ):
        record.pop(key)
    assert base.digest() == hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()
    small = ex.ExecutionConfig("P-TAB", "zscore", profile="small_source")
    assert small.digest() != base.digest()


def test_a_study_spec_selects_the_profile():
    spec = {"purpose": "exploratory", "study": "s", "owner_seed": 1, "profile": "small_source"}
    row = {
        "protocol": "P-TAB",
        "detector": "zscore",
        "seed": 5,
        "group": "g",
        "category": "C1",
        "operator": "scale",
        "severity": 3.0,
        "preprocessing": "pooled",
    }
    config = cr.config_for(row, spec)
    assert (config.profile, config.budget, config.faults) == ("small_source", 0.10, 0)
    default = cr.config_for(row, {k: v for k, v in spec.items() if k != "profile"})
    assert (default.profile, default.budget) == ("registered", ex.REAL_BUDGET)


def test_the_cli_and_the_subprocess_runner_carry_the_profile(tmp_path, monkeypatch):
    import pilot_runner as pr

    from contracts.resources import ResourceBudget

    args = ex.build_parser().parse_args(["--protocol", "P-TAB", "--profile", "small_source"])
    assert args.profile == "small_source"
    seen = {}

    def fake_run(cmd, area, budget_bytes, keep_ok, keep_failed, **kwargs):
        seen["cmd"] = cmd
        return pr.scratch.Outcome(0, area, 0, False, False)

    monkeypatch.setattr(pr.scratch, "run_bounded", fake_run)
    limits = pr.Limits(ResourceBudget(min_free_disk_gb=0.001, min_available_ram_gb=0.001))
    config = ex.ExecutionConfig(
        "P-TAB", "zscore", mode="real", purpose="exploratory", study="s", budget=0.10,
        groups=("g",), category="C1", profile="small_source",
    )  # fmt: skip
    pr.run_one(config, tmp_path, tmp_path, tmp_path, tmp_path / "log.jsonl", limits=limits)
    cmd = seen["cmd"]
    assert cmd[cmd.index("--profile") + 1] == "small_source"
    default = ex.ExecutionConfig(
        "P-TAB", "zscore", mode="real", purpose="exploratory", study="s", budget=0.01,
        groups=("g",), category="C1",
    )  # fmt: skip
    pr.run_one(default, tmp_path, tmp_path, tmp_path, tmp_path / "log.jsonl", limits=limits)
    assert "--profile" not in seen["cmd"]


def test_either_floor_alone_refuses_a_run_for_every_profile():
    """Enough units but too few alerts, or enough alerts but too few units, both refuse."""
    for profile, units, wide, narrow in (
        ("registered", 1000, 0.05, 0.005),
        ("small_source", 100, 0.5, 0.05),
    ):
        assert pe.registered_positives(units, wide, profile=profile) >= 10
        with pytest.raises(of.InapplicableFailure, match="below_floor"):  # alerts floor fails
            pe.registered_positives(units, narrow, profile=profile)
        with pytest.raises(of.InapplicableFailure, match="below_floor"):  # units floor fails
            pe.registered_positives(units - 1, wide, profile=profile)
