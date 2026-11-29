"""Operational features with point-in-time correctness (#173).

``snapshot`` turns the events of a detector view (``incident_catalog.detector_view`` or an
archive) into one feature row per run as it was known at a decision time: only events with a
timestamp at or before the decision are read, so a feature cannot carry information from a later
failure. Every row has ``available_at_ns``, the time of the latest event it used (never after the
decision). Identifiers (``run_key``, ``decision_ns``) are keys for joins; ``FEATURES`` lists the
only columns a model may use as predictors.

A feature that is not defined yet is ``None``, never zero: ``seconds_since_failure`` has no value
before a run has failed, and an open run has ``elapsed_s`` but no outcome. ``leak_check`` runs any
extractor on the full history and on the history cut at the decision and reports every difference,
which is how the framework catches a feature that looks into the future. Events without a run id
are not attributed and are ignored. Operational telemetry only; no benchmark view; outside the
scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

SECOND = 1_000_000_000
KEYS = ("run_key", "decision_ns", "available_at_ns")
FEATURES = (
    "attempts",
    "failures",
    "transient_failures",
    "open",
    "elapsed_s",
    "seconds_since_failure",
    "last_failure_class",
    "window_failures",
    "window_runs_started",
)
Event = Mapping[str, Any]
Extractor = Callable[[Sequence[Event], int], list[dict[str, Any]]]


def run_key(event: Event) -> str | None:
    return event.get("dag_run_id") or event.get("pipeline_run_id")


def snapshot(events: Sequence[Event], decision_ns: int, window_s: float = 600.0) -> list[dict]:
    """One row per run that had started by ``decision_ns``, from events up to that time only."""
    known = sorted((e for e in events if e["timestamp"] <= decision_ns and run_key(e)), key=_order)
    window_start = decision_ns - int(window_s * SECOND)
    in_window = [e for e in known if e["timestamp"] > window_start]
    window_failures = sum(1 for e in in_window if e["event"] == "run.failed")
    window_starts = sum(1 for e in in_window if e["event"] == "run.started")
    rows = []
    for key in sorted({run_key(e) for e in known if e["event"] == "run.started"}):
        mine = [e for e in known if run_key(e) == key]
        failures = [e for e in mine if e["event"] == "run.failed"]
        last = failures[-1] if failures else None
        done = mine[-1]["event"] in ("run.completed", "run.failed")
        first = mine[0]["timestamp"]
        rows.append(
            {
                "run_key": key,
                "decision_ns": decision_ns,
                "available_at_ns": mine[-1]["timestamp"],
                "attempts": sum(1 for e in mine if e["event"] == "run.started"),
                "failures": len(failures),
                "transient_failures": sum(1 for e in failures if e.get("transient") is True),
                "open": not done,
                "elapsed_s": (decision_ns - first) / SECOND if not done else None,
                "seconds_since_failure": (
                    (decision_ns - last["timestamp"]) / SECOND if last else None
                ),
                "last_failure_class": last.get("failure_class") if last else None,
                "window_failures": window_failures,
                "window_runs_started": window_starts,
            }
        )
    return rows


def _order(event: Event) -> tuple:
    return (event["timestamp"], event["event"], run_key(event) or "")


def leak_check(extract: Extractor, events: Sequence[Event], decision_ns: int) -> list[str]:
    """Findings when an extractor's rows depend on events after the decision or claim to."""
    full = extract(events, decision_ns)
    cut = extract([e for e in events if e["timestamp"] <= decision_ns], decision_ns)
    findings = []
    if full != cut:
        findings.append("rows change when events after the decision are removed")
    for row in full:
        if row["available_at_ns"] > decision_ns:
            findings.append(f"{row['run_key']}: available after the decision")
    return findings


def extract_multimodal_features(
    corpus_dir: Any, cutoff_by_episode: Mapping[str, int] | None = None
) -> list[dict[str, Any]]:
    """Extract point-in-time log, metric, trace, data-quality, and context features per episode."""
    import hashlib
    import json
    from pathlib import Path

    import operational_corpus as oc

    view = oc.detector_view(Path(corpus_dir))
    by_ep: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for mod in ("logs", "spans", "metrics", "data_quality"):
        for rec in view[mod]:
            by_ep.setdefault(rec["episode_id"], {}).setdefault(mod, []).append(rec)

    rows: list[dict[str, Any]] = []
    for ctx in view["context"]:
        ep_id = ctx["episode_id"]
        cutoff = (
            cutoff_by_episode[ep_id]
            if cutoff_by_episode and ep_id in cutoff_by_episode
            else ctx["decision_ns"]
        )
        ep_mods = by_ep.get(ep_id, {})

        logs = [r for r in ep_mods.get("logs", []) if r["timestamp"] <= cutoff]
        spans = [r for r in ep_mods.get("spans", []) if r["timestamp"] <= cutoff]
        mets = [r for r in ep_mods.get("metrics", []) if r["timestamp"] <= cutoff]
        dqs = [r for r in ep_mods.get("data_quality", []) if r["timestamp"] <= cutoff]
        stamps = [ctx["timestamp"]] + [
            r["timestamp"] for grp in (logs, spans, mets, dqs) for r in grp
        ]
        avail_ns = max(stamps)

        m0 = mets[-1] if mets else {}
        dq0 = dqs[-1] if dqs else {}
        logs_text = "\n".join(r.get("raw_text", "") for r in logs)
        logs_struct = {
            "present": 1.0 if logs else 0.0,
            "error_events": float(sum(r.get("error_events", 0) for r in logs)),
            "warning_events": float(sum(r.get("warning_events", 0) for r in logs)),
            "retries_logged": float(sum(r.get("retries_logged", 0) for r in logs)),
        }
        traces_feat = {
            "present": 1.0 if spans else 0.0,
            "span_duration_s": float(max((r.get("duration_s", 0.0) for r in spans), default=0.0)),
            "span_error": float(any(r.get("status_error") for r in spans)),
            "child_spans": float(sum(r.get("child_spans", 0) for r in spans)),
        }
        metrics_feat = {
            "present": 1.0 if mets else 0.0,
            "duration_s": float(m0.get("duration_s", 0.0)),
            "mem_pct": float(m0.get("mem_pct", 0.0)),
            "cpu_pct": float(m0.get("cpu_pct", 0.0)),
            "retries": float(m0.get("retries", 0.0)),
            "rows_processed": float(m0.get("rows_processed", 0.0)),
            "exporter_drops": float(m0.get("exporter_drops", 0.0)),
        }
        pre_onset_feat = {
            "prev_duration_s": float(m0.get("prev_duration_s", 0.0)),
            "prev_mem_pct": float(m0.get("prev_mem_pct", 0.0)),
            "prev_warn_count": float(m0.get("prev_warn_count", 0.0)),
            "prev_null_fraction": float(dq0.get("prev_null_fraction", 0.0)),
        }
        dq_feat = {
            "present": 1.0 if dqs else 0.0,
            "null_fraction": float(dq0.get("null_fraction", 0.0)),
            "duplicate_fraction": float(dq0.get("duplicate_fraction", 0.0)),
            "schema_drift_columns": float(dq0.get("schema_drift_columns", 0.0)),
            "constraint_fail_rate": float(dq0.get("constraint_fail_rate", 0.0)),
            "freshness_lag_s": float(dq0.get("freshness_lag_s", 0.0)),
            "psi_numeric_shift": float(dq0.get("psi_numeric_shift", 0.0)),
        }
        payload = json.dumps(
            {
                "ep": ep_id,
                "logs": logs_text,
                "metrics": metrics_feat,
                "traces": traces_feat,
                "dq": dq_feat,
            },
            sort_keys=True,
        )
        rows.append(
            {
                "episode_id": ep_id,
                "run_ids": list(ctx["run_ids"]),
                "topology": ctx["topology"],
                "stage": ctx["stage"],
                "split": ctx["split"],
                "template_group": ctx["template_group"],
                "incident_group": ctx["incident_group"],
                "unseen_template": ctx["unseen_template"],
                "available_modalities": list(ctx["available_modalities"]),
                "decision_ns": cutoff,
                "available_at_ns": avail_ns,
                "source_path": str(Path(corpus_dir) / "telemetry"),
                "payload_digest": hashlib.sha256(payload.encode()).hexdigest(),
                "logs_text": logs_text,
                "logs_structured": logs_struct,
                "traces": traces_feat,
                "metrics": metrics_feat,
                "data_quality": dq_feat,
                "pre_onset": pre_onset_feat,
            }
        )
    return rows
