"""The estimation step of the batch pilot on synthetic result files (no real data)."""

from __future__ import annotations

import json

import numpy as np
import pytest

from tools import batch_pilot_analysis as bpa

MECHANISMS = ("m1", "m2")
LEVELS = ("0", "1")


def _arm(rule: float, others: float, noise: np.ndarray) -> dict:
    results = {}
    for i, detector in enumerate(bpa.DETECTORS):
        base = rule if i == 0 else others
        results[detector] = {
            m: {
                lv: {
                    "recall": float(base + noise[i]),
                    "false_alert_rate": 0.1 * (i + 1),
                    "roc_auc": float(0.5 + base / 2),
                    "ap": float(base),
                }
                for lv in LEVELS
            }
            for m in MECHANISMS
        }
    return {"results": results}


def test_the_pilot_is_estimated_per_source_and_decided_by_the_registered_rule(tmp_path):
    rng = np.random.default_rng(0)
    groups = [f"g{i}" for i in range(8)]
    for i, g in enumerate(groups):
        arm = _arm(0.6 + 0.02 * i, 0.4, rng.normal(0, 0.01, 4))
        (tmp_path / f"{g}.json").write_text(json.dumps({"arms": {"clean_reference": arm}}))
    plan = {"pilot": groups, "exposed": groups[:2]}
    category_of = {g: ("A" if i < 4 else "B") for i, g in enumerate(groups)}
    out = bpa.analyse(tmp_path, plan, category_of, 34, 1)
    assert out["sources"] == groups
    assert out["primary"]["sources"] == 8
    assert out["primary"]["bootstrap"]["mean"] == pytest.approx(0.2 + 0.02 * 3.5, abs=0.01)
    assert out["primary_without_exposed_groups"]["sources"] == 6
    low, high = out["primary"]["sigma_interval"]
    assert low < out["primary"]["sigma_hat"] < high
    rule = out["primary"]["required_sources_at_sigma_upper"]
    assert out["decision"]["confirmatory_supported"] == (rule <= 34)
    assert out["achieved_false_alert_rate"]["constraint_rules"] == pytest.approx(0.1)
    assert set(out["secondary"]) == {
        "constraint_rules|volume_freshness",
        "constraint_rules|distribution_distance",
    }
    assert all(0 <= v["p_holm"] <= 1 for v in out["secondary"].values())
    assert set(out["threshold_free_post_hoc"]) == {"roc_auc", "ap"}
    assert out["threshold_free_post_hoc"]["ap"]["bootstrap"]["mean"] == pytest.approx(
        out["primary"]["bootstrap"]["mean"], abs=0.02
    )
    assert out["threshold_free_post_hoc"]["roc_auc"]["bootstrap"]["mean"] == pytest.approx(
        out["primary"]["bootstrap"]["mean"] / 2, abs=0.02
    )
    assert set(out["sensitivity"]["leave_one_category_out"]) == {"A", "B"}
