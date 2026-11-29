"""Feasibility of the conditional AIOps work on the synthetic collection (#179, #180, #183).

Three questions are answered from the data rather than assumed, and each answer states the
numbers behind it:

* **Failure prediction (#183)**: does any incident have a precursor, an earlier failed or slow
  event of the same component before its first failed event? If none do, there is nothing to learn
  a prediction from, and the assessment is *unsupported*; adding a precursor to the scenarios would
  be an artificially obvious scenario.
* **Sequence and deep models (#179)**: are there enough incidents per fault kind to fit and
  validate a high-capacity model against its baselines? Fewer than ``MIN_PER_KIND`` incidents of a
  kind is *not justified*; the baselines stay.
* **Data-only against telemetry against hybrid (#180)**: does the collection carry a data modality
  (data-quality events) at all? Without it the three configurations cannot be compared and the
  comparison is *not feasible*.

A verdict is ``feasible`` only when its test passes; a documented negative or inconclusive result is
a valid outcome. Operational synthetic data only; outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Any

import incident_correlation as icr
import operational_features as of

MIN_PER_KIND = 10
DATA_EVENTS = ("quality.checked", "data.profiled")
PRECURSORS = ("stage.failed", "run.failed", "stage.retrying")


def _first_failure(events: Sequence[Mapping[str, Any]], runs: Sequence[str]) -> int | None:
    stamps = [e["timestamp"] for e in events if of.run_key(e) in runs and e["event"] in icr.FAILED]
    return min(stamps) if stamps else None


def precursors(
    events: Sequence[Mapping[str, Any]], manifest: Mapping[str, Any], lookback_ns: int
) -> dict[str, int]:
    """Per incident, the failed or retried events of its component just before it starts."""
    found = {}
    for record in manifest["incidents"]:
        start = _first_failure(events, record["runs"])
        if start is None:
            continue
        before = [
            e
            for e in events
            if start - lookback_ns <= e["timestamp"] < start
            and e["event"] in PRECURSORS
            and e.get("stage") in (None, record["component"])
        ]
        found[record["scenario_id"]] = len(before)
    return found


def assess(
    events: Sequence[Mapping[str, Any]], manifest: Mapping[str, Any], lookback_ns: int
) -> dict[str, Any]:
    kinds = Counter(r["kind"] for r in manifest["incidents"])
    found = precursors(events, manifest, lookback_ns)
    with_precursor = sum(1 for n in found.values() if n)
    data_events = sum(1 for e in events if e["event"] in DATA_EVENTS)
    return {
        "failure_prediction": {
            "incidents_examined": len(found),
            "with_precursor": with_precursor,
            "verdict": "feasible"
            if with_precursor and with_precursor >= MIN_PER_KIND
            else "unsupported",
        },
        "deep_models": {
            "incidents_per_kind": dict(sorted(kinds.items())),
            "minimum_per_kind": MIN_PER_KIND,
            "verdict": (
                "feasible" if kinds and min(kinds.values()) >= MIN_PER_KIND else "not_justified"
            ),
        },
        "modality_comparison": {
            "data_modality_events": data_events,
            "verdict": "feasible" if data_events else "not_feasible",
        },
    }


def _score_root_cause_candidates(
    dq: Mapping[str, Any],
    m: Mapping[str, Any],
    t: Mapping[str, Any],
    ls: Mapping[str, Any],
    slow_thr: float,
) -> list[tuple[str, float]]:
    cands: dict[str, float] = {}
    if (
        dq["schema_drift_columns"] > 0
        or dq["null_fraction"] > 0.1
        or dq["duplicate_fraction"] > 0.08
        or dq["freshness_lag_s"] > 1000
        or dq["psi_numeric_shift"] > 0.25
        or dq["constraint_fail_rate"] > 0.06
    ):
        cands["data_quality"] = 0.85
    if m["mem_pct"] > 80.0 and ls["error_events"] > 0:
        cands["resource"] = 0.80
    if m["duration_s"] > slow_thr and ls["error_events"] == 0:
        cands["latency"] = 0.85
    if t["span_error"] > 0 and ls["error_events"] > 0 and m["mem_pct"] <= 80.0:
        cands["service_or_stage"] = 0.78
    if ls["warning_events"] >= 2 and ls["error_events"] >= 1 and m["mem_pct"] > 72.0:
        cands["competing_signal"] = 0.76
    return sorted(cands.items(), key=lambda kv: -kv[1])


def _expected_root_cause_bucket(fault_domain: str, fault_kind: str) -> str:
    if fault_domain == "silent_data_quality":
        return "data_quality"
    if fault_kind == "delay":
        return "latency"
    if fault_kind in ("resource_pressure", "progressive_degradation", "concurrent_incidents"):
        return "resource"
    return "service_or_stage"


def evaluate_v2_reassessment(corpus_dir: Any) -> dict[str, Any]:
    """Reassess pre-onset prediction, slow-run detection, abstention, and replay on v2."""
    from pathlib import Path

    import numpy as np
    import operational_corpus as oc
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import average_precision_score, f1_score

    features = of.extract_multimodal_features(Path(corpus_dir))
    manifest = oc.evaluation_labels(Path(corpus_dir))
    truth = {ep["episode_id"]: ep for ep in manifest["episodes"]}

    tr = [r for r in features if r["split"] == "train"]
    va = [r for r in features if r["split"] == "val"]
    te = [r for r in features if r["split"] == "test"]

    def _pre_vec(rows: Sequence[Mapping[str, Any]]) -> np.ndarray:
        return np.array(
            [
                [
                    r["pre_onset"]["prev_duration_s"],
                    r["pre_onset"]["prev_mem_pct"],
                    r["pre_onset"]["prev_warn_count"],
                    r["pre_onset"]["prev_null_fraction"],
                ]
                for r in rows
            ],
            dtype=float,
        )

    X_tr, X_va, X_te = _pre_vec(tr), _pre_vec(va), _pre_vec(te)
    y_tr = np.array([int(truth[r["episode_id"]]["is_incident"]) for r in tr])
    y_va = np.array([int(truth[r["episode_id"]]["is_incident"]) for r in va])
    y_te = np.array([int(truth[r["episode_id"]]["is_incident"]) for r in te])

    mu = X_tr.mean(axis=0)
    sd = np.where(X_tr.std(axis=0) > 1e-6, X_tr.std(axis=0), 1.0)
    clf = LogisticRegression(max_iter=300, C=1.0).fit((X_tr - mu) / sd, y_tr)
    p_va = clf.predict_proba((X_va - mu) / sd)[:, 1]
    p_te = clf.predict_proba((X_te - mu) / sd)[:, 1]
    neg_va = p_va[y_va == 0]
    thr = float(np.quantile(neg_va, 0.90)) if len(neg_va) else 0.5
    pred_te = (p_te > thr).astype(int)

    prog_idx = [
        i
        for i, r in enumerate(te)
        if truth[r["episode_id"]]["fault_kind"] == "progressive_degradation"
    ]
    sudden_idx = [
        i
        for i, r in enumerate(te)
        if truth[r["episode_id"]]["is_incident"]
        and truth[r["episode_id"]]["fault_kind"] != "progressive_degradation"
    ]
    neg_idx = [i for i, r in enumerate(te) if not truth[r["episode_id"]]["is_incident"]]

    tr_norm_durs = np.array(
        [r["metrics"]["duration_s"] for r in tr if not truth[r["episode_id"]]["is_incident"]]
    )
    med = float(np.median(tr_norm_durs))
    mad = float(np.median(np.abs(tr_norm_durs - med))) or 1.0
    slow_thr = med + 5.0 * (1.4826 * mad)
    delay_idx = [i for i, r in enumerate(te) if truth[r["episode_id"]]["fault_kind"] == "delay"]
    slow_rec_delay = (
        float(np.mean([te[i]["metrics"]["duration_s"] > slow_thr for i in delay_idx]))
        if delay_idx
        else 0.0
    )
    slow_fpr = (
        float(np.mean([te[i]["metrics"]["duration_s"] > slow_thr for i in neg_idx]))
        if neg_idx
        else 0.0
    )

    diagnosed = correct = abstained = ambig_unk_total = ambig_unk_abstained = 0
    for r in te:
        ep = truth[r["episode_id"]]
        if not ep["is_incident"]:
            continue
        fk = ep["fault_kind"]
        ranked = _score_root_cause_candidates(
            r["data_quality"], r["metrics"], r["traces"], r["logs_structured"], slow_thr
        )
        is_ambig_or_unk = fk in ("ambiguous_cause", "unknown_cause")
        ambig_unk_total += int(is_ambig_or_unk)
        if not ranked or (len(ranked) >= 2 and ranked[0][1] - ranked[1][1] < 0.08):
            abstained += 1
            ambig_unk_abstained += int(is_ambig_or_unk)
            continue
        diagnosed += 1
        correct += int(ranked[0][0] == _expected_root_cause_bucket(ep["fault_domain"], fk))

    replay_ok = of.extract_multimodal_features(Path(corpus_dir)) == features

    return {
        "status": "exploratory_synthetic",
        "corpus_version": manifest["generator_version"],
        "episodes_total": manifest["episode_count"],
        "pre_onset_prediction": {
            "separated_from_post_onset_detection": True,
            "test_auprc": round(float(average_precision_score(y_te, p_te)), 4),
            "test_f1_at_10pct_val_fpr": round(float(f1_score(y_te, pred_te, zero_division=0)), 4),
            "progressive_degradation_recall": round(
                float(np.mean(pred_te[prog_idx])) if prog_idx else 0.0, 4
            ),
            "sudden_fault_recall": round(
                float(np.mean(pred_te[sudden_idx])) if sudden_idx else 0.0, 4
            ),
            "normal_benign_fpr": round(float(np.mean(pred_te[neg_idx])) if neg_idx else 0.0, 4),
        },
        "slow_run_detection": {
            "duration_threshold_s": round(slow_thr, 2),
            "delay_recall": round(slow_rec_delay, 4),
            "non_incident_fpr": round(slow_fpr, 4),
        },
        "root_cause_abstention": {
            "test_incidents": diagnosed + abstained,
            "diagnosed": diagnosed,
            "abstained": abstained,
            "coverage": round(diagnosed / max(1, diagnosed + abstained), 4),
            "top1_precision_over_diagnosed": round(correct / max(1, diagnosed), 4),
            "ambiguous_or_unknown_abstention_rate": round(
                ambig_unk_abstained / max(1, ambig_unk_total), 4
            ),
        },
        "deterministic_replay_ok": replay_ok,
    }
