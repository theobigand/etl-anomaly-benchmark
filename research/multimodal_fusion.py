"""Multimodal fusion and fair comparison of data-only, telemetry, and hybrid (#180).

Evaluates five strictly isolated modality configurations on identical Corpus v2 episodes, splits,
and alert-budget horizons:
  1. ``data_only`` (data-quality observations only)
  2. ``logs_only`` (structured logs + train-fitted TF-IDF log text probability only)
  3. ``metrics_traces`` (metrics + trace spans only)
  4. ``all_telemetry`` (logs + metrics + traces; zero data-quality access)
  5. ``hybrid`` (data_quality + logs + metrics + traces)

Compares three transparent fusion strategies (``rule_or``, ``calibrated_score_mean``,
``logistic_stacking``), all fitted on training episodes and thresholded on validation non-incident
episodes at a fixed alert budget before single evaluation on held-out test episodes.

Exploratory synthetic engineering evaluation only; outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

import argparse
import json
import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import leakage
import numpy as np
import operational_corpus as oc
import operational_features as of
import operational_nlp as nlp
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score

CONFIGURATIONS = ("data_only", "logs_only", "metrics_traces", "all_telemetry", "hybrid")
STRATEGIES = ("rule_or", "calibrated_score_mean", "logistic_stacking")
ALERT_BUDGET_FPR = 0.05


def _dq_score(row: Mapping[str, Any]) -> tuple[float, bool]:
    dq = row["data_quality"]
    if dq["present"] <= 0.0:
        return 0.0, False
    val = (
        (2.5 if dq["schema_drift_columns"] > 0 else 0.0)
        + min(3.0, dq["null_fraction"] / 0.05)
        + min(3.0, dq["duplicate_fraction"] / 0.04)
        + min(3.0, dq["constraint_fail_rate"] / 0.04)
        + min(3.0, max(0.0, dq["freshness_lag_s"] - 600.0) / 1800.0)
        + min(3.0, max(0.0, dq["psi_numeric_shift"] - 0.15) / 0.15)
    )
    return float(val), True


def _metrics_traces_score(row: Mapping[str, Any]) -> tuple[float, bool]:
    m = row["metrics"]
    t = row["traces"]
    present = (m["present"] > 0.0) or (t["present"] > 0.0)
    if not present:
        return 0.0, False
    dur = max(m["duration_s"], t["span_duration_s"])
    val = (
        (2.5 if t["span_error"] > 0 else 0.0)
        + min(3.0, max(0.0, dur - 18.0) / 15.0)
        + min(3.0, max(0.0, m["mem_pct"] - 72.0) / 8.0)
        + min(3.0, m["retries"] * 0.8)
        + min(3.0, m["exporter_drops"] * 0.5)
    )
    return float(val), True


def _fit_log_scorer(
    train_rows: Sequence[Mapping[str, Any]], labels: Mapping[str, Mapping[str, Any]]
) -> tuple[Any, Any]:
    texts = [nlp.preprocess_log_text(r["logs_text"]) for r in train_rows]
    y = [int(labels[r["episode_id"]]["is_incident"]) for r in train_rows]
    vec = nlp.fit_vectorizer(texts, analyzer="word", ngram_range=(1, 2))
    clf = LogisticRegression(max_iter=400, C=1.5)
    clf.fit(vec.transform(texts), y)
    return vec, clf


def _logs_score(row: Mapping[str, Any], vec: Any, clf: Any) -> tuple[float, bool]:
    ls = row["logs_structured"]
    if ls["present"] <= 0.0:
        return 0.0, False
    prob = float(
        clf.predict_proba(vec.transform([nlp.preprocess_log_text(row["logs_text"])]))[0, 1]
    )
    val = (
        2.0 * ls["error_events"]
        + 0.35 * ls["warning_events"]
        + 0.6 * ls["retries_logged"]
        + 3.0 * prob
    )
    return float(val), True


def _modality_matrix(
    rows: Sequence[Mapping[str, Any]],
    allowlist: tuple[str, ...],
    log_model: tuple[Any, Any] | None,
) -> tuple[np.ndarray, list[bool]]:
    cols: list[list[float]] = []
    covered = [False] * len(rows)
    if "data_quality" in allowlist:
        pairs = [_dq_score(r) for r in rows]
        cols.append([v for v, _ in pairs])
        covered = [covered[i] or pairs[i][1] for i in range(len(rows))]
    if "logs_structured" in allowlist:
        assert log_model is not None
        vec, clf = log_model
        pairs = [_logs_score(r, vec, clf) for r in rows]
        cols.append([v for v, _ in pairs])
        covered = [covered[i] or pairs[i][1] for i in range(len(rows))]
    if "metrics" in allowlist:
        pairs = [_metrics_traces_score(r) for r in rows]
        cols.append([v for v, _ in pairs])
        covered = [covered[i] or pairs[i][1] for i in range(len(rows))]
    mat = np.column_stack(cols) if cols else np.zeros((len(rows), 1), dtype=float)
    return mat, covered


def _threshold_for_budget(scores: np.ndarray, y_val: np.ndarray, fpr_budget: float) -> float:
    neg = scores[y_val == 0]
    if len(neg) == 0:
        return float(np.median(scores))
    return float(np.quantile(neg, 1.0 - fpr_budget))


def _binary_metrics(
    y_true: np.ndarray,
    scores: np.ndarray,
    preds: np.ndarray,
    covered: Sequence[bool],
    delays_s: Sequence[float],
) -> dict[str, float]:
    tp = int(np.sum((y_true == 1) & (preds == 1)))
    fp = int(np.sum((y_true == 0) & (preds == 1)))
    fn = int(np.sum((y_true == 1) & (preds == 0)))
    tn = int(np.sum((y_true == 0) & (preds == 0)))
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    auprc = float(average_precision_score(y_true, scores)) if len(set(y_true)) > 1 else 0.0
    det_delays = [
        d for d, yt, yp in zip(delays_s, y_true, preds, strict=True) if yt == 1 and yp == 1
    ]
    lat = float(np.median(det_delays)) if det_delays else float("nan")
    return {
        "recall": round(rec, 4),
        "precision": round(prec, 4),
        "f1": round(f1, 4),
        "auprc": round(auprc, 4),
        "fpr": round(fpr, 4),
        "false_alert_burden_per_100": round(fpr * 100.0, 2),
        "coverage": round(sum(covered) / max(1, len(covered)), 4),
        "detection_latency_s": round(lat, 2) if not np.isnan(lat) else None,
    }


def score_configuration(
    rows: Sequence[Mapping[str, Any]],
    labels: Mapping[str, Mapping[str, Any]],
    config: str,
    *,
    strategy: str = "calibrated_score_mean",
) -> dict[str, Any]:
    """Fit on train, set alert-budget threshold on val, score held-out test for one config."""
    if config not in CONFIGURATIONS:
        raise ValueError(f"unknown configuration: {config}")
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown strategy: {strategy}")
    allowlist = leakage.TASK_FEATURE_ALLOWLISTS[config]
    train_r = [r for r in rows if r["split"] == "train"]
    val_r = [r for r in rows if r["split"] == "val"]
    test_r = [r for r in rows if r["split"] == "test"]

    y_tr = np.array([int(labels[r["episode_id"]]["is_incident"]) for r in train_r])
    y_va = np.array([int(labels[r["episode_id"]]["is_incident"]) for r in val_r])
    y_te = np.array([int(labels[r["episode_id"]]["is_incident"]) for r in test_r])

    t0 = time.perf_counter()
    log_model = _fit_log_scorer(train_r, labels) if "logs_structured" in allowlist else None
    X_tr, _ = _modality_matrix(train_r, allowlist, log_model)
    means = X_tr[y_tr == 0].mean(axis=0)
    stds = np.where(X_tr[y_tr == 0].std(axis=0) > 1e-6, X_tr[y_tr == 0].std(axis=0), 1.0)
    Z_tr = (X_tr - means) / stds

    stacker: LogisticRegression | None = None
    if strategy == "logistic_stacking":
        stacker = LogisticRegression(max_iter=400, C=1.0)
        stacker.fit(Z_tr, y_tr)
    fit_ms = round((time.perf_counter() - t0) * 1000, 3)

    t1 = time.perf_counter()
    X_va, cov_va = _modality_matrix(val_r, allowlist, log_model)
    X_te, cov_te = _modality_matrix(test_r, allowlist, log_model)
    Z_va = (X_va - means) / stds
    Z_te = (X_te - means) / stds

    if strategy == "rule_or":
        s_va = np.max(Z_va, axis=1)
        s_te = np.max(Z_te, axis=1)
        thr = _threshold_for_budget(s_va, y_va, ALERT_BUDGET_FPR)
    elif strategy == "calibrated_score_mean":
        s_va = np.mean(np.maximum(0.0, Z_va), axis=1)
        s_te = np.mean(np.maximum(0.0, Z_te), axis=1)
        thr = _threshold_for_budget(s_va, y_va, ALERT_BUDGET_FPR)
    else:
        assert stacker is not None
        s_va = stacker.predict_proba(Z_va)[:, 1]
        s_te = stacker.predict_proba(Z_te)[:, 1]
        thr = _threshold_for_budget(s_va, y_va, ALERT_BUDGET_FPR)

    pred_va = (s_va > thr).astype(int)
    pred_te = (s_te > thr).astype(int)
    pred_ms = round((time.perf_counter() - t1) * 1000, 3)

    va_delays = [float(labels[r["episode_id"]]["detection_delay_s"]) for r in val_r]
    te_delays = [float(labels[r["episode_id"]]["detection_delay_s"]) for r in test_r]
    domain_rec: dict[str, float] = {}
    for dom in ("infra_ops", "silent_data_quality", "transform_relational", "complex_multi_stage"):
        idx = [i for i, r in enumerate(test_r) if labels[r["episode_id"]]["fault_domain"] == dom]
        domain_rec[dom] = round(float(np.mean(pred_te[idx])) if idx else 0.0, 4)

    return {
        "allowlist": list(allowlist),
        "threshold": round(thr, 4),
        "val": _binary_metrics(y_va, s_va, pred_va, cov_va, va_delays),
        "test": _binary_metrics(y_te, s_te, pred_te, cov_te, te_delays),
        "domain_recall": domain_rec,
        "cost": {"fit_ms": fit_ms, "predict_ms": pred_ms},
        "test_scores": [round(float(v), 6) for v in s_te],
    }


def evaluate_corpus(corpus_dir: Path) -> dict[str, Any]:
    """Run fair 5-configuration multimodal comparison, ablations, and missing-modality checks."""
    rows = of.extract_multimodal_features(corpus_dir)
    manifest = oc.evaluation_labels(corpus_dir)
    labels = {ep["episode_id"]: ep for ep in manifest["episodes"]}
    audit = leakage.audit_corpus_and_features(corpus_dir, rows, preprocessing_fit_splits={"train"})

    configs: dict[str, Any] = {}
    for cfg in CONFIGURATIONS:
        strats = {}
        for strat in STRATEGIES:
            res = score_configuration(rows, labels, cfg, strategy=strat)
            # Omit raw per-episode score array from persisted JSON summary
            strats[strat] = {k: v for k, v in res.items() if k != "test_scores"}
        configs[cfg] = {
            "allowlist": list(leakage.TASK_FEATURE_ALLOWLISTS[cfg]),
            "strategies": strats,
        }

    # Ablation deltas relative to hybrid (calibrated_score_mean)
    hyb_m = configs["hybrid"]["strategies"]["calibrated_score_mean"]["test"]
    ablations = {}
    for cfg in ("data_only", "logs_only", "metrics_traces", "all_telemetry"):
        cm = configs[cfg]["strategies"]["calibrated_score_mean"]["test"]
        ablations[cfg] = {
            "delta_recall_vs_hybrid": round(cm["recall"] - hyb_m["recall"], 4),
            "delta_f1_vs_hybrid": round(cm["f1"] - hyb_m["f1"], 4),
            "delta_false_alert_burden": round(
                cm["false_alert_burden_per_100"] - hyb_m["false_alert_burden_per_100"], 2
            ),
        }

    # Missing-modality sensitivity on hybrid (calibrated_score_mean)
    hyb_full = score_configuration(rows, labels, "hybrid", strategy="calibrated_score_mean")
    test_r = [r for r in rows if r["split"] == "test"]
    y_te = np.array([int(labels[r["episode_id"]]["is_incident"]) for r in test_r])
    preds_te = np.array([1 if s > hyb_full["threshold"] else 0 for s in hyb_full["test_scores"]])
    complete_idx = [
        i
        for i, r in enumerate(test_r)
        if r["logs_structured"]["present"] and r["traces"]["present"]
    ]
    missing_idx = [i for i in range(len(test_r)) if i not in set(complete_idx)]
    missing_sens = {
        "complete_modalities_test_count": len(complete_idx),
        "complete_recall": round(
            float(np.mean(preds_te[complete_idx][y_te[complete_idx] == 1]))
            if any(y_te[complete_idx] == 1)
            else 0.0,
            4,
        ),
        "missing_modality_test_count": len(missing_idx),
        "missing_recall": round(
            float(np.mean(preds_te[missing_idx][y_te[missing_idx] == 1]))
            if any(y_te[missing_idx] == 1)
            else 0.0,
            4,
        ),
    }

    return {
        "status": "exploratory_synthetic",
        "corpus_version": manifest["generator_version"],
        "alert_budget_val_fpr": ALERT_BUDGET_FPR,
        "leakage_findings": audit,
        "configurations": configs,
        "ablations": ablations,
        "missing_modality_sensitivity": missing_sens,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    report = evaluate_corpus(args.corpus)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
