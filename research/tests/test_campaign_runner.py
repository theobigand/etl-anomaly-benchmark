"""Registered campaign: participations x arms x detectors, paired by one seed."""

from __future__ import annotations

import campaign_runner as cr
import pilot_runner as pr
import pytest

SPEC = {
    "study": "s1",
    "purpose": "sensitivity",
    "owner_seed": 7,
    "participations": [
        {"group": "g1", "category": "C2a", "protocol": "P-TAB"},
        {"group": "g2", "category": "C3", "protocol": "P-TS"},
    ],
    "arms": [
        {"protocol": "P-TAB", "operator": "scale", "severity": 3.0, "preprocessing": "pooled"},
        {"protocol": "P-TAB", "operator": "shift", "severity": 2.0, "preprocessing": "pooled"},
        {
            "protocol": "P-TS",
            "operator": "spike",
            "severity": 4.0,
            "preprocessing": "series_scaled",
        },
    ],
}


def test_expand_pairs_arms_and_detectors_within_a_participation():
    rows = cr.expand(SPEC)
    assert len(rows) == 9 * 2 + 9  # nine detectors per arm; two TAB arms and one TS arm
    tab = [r for r in rows if r["group"] == "g1"]
    assert {r["seed"] for r in tab} == {pr.derive_seed(7, "g1", "P-TAB")}  # one seed, all arms
    assert {r["operator"] for r in tab} == {"scale", "shift"}
    assert {r["detector"] for r in rows if r["protocol"] == "P-TS"} == {
        "zscore", "iqr", "iforest", "hbos", "ecod", "copod", "pca", "knn", "lof",
    }  # fmt: skip


def test_config_carries_arm_and_purpose_and_is_distinct_per_arm():
    rows = cr.expand(SPEC)
    configs = [cr.config_for(r, SPEC) for r in rows]
    assert len({c.digest() for c in configs}) == len(configs)
    assert {c.purpose for c in configs} == {"sensitivity"}
    spike = next(c for c in configs if c.operator == "spike")
    assert (spike.severity, spike.preprocessing, spike.faults) == (4.0, "series_scaled", 0)


def test_expand_refuses_an_arm_or_participation_outside_the_spec():
    bad = {**SPEC, "arms": [{"protocol": "P-REL", "operator": "registered", "severity": 0.0}]}
    with pytest.raises(ValueError, match="no arm"):
        cr.expand(bad)
    dup = {**SPEC, "participations": SPEC["participations"] * 2}
    with pytest.raises(ValueError, match="duplicate"):
        cr.expand(dup)
