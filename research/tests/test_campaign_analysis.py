"""Campaign analysis: arm-wise cluster contrasts, severity curves and rule/ML complementarity."""

from __future__ import annotations

import campaign_analysis as ca
import pilot_analysis as pa
import pytest


def _run(group, detector, recall, *, operator="scale", severity=3.0, alerts=(), truth=("a", "b")):
    return {
        "protocol": "P-TAB",
        "k": 2,
        "positives": 2,
        "units_scored": 100,
        "recall_at_k": recall,
        "config": {
            "groups": [group],
            "category": "C2a",
            "protocol": "P-TAB",
            "detector": detector,
            "seed": 1,
            "operator": operator,
            "severity": severity,
            "preprocessing": "pooled",
        },
        "alerts": list(alerts),
        "truth": list(truth),
    }


def _cell(group, rule, ml, **kw):
    runs = [_run(group, d, rule, **kw) for d in pa.RULE_FAMILY["P-TAB"]]
    return runs + [_run(group, d, ml, **kw) for d in pa.ML_FAMILY]


def test_arms_are_separated_and_each_gets_a_cluster_level_contrast():
    runs = []
    for group, (r1, m1, r2, m2) in {
        "g1": (0.5, 0.2, 0.9, 0.9),
        "g2": (0.4, 0.1, 1.0, 0.8),
        "g3": (0.6, 0.3, 0.7, 0.7),
    }.items():
        runs += _cell(group, r1, m1, severity=3.0)
        runs += _cell(group, r2, m2, severity=30.0)
    clusters = {g: g for g in ("g1", "g2", "g3")}
    curators = {g: "u" + g for g in clusters}
    report = ca.arm_reports(runs, clusters, curators, seed=0)
    low = report[("P-TAB", "scale", 3.0, "pooled")]
    high = report[("P-TAB", "scale", 30.0, "pooled")]
    assert low["differences"] == pytest.approx({"g1": 0.3, "g2": 0.3, "g3": 0.3})
    assert low["analysis"]["mean"] == pytest.approx(0.3)
    assert high["differences"] == pytest.approx({"g1": 0.0, "g2": 0.2, "g3": 0.0})


def test_severity_curve_reports_mean_recall_per_detector_and_severity():
    runs = _cell("g1", 0.5, 0.2, severity=3.0) + _cell("g1", 0.9, 0.6, severity=30.0)
    curve = ca.severity_curve(runs)
    assert curve[("P-TAB", "scale", "pooled")]["zscore"] == {3.0: 0.5, 30.0: 0.9}
    assert curve[("P-TAB", "scale", "pooled")]["lof"] == {3.0: 0.2, 30.0: 0.6}


def test_complementarity_counts_positives_found_by_rules_only_ml_only_both_or_neither():
    runs = [
        _run("g1", "zscore", 0.5, alerts=["a", "x"]),
        _run("g1", "iqr", 0.5, alerts=["a", "x"]),
        *[_run("g1", d, 0.5, alerts=["b", "y"]) for d in pa.ML_FAMILY],
    ]
    shares = ca.complementarity(runs)[("g1", "P-TAB", "scale", 3.0, "pooled")]
    assert shares == {"rule_only": 0.5, "ml_only": 0.5, "both": 0.0, "neither": 0.0}


def test_complementarity_with_overlap_and_misses():
    runs = [
        _run("g1", "zscore", 0.5, alerts=["a"]),
        _run("g1", "iqr", 0.5, alerts=["a"]),
        *[_run("g1", d, 0.0, alerts=["a"]) for d in pa.ML_FAMILY],
    ]
    shares = ca.complementarity(runs)[("g1", "P-TAB", "scale", 3.0, "pooled")]
    assert shares == {"rule_only": 0.0, "ml_only": 0.0, "both": 0.5, "neither": 0.5}
