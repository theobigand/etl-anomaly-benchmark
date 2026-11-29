"""Tests for 5-configuration multimodal fusion (#180) and cross-modality isolation."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import leakage  # noqa: E402
import multimodal_fusion as mf  # noqa: E402
import operational_corpus as oc  # noqa: E402
import operational_features as of  # noqa: E402


def test_multimodal_features_and_all_eight_leakage_audits(tmp_path):
    corp = tmp_path / "corp"
    oc.generate(seed=101, out=corp, scale=1)
    rows = of.extract_multimodal_features(corp)
    labels = oc.evaluation_labels(corp)
    assert len(rows) == labels["episode_count"]
    assert all(r["available_at_ns"] <= r["decision_ns"] for r in rows)

    # Clean corpus passes all 8 leakage checks
    findings = leakage.audit_corpus_and_features(corp, rows)
    assert findings == []

    # Deliberately leaky fixtures for each of the 8 named leakage classes (#177)
    # 1. ground_truth column
    bad_gt = [dict(r, fault_kind="timeout") for r in rows]
    assert any("ground_truth" in f for f in leakage.audit_corpus_and_features(corp, bad_gt))

    # 2. run_name leaking fault label
    bad_rn = [dict(rows[0], run_ids=["run_schema_mismatch_01"])] + list(rows[1:])
    assert any("run_name" in f for f in leakage.audit_corpus_and_features(corp, bad_rn))

    # 3. path leaking class/split
    bad_path = [dict(rows[0], source_path="/data/test/timeout/ep.json")] + list(rows[1:])
    assert any("path" in f for f in leakage.audit_corpus_and_features(corp, bad_path))

    # 4. duplicate payload across splits
    train_r = next(r for r in rows if r["split"] == "train")
    test_r = next(r for r in rows if r["split"] == "test")
    dup_rows = [
        dict(test_r, payload_digest=train_r["payload_digest"])
        if r["episode_id"] == test_r["episode_id"]
        else r
        for r in rows
    ]
    assert any("duplicate" in f for f in leakage.audit_corpus_and_features(corp, dup_rows))

    # 5. window (post-cutoff event)
    bad_win = [dict(rows[0], available_at_ns=rows[0]["decision_ns"] + 1)] + list(rows[1:])
    assert any("window" in f for f in leakage.audit_corpus_and_features(corp, bad_win))

    # 6. related_source (shared incident_group across splits)
    bad_rel = [
        dict(test_r, incident_group=train_r["incident_group"])
        if r["episode_id"] == test_r["episode_id"]
        else r
        for r in rows
    ]
    assert any("related_source" in f for f in leakage.audit_corpus_and_features(corp, bad_rel))

    # 7. repeated_realization (unseen template leaked into train)
    unseen_r = next(r for r in rows if r["split"] == "test" and r["unseen_template"])
    bad_rep = [
        dict(train_r, template_group=unseen_r["template_group"])
        if r["episode_id"] == train_r["episode_id"]
        else r
        for r in rows
    ]
    assert any(
        "repeated_realization" in f for f in leakage.audit_corpus_and_features(corp, bad_rep)
    )

    # 8. preprocessing fitted on test
    assert any(
        "preprocessing" in f
        for f in leakage.audit_corpus_and_features(
            corp, rows, preprocessing_fit_splits={"train", "test"}
        )
    )


def test_five_configurations_enforce_strict_cross_modality_isolation(tmp_path):
    corp = tmp_path / "corp"
    oc.generate(seed=2026, out=corp, scale=1)
    base_rows = of.extract_multimodal_features(corp)
    labels = {ep["episode_id"]: ep for ep in oc.evaluation_labels(corp)["episodes"]}

    # Mutate data_quality on every row: logs_only, metrics_traces, all_telemetry must stay identical
    mut_dq = copy.deepcopy(base_rows)
    for r in mut_dq:
        r["data_quality"]["null_fraction"] = 0.99
        r["data_quality"]["schema_drift_columns"] = 7

    for cfg in ("logs_only", "metrics_traces", "all_telemetry"):
        s_base = mf.score_configuration(base_rows, labels, cfg, strategy="calibrated_score_mean")
        s_mut = mf.score_configuration(mut_dq, labels, cfg, strategy="calibrated_score_mean")
        assert s_base["test_scores"] == s_mut["test_scores"], f"{cfg} leaked data_quality!"

    # Mutate logs on every row: data_only and metrics_traces must stay identical
    mut_logs = copy.deepcopy(base_rows)
    for r in mut_logs:
        r["logs_text"] = "CRITICAL OOM FATAL CRASH STACK TRACE"
        r["logs_structured"]["error_events"] = 99

    for cfg in ("data_only", "metrics_traces"):
        s_base = mf.score_configuration(base_rows, labels, cfg, strategy="calibrated_score_mean")
        s_mut = mf.score_configuration(mut_logs, labels, cfg, strategy="calibrated_score_mean")
        assert s_base["test_scores"] == s_mut["test_scores"], f"{cfg} leaked logs!"


def test_evaluate_multimodal_fusion_reports_all_five_configs_ablations_and_metrics(
    tmp_path, monkeypatch
):
    import json

    corp = tmp_path / "corp"
    oc.generate(seed=2026, out=corp, scale=1)
    ticks = iter(50.0 + 0.002345 * i for i in range(1, 500))
    monkeypatch.setattr(mf.time, "perf_counter", lambda: next(ticks))
    report = mf.evaluate_corpus(corp)

    assert report["status"] == "exploratory_synthetic"
    assert report["corpus_version"] == "2.0.0"
    assert report["alert_budget_val_fpr"] == 0.05
    assert report["leakage_findings"] == []
    assert set(report["configurations"]) == set(mf.CONFIGURATIONS)

    expected_cal = {
        "data_only": {
            "recall": 0.4545,
            "precision": 1.0,
            "f1": 0.625,
            "auprc": 0.8892,
            "fpr": 0.0,
            "false_alert_burden_per_100": 0.0,
            "coverage": 1.0,
            "detection_latency_s": 9.88,
        },
        "logs_only": {
            "recall": 0.8409,
            "precision": 0.8043,
            "f1": 0.8222,
            "auprc": 0.9435,
            "fpr": 0.5625,
            "false_alert_burden_per_100": 56.25,
            "coverage": 0.9167,
            "detection_latency_s": 7.14,
        },
        "metrics_traces": {
            "recall": 0.7273,
            "precision": 1.0,
            "f1": 0.8421,
            "auprc": 0.9273,
            "fpr": 0.0,
            "false_alert_burden_per_100": 0.0,
            "coverage": 1.0,
            "detection_latency_s": 6.5,
        },
        "all_telemetry": {
            "recall": 0.8636,
            "precision": 0.8085,
            "f1": 0.8352,
            "auprc": 0.9532,
            "fpr": 0.5625,
            "false_alert_burden_per_100": 56.25,
            "coverage": 1.0,
            "detection_latency_s": 7.04,
        },
        "hybrid": {
            "recall": 1.0,
            "precision": 0.9362,
            "f1": 0.967,
            "auprc": 1.0,
            "fpr": 0.1875,
            "false_alert_burden_per_100": 18.75,
            "coverage": 1.0,
            "detection_latency_s": 8.43,
        },
    }
    for cfg in mf.CONFIGURATIONS:
        entry = report["configurations"][cfg]
        assert entry["allowlist"] == list(leakage.TASK_FEATURE_ALLOWLISTS[cfg])
        assert entry["strategies"]["calibrated_score_mean"]["test"] == expected_cal[cfg], cfg
        for strategy in ("rule_or", "calibrated_score_mean", "logistic_stacking"):
            s_entry = entry["strategies"][strategy]
            assert s_entry["allowlist"] == list(leakage.TASK_FEATURE_ALLOWLISTS[cfg])
            assert "test_scores" not in s_entry
            assert s_entry["cost"] == {"fit_ms": 2.345, "predict_ms": 2.345}

    hyb_val_expected = {
        "auprc": 1.0,
        "coverage": 1.0,
        "detection_latency_s": 8.45,
        "f1": 0.9767,
        "false_alert_burden_per_100": 6.25,
        "fpr": 0.0625,
        "precision": 0.9545,
        "recall": 1.0,
    }
    for strat, exp_thr in (
        ("calibrated_score_mean", 0.8227),
        ("rule_or", 1.8675),
        ("logistic_stacking", 0.0339),
    ):
        st = report["configurations"]["hybrid"]["strategies"][strat]
        assert st["threshold"] == exp_thr
        assert st["val"] == hyb_val_expected
        assert st["domain_recall"] == {
            "complex_multi_stage": 1.0,
            "infra_ops": 1.0,
            "silent_data_quality": 1.0,
            "transform_relational": 1.0,
        }

    # Domain complementarity: data_only catches silent data faults better than logs_only
    dq_silent = report["configurations"]["data_only"]["strategies"]["calibrated_score_mean"][
        "domain_recall"
    ]["silent_data_quality"]
    log_silent = report["configurations"]["logs_only"]["strategies"]["calibrated_score_mean"][
        "domain_recall"
    ]["silent_data_quality"]
    assert dq_silent == 1.0 and log_silent < dq_silent

    assert report["ablations"] == {
        "data_only": {
            "delta_recall_vs_hybrid": -0.5455,
            "delta_f1_vs_hybrid": -0.342,
            "delta_false_alert_burden": -18.75,
        },
        "logs_only": {
            "delta_recall_vs_hybrid": -0.1591,
            "delta_f1_vs_hybrid": -0.1448,
            "delta_false_alert_burden": 37.5,
        },
        "metrics_traces": {
            "delta_recall_vs_hybrid": -0.2727,
            "delta_f1_vs_hybrid": -0.1249,
            "delta_false_alert_burden": -18.75,
        },
        "all_telemetry": {
            "delta_recall_vs_hybrid": -0.1364,
            "delta_f1_vs_hybrid": -0.1318,
            "delta_false_alert_burden": 37.5,
        },
    }
    assert report["missing_modality_sensitivity"] == {
        "complete_modalities_test_count": 51,
        "complete_recall": 1.0,
        "missing_modality_test_count": 9,
        "missing_recall": 1.0,
    }

    assert report["configurations"]["hybrid"]["strategies"]["rule_or"]["test"] == {
        "auprc": 0.999,
        "coverage": 1.0,
        "detection_latency_s": 8.43,
        "f1": 0.9263,
        "false_alert_burden_per_100": 43.75,
        "fpr": 0.4375,
        "precision": 0.8627,
        "recall": 1.0,
    }
    assert report["configurations"]["hybrid"]["strategies"]["logistic_stacking"]["test"] == {
        "auprc": 1.0,
        "coverage": 1.0,
        "detection_latency_s": 8.43,
        "f1": 0.9565,
        "false_alert_burden_per_100": 25.0,
        "fpr": 0.25,
        "precision": 0.9167,
        "recall": 1.0,
    }

    out = tmp_path / "sub" / "fusion.json"
    assert mf.main(["--corpus", str(corp), "--out", str(out)]) == 0
    txt = out.read_text()
    parsed = json.loads(txt)
    assert txt == json.dumps(parsed, indent=2, sort_keys=True) + "\n"
    assert parsed["status"] == "exploratory_synthetic" and parsed["corpus_version"] == "2.0.0"

    with pytest.raises(ValueError):
        mf.score_configuration([], {}, "unknown_cfg", strategy="rule_or")
    with pytest.raises(ValueError):
        mf.score_configuration([], {}, "data_only", strategy="unknown_strategy")


def test_modality_scorers_thresholds_and_binary_metrics_boundaries():
    import numpy as np

    dq_base = {
        "present": 1.0,
        "schema_drift_columns": 0.0,
        "null_fraction": 0.0,
        "duplicate_fraction": 0.0,
        "constraint_fail_rate": 0.0,
        "freshness_lag_s": 600.0,
        "psi_numeric_shift": 0.15,
    }
    assert mf._dq_score({"data_quality": dict(dq_base, present=0.0)}) == (0.0, False)
    assert mf._dq_score({"data_quality": dq_base}) == (0.0, True)
    assert mf._dq_score({"data_quality": dict(dq_base, schema_drift_columns=1.0)}) == (2.5, True)
    assert mf._dq_score({"data_quality": dict(dq_base, null_fraction=0.05)}) == (1.0, True)
    assert mf._dq_score({"data_quality": dict(dq_base, null_fraction=0.5)}) == (3.0, True)
    assert mf._dq_score({"data_quality": dict(dq_base, duplicate_fraction=0.04)}) == (1.0, True)
    assert mf._dq_score({"data_quality": dict(dq_base, duplicate_fraction=0.4)}) == (3.0, True)
    assert mf._dq_score({"data_quality": dict(dq_base, constraint_fail_rate=0.04)}) == (1.0, True)
    assert mf._dq_score({"data_quality": dict(dq_base, constraint_fail_rate=0.4)}) == (3.0, True)
    assert mf._dq_score({"data_quality": dict(dq_base, freshness_lag_s=2400.0)}) == (1.0, True)
    assert mf._dq_score({"data_quality": dict(dq_base, freshness_lag_s=99999.0)}) == (3.0, True)
    assert mf._dq_score({"data_quality": dict(dq_base, psi_numeric_shift=0.30)}) == (
        pytest.approx(1.0),
        True,
    )
    assert mf._dq_score({"data_quality": dict(dq_base, psi_numeric_shift=5.0)}) == (3.0, True)

    m_base = {
        "present": 1.0,
        "duration_s": 18.0,
        "mem_pct": 72.0,
        "retries": 0.0,
        "exporter_drops": 0.0,
    }
    t_base = {"present": 1.0, "span_duration_s": 10.0, "span_error": 0.0}
    assert mf._metrics_traces_score(
        {"metrics": dict(m_base, present=0.0), "traces": dict(t_base, present=0.0)}
    ) == (0.0, False)
    assert mf._metrics_traces_score({"metrics": m_base, "traces": dict(t_base, present=0.0)}) == (
        0.0,
        True,
    )
    assert mf._metrics_traces_score({"metrics": dict(m_base, present=0.0), "traces": t_base}) == (
        0.0,
        True,
    )
    assert mf._metrics_traces_score(
        {"metrics": m_base, "traces": dict(t_base, span_error=1.0)}
    ) == (2.5, True)
    assert mf._metrics_traces_score(
        {"metrics": m_base, "traces": dict(t_base, span_duration_s=33.0)}
    ) == (1.0, True)
    assert mf._metrics_traces_score(
        {"metrics": dict(m_base, duration_s=999.0), "traces": t_base}
    ) == (
        3.0,
        True,
    )
    assert mf._metrics_traces_score({"metrics": dict(m_base, mem_pct=80.0), "traces": t_base}) == (
        1.0,
        True,
    )
    assert mf._metrics_traces_score({"metrics": dict(m_base, mem_pct=200.0), "traces": t_base}) == (
        3.0,
        True,
    )
    assert mf._metrics_traces_score({"metrics": dict(m_base, retries=1.0), "traces": t_base}) == (
        0.8,
        True,
    )
    assert mf._metrics_traces_score({"metrics": dict(m_base, retries=10.0), "traces": t_base}) == (
        3.0,
        True,
    )
    assert mf._metrics_traces_score(
        {"metrics": dict(m_base, exporter_drops=2.0), "traces": t_base}
    ) == (1.0, True)
    assert mf._metrics_traces_score(
        {"metrics": dict(m_base, exporter_drops=20.0), "traces": t_base}
    ) == (3.0, True)

    class _DummyVec:
        def transform(self, xs):
            return xs

    class _DummyClf:
        def predict_proba(self, _xs):
            return np.array([[0.25, 0.75]])

    assert mf._logs_score(
        {
            "logs_structured": {
                "present": 0.0,
                "error_events": 1.0,
                "warning_events": 0.0,
                "retries_logged": 0.0,
            },
            "logs_text": "err",
        },
        _DummyVec(),
        _DummyClf(),
    ) == (0.0, False)
    assert mf._logs_score(
        {
            "logs_structured": {
                "present": 1.0,
                "error_events": 2.0,
                "warning_events": 4.0,
                "retries_logged": 5.0,
            },
            "logs_text": "err",
        },
        _DummyVec(),
        _DummyClf(),
    ) == (pytest.approx(2.0 * 2.0 + 0.35 * 4.0 + 0.6 * 5.0 + 3.0 * 0.75), True)

    assert mf._threshold_for_budget(np.array([1.0, 3.0, 5.0]), np.array([1, 1, 1]), 0.05) == 3.0
    assert mf._threshold_for_budget(
        np.array([0.0, 1.0, 2.0]), np.array([0, 0, 1]), 0.1
    ) == pytest.approx(0.9)

    bm_empty = mf._binary_metrics(
        np.array([0, 0]), np.array([0.1, 0.2]), np.array([0, 0]), [True, False], [5.0, 6.0]
    )
    assert bm_empty == {
        "recall": 0.0,
        "precision": 0.0,
        "f1": 0.0,
        "auprc": 0.0,
        "fpr": 0.0,
        "false_alert_burden_per_100": 0.0,
        "coverage": 0.5,
        "detection_latency_s": None,
    }
    bm_mixed = mf._binary_metrics(
        np.array([1, 1, 0, 0]),
        np.array([0.9, 0.2, 0.8, 0.1]),
        np.array([1, 0, 1, 0]),
        [True, True, True, False],
        [4.0, 9.0, 2.0, 1.0],
    )
    assert bm_mixed == {
        "recall": 0.5,
        "precision": 0.5,
        "f1": 0.5,
        "auprc": 0.8333,
        "fpr": 0.5,
        "false_alert_burden_per_100": 50.0,
        "coverage": 0.75,
        "detection_latency_s": 4.0,
    }

    mat_empty, cov_empty = mf._modality_matrix([{"id": 1}, {"id": 2}], (), None)
    assert mat_empty.shape == (2, 1) and float(mat_empty.sum()) == 0.0
    assert cov_empty == [False, False]
    sample_rows = [
        {
            "data_quality": dict(dq_base, schema_drift_columns=1.0),
            "metrics": dict(m_base, present=0.0),
            "traces": dict(t_base, present=0.0),
            "logs_structured": {
                "present": 0.0,
                "error_events": 0.0,
                "warning_events": 0.0,
                "retries_logged": 0.0,
            },
            "logs_text": "",
        },
        {
            "data_quality": dict(dq_base, present=0.0),
            "metrics": dict(m_base, retries=1.0),
            "traces": t_base,
            "logs_structured": {
                "present": 1.0,
                "error_events": 1.0,
                "warning_events": 0.0,
                "retries_logged": 0.0,
            },
            "logs_text": "err",
        },
    ]
    mat_all, cov_all = mf._modality_matrix(
        sample_rows,
        ("data_quality", "logs_structured", "metrics"),
        (_DummyVec(), _DummyClf()),
    )
    assert mat_all.shape == (2, 3) and cov_all == [True, True]
    assert mat_all[0, 0] == 2.5 and mat_all[1, 2] == pytest.approx(0.8)
