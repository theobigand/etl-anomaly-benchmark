"""Versioned v2 multimodal synthetic operational corpus (#172, #175, #180).

Generates independent operational episodes (default scale=4 -> 960 episodes: 640 incidents across
20 fault and complex regimes, 220 ordinary runs, and 100 benign-warning runs) with strict
separation between detector-visible telemetry (telemetry/{logs,spans,metrics,data_quality,context})
and evaluation-only labels (`ground_truth/episodes.json`).

Synthetic operational telemetry only; never touches benchmark datasets and sits outside the
scientific fingerprint (ADR-0001). Preserves v1 `incident_catalog.py` untouched.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path
from typing import Any

import elt_duckdb
import numpy as np
import obs_redaction

GENERATOR_VERSION = "2.0.0"
SECOND = 1_000_000_000
TOPOLOGIES = (
    "orders_elt",
    "billing_sync",
    "sensor_ingest",
    "catalog_dbt",
    "clickstream_spark",
    "ledger_pg",
)
STAGES = ("ingest", "validate", "transform", "load")
TELEMETRY_FILES = ("logs", "spans", "metrics", "data_quality", "context")

# 20 fault/complex regimes: 8 episodes per regime per unit scale (scale=4 -> 32 each = 640)
FAULT_KINDS = (
    "failure",
    "timeout",
    "retry_storm",
    "delay",
    "unavailability",
    "resource_pressure",
    "dependency_failure",
    "schema_mismatch",
    "missing_values_spike",
    "duplicate_records",
    "constraint_violation",
    "freshness_lag",
    "distribution_shift",
    "transformation_error",
    "relational_integrity_failure",
    "progressive_degradation",
    "cascading_failure",
    "concurrent_incidents",
    "ambiguous_cause",
    "unknown_cause",
)
NON_INCIDENT_KINDS = ("normal", "benign_warning")
ALL_KINDS = FAULT_KINDS + NON_INCIDENT_KINDS

# Coarse root-cause domain for retrieval relevance and multimodal domain breakdown
FAULT_DOMAIN = {
    "failure": "infra_ops",
    "timeout": "infra_ops",
    "retry_storm": "infra_ops",
    "delay": "infra_ops",
    "unavailability": "infra_ops",
    "resource_pressure": "infra_ops",
    "dependency_failure": "infra_ops",
    "schema_mismatch": "silent_data_quality",
    "missing_values_spike": "silent_data_quality",
    "duplicate_records": "silent_data_quality",
    "constraint_violation": "silent_data_quality",
    "freshness_lag": "silent_data_quality",
    "distribution_shift": "silent_data_quality",
    "transformation_error": "transform_relational",
    "relational_integrity_failure": "transform_relational",
    "progressive_degradation": "complex_multi_stage",
    "cascading_failure": "complex_multi_stage",
    "concurrent_incidents": "complex_multi_stage",
    "ambiguous_cause": "complex_multi_stage",
    "unknown_cause": "complex_multi_stage",
    "normal": "non_incident",
    "benign_warning": "non_incident",
}

EPISODE_CATEGORY = {
    "schema_mismatch": "controlled_data_fault",
    "missing_values_spike": "controlled_data_fault",
    "duplicate_records": "controlled_data_fault",
    "constraint_violation": "controlled_data_fault",
    "freshness_lag": "controlled_data_fault",
    "distribution_shift": "controlled_data_fault",
    "failure": "controlled_operational_failure",
    "timeout": "controlled_operational_failure",
    "retry_storm": "controlled_operational_failure",
    "delay": "controlled_operational_failure",
    "unavailability": "controlled_operational_failure",
    "resource_pressure": "controlled_operational_failure",
    "dependency_failure": "controlled_operational_failure",
    "transformation_error": "controlled_operational_failure",
    "relational_integrity_failure": "controlled_operational_failure",
    "progressive_degradation": "simulated_natural_failure",
    "cascading_failure": "simulated_natural_failure",
    "concurrent_incidents": "simulated_natural_failure",
    "ambiguous_cause": "simulated_natural_failure",
    "unknown_cause": "simulated_natural_failure",
    "benign_warning": "benign_suspicious",
    "normal": "ordinary_run",
}

# Natural operational log phrasings (never naming ground-truth fault_kind tokens!)
# Each kind has 2 seen template families (train/val/test) and 1 unseen template family (test only).
_LOG_TEMPLATES: dict[str, tuple[str, str, str]] = {
    "failure": (
        "ERROR RuntimeError in worker {uid} at /srv/jobs/{pipe}/step.py:{ln}\n"
        "  Traceback: ValueError unexpected nil buffer during batch commit",
        "ERROR Task process exited code 1 on host node-{num} for {pipe}\n"
        "  Unhandled exception raised while finalizing stage output",
        "ERROR Fatal abort in executor {uid} while flushing {pipe} frame {num}\n"
        "  Subprocess returned non-zero status on local shard",
    ),
    "timeout": (
        "ERROR Deadline exceeded after {dur}s waiting for worker {uid} in {pipe}\n"
        "  SocketReadError: upstream gateway did not reply before cutoff",
        "ERROR Execution timer expired at {dur}s on {pipe} stage step\n"
        "  Cancelled pending query handle {uid}",
        "ERROR Remote RPC exceeded wall clock limit ({dur}s) for {pipe} worker {num}\n"
        "  Aborted stalled transport channel {uid}",
    ),
    "retry_storm": (
        "WARN Attempt {att} failed on {pipe} node-{num}; backing off {dur}s\n"
        "ERROR Transient lock contention repeated {att} times for job {uid}",
        "WARN Re-queueing stage task {uid} after temporary I/O hiccup ({att} tries)\n"
        "ERROR Retry budget depleted on {pipe} shard {num}",
        "WARN Repeated transient bounce on {pipe} slot {num} attempt {att}\n"
        "ERROR Exhausted automatic backoff loop for handle {uid}",
    ),
    "delay": (
        "INFO Stage completed slowly in {dur}s on {pipe} worker {uid} (queue wait elevated)",
        "INFO Batch finished with extended elapsed duration {dur}s on node-{num} for {pipe}",
        "INFO Prolonged run wall time {dur}s observed while draining {pipe} partition {num}",
    ),
    "unavailability": (
        "ERROR Service endpoint 10.0.{num}.12:4318 unreachable from {pipe} worker {uid}\n"
        "  ConnectionRefusedError: collector or backend daemon offline",
        "ERROR HTTP 503 backend unavailable during {pipe} export on host node-{num}\n"
        "  Health probe returned empty response for {uid}",
        "ERROR Downstream sink refused TCP handshake for {pipe} attempt {uid}\n"
        "  Target cluster member node-{num} unreachable",
    ),
    "resource_pressure": (
        "ERROR MemoryError container RSS reached {mem}% limit on {pipe} worker {uid}\n"
        "  Spill directory /tmp/spill_{num} exhausted disk quota",
        "ERROR Worker {uid} killed by cgroup OOM guard at {mem}% memory on {pipe}\n"
        "  Heap allocation failed during sort buffer expansion",
        "ERROR Allocator refused buffer request ({mem}% resident ceiling) on {pipe} node-{num}\n"
        "  Scratch volume saturated for task {uid}",
    ),
    "dependency_failure": (
        "ERROR Upstream warehouse endpoint refused auth token for {pipe} task {uid}\n"
        "  BrokenPipeError reading feed from partner host node-{num}",
        "ERROR External catalog API returned 502 Bad Gateway during {pipe} pull {uid}\n"
        "  Cannot fetch parent manifest from remote server {num}",
        "ERROR Linked upstream producer dropped stream mid-transfer for {pipe} job {uid}\n"
        "  Handshake reset by peer node-{num}",
    ),
    "schema_mismatch": (
        "INFO Pipeline run completed cleanly for {pipe} job {uid} in {dur}s ({rows} rows)",
        "INFO All stages succeeded on {pipe} node-{num}; validation passed ({rows} rows)",
        "INFO Scheduled batch {uid} finished nominal on {pipe} ({dur}s, {rows} rows)",
    ),
    "missing_values_spike": (
        "INFO Pipeline run completed cleanly for {pipe} job {uid} in {dur}s ({rows} rows)",
        "INFO All stages succeeded on {pipe} node-{num}; validation passed ({rows} rows)",
        "INFO Scheduled batch {uid} finished nominal on {pipe} ({dur}s, {rows} rows)",
    ),
    "duplicate_records": (
        "INFO Pipeline run completed cleanly for {pipe} job {uid} in {dur}s ({rows} rows)",
        "INFO All stages succeeded on {pipe} node-{num}; validation passed ({rows} rows)",
        "INFO Scheduled batch {uid} finished nominal on {pipe} ({dur}s, {rows} rows)",
    ),
    "constraint_violation": (
        "WARN Validation suite flagged range or domain exceptions in {pipe} batch {uid}",
        "INFO Quality check finished with expectation warnings on {pipe} node-{num}",
        "WARN Post-stage verifier noted out-of-bounds values in {pipe} partition {num}",
    ),
    "freshness_lag": (
        "INFO Pipeline run completed cleanly for {pipe} job {uid} in {dur}s ({rows} rows)",
        "INFO All stages succeeded on {pipe} node-{num}; validation passed ({rows} rows)",
        "INFO Scheduled batch {uid} finished nominal on {pipe} ({dur}s, {rows} rows)",
    ),
    "distribution_shift": (
        "INFO Pipeline run completed cleanly for {pipe} job {uid} in {dur}s ({rows} rows)",
        "INFO All stages succeeded on {pipe} node-{num}; validation passed ({rows} rows)",
        "INFO Scheduled batch {uid} finished nominal on {pipe} ({dur}s, {rows} rows)",
    ),
    "transformation_error": (
        "ERROR SQL compilation error in {pipe} model /srv/dbt/{pipe}/mart.sql:{ln}\n"
        "  ConversionException: cannot cast VARCHAR token to DECIMAL(18,2) in {uid}",
        "ERROR DuckDB binder error on {pipe} node-{num} during aggregation\n"
        "  Division by zero or invalid expression in step {uid}",
        "ERROR Query planner rejected malformed expression on {pipe} job {uid}\n"
        "  Type coercion failed at line {ln}",
    ),
    "relational_integrity_failure": (
        "ERROR PostgreSQL IntegrityError on {pipe} table orders_fact in task {uid}\n"
        "  DETAIL: Key (customer_id)=({num}) is not present in parent table",
        "ERROR Unique key violation on {pipe} relational load worker {uid}\n"
        "  Transaction rolled back after orphan child records on shard {num}",
        "ERROR Referential check rejected child batch on {pipe} handle {uid}\n"
        "  Parent lookup missed key {num} during atomic commit",
    ),
    "progressive_degradation": (
        "WARN Elevated GC pause and slow I/O ({dur}s, mem {mem}%) on {pipe} worker {uid}\n"
        "ERROR Step eventually breached latency SLO on node-{num}",
        "WARN Throughput steadily declining over recent batches on {pipe} ({dur}s)\n"
        "ERROR Memory pressure {mem}% caused late batch abort in {uid}",
        "WARN Gradual queue backlog buildup ({dur}s, {mem}% RSS) on {pipe} shard {num}\n"
        "ERROR Sustained slowdown triggered job abort {uid}",
    ),
    "cascading_failure": (
        "ERROR Upstream feed stalled ({dur}s) on {pipe} stage ingest task {uid}\n"
        "ERROR Downstream mart build aborted: missing upstream partition node-{num}",
        "ERROR Parent step {uid} aborted with socket error on {pipe}\n"
        "ERROR Dependent relational load skipped after broken parent artifact {num}",
        "ERROR Initial extractor stalled ({dur}s) on {pipe} shard {num}\n"
        "ERROR Secondary validation and load stages aborted consecutively in {uid}",
    ),
    "concurrent_incidents": (
        "ERROR Worker {uid} socket hang ({dur}s) on {pipe} while sibling job hit OOM {mem}%\n"
        "ERROR Overlapping stage aborts recorded across parallel tasks node-{num}",
        "ERROR Dual fault window: DB lock error and high memory ({mem}%) on {pipe} {uid}\n"
        "WARN Independent pipelines logged parallel errors on host node-{num}",
        "ERROR Simultaneous transport stall ({dur}s) and heap pressure ({mem}%) in {pipe} {uid}\n"
        "ERROR Parallel step aborts observed on cluster node-{num}",
    ),
    "ambiguous_cause": (
        "ERROR Stage exited non-zero on {pipe} worker {uid} after {dur}s (mem {mem}%)\n"
        "WARN Generic wrapper error without specific upstream trace on node-{num}",
        "ERROR Unclassified stage error on {pipe} job {uid}: check upstream and memory ({mem}%)\n"
        "WARN Partial stack trace truncated after {dur}s",
        "ERROR Indeterminate task abort in {pipe} handle {uid} ({dur}s elapsed)\n"
        "WARN Both network jitter and high RSS ({mem}%) observed on node-{num}",
    ),
    "unknown_cause": (
        "ERROR Novel kernel seccomp trap 0x{num}f in sandboxed plugin for {pipe} {uid}\n"
        "  Unexpected ABI fault outside catalogued runtime errors",
        "ERROR Unseen serialization checksum fault in Arrow IPC stream on {pipe} {uid}\n"
        "  Codec version mismatch byte 0x{num}a",
        "ERROR Hardware ECC page fault reported during columnar scan on {pipe} node-{num}\n"
        "  Unrecognized subsystem signal in job {uid}",
    ),
    "normal": (
        "INFO Pipeline run completed cleanly for {pipe} job {uid} in {dur}s ({rows} rows)",
        "INFO All stages succeeded on {pipe} node-{num}; validation passed ({rows} rows)",
        "INFO Scheduled batch {uid} finished nominal on {pipe} ({dur}s, {rows} rows)",
    ),
    "benign_warning": (
        "WARN Deprecation notice: legacy flag ignored in {pipe} worker {uid}; "
        "run succeeded ({dur}s)",
        "WARN Minor cache miss rate uptick on {pipe} node-{num}; "
        "recovered automatically ({rows} rows)",
        "WARN Optional metadata header absent in {pipe} job {uid}; fallback applied, exit 0",
    ),
}

FORBIDDEN_TELEMETRY_WORDS = frozenset(FAULT_KINDS) | {"ground_truth", "incident_manifest"}
FORBIDDEN_WORD_RE = re.compile(
    r"\b(" + "|".join(re.escape(w) for w in sorted(FORBIDDEN_TELEMETRY_WORDS)) + r")\b"
)


def _split_for_episode(kind: str, idx_in_kind: int, total_in_kind: int) -> tuple[str, int, bool]:
    """Deterministic split + template index ensuring unseen templates & unknown_cause isolation."""
    if kind == "unknown_cause":
        # Never in train; split between val (25%) and test (75%)
        split = "val" if idx_in_kind < max(1, total_in_kind // 4) else "test"
        return split, 2 if split == "test" else 0, split == "test"
    cut_train = int(round(total_in_kind * 0.6))
    cut_val = int(round(total_in_kind * 0.8))
    if idx_in_kind < cut_train:
        return "train", idx_in_kind % 2, False
    if idx_in_kind < cut_val:
        return "val", idx_in_kind % 2, False
    # Half of test episodes use the held-out unseen template family (index 2)
    unseen = (idx_in_kind - cut_val) % 2 == 1
    return "test", (2 if unseen else idx_in_kind % 2), unseen


def _generate_episode(
    ep_idx: int,
    kind: str,
    idx_in_kind: int,
    total_in_kind: int,
    rng: Any,
) -> tuple[dict[str, Any], dict[str, list[dict[str, Any]]]]:
    split, tmpl_idx, unseen = _split_for_episode(kind, idx_in_kind, total_in_kind)
    ep_id = f"ep_{ep_idx:04d}"
    pipe = TOPOLOGIES[(ep_idx + idx_in_kind) % len(TOPOLOGIES)]
    stage = STAGES[int(rng.integers(len(STAGES)))]
    is_inc = kind in FAULT_KINDS
    base_ts = (1_760_000_000 + ep_idx * 900) * SECOND
    uid = f"{int(rng.integers(10**9, 10**10)):08x}-{ep_idx:04x}"
    num = int(rng.integers(10, 99))
    ln = int(rng.integers(40, 480))

    # Noisy precursors on progressive_degradation (~65%) and false precursors on normal (~10%)
    if kind == "progressive_degradation":
        has_precursor = bool(rng.random() < 0.65)
    elif not is_inc:
        has_precursor = bool(rng.random() < 0.10)
    else:
        has_precursor = bool(rng.random() < 0.12)

    # Pre-onset baseline metrics (for pre-onset failure prediction)
    prev_dur_s = round(float(rng.uniform(4.0, 9.0)) + (11.5 if has_precursor else 0.0), 2)
    prev_mem_pct = round(float(rng.uniform(35.0, 55.0)) + (26.0 if has_precursor else 0.0), 1)
    prev_warn_cnt = int(rng.integers(2, 6)) if has_precursor else int(rng.integers(0, 2))
    prev_null_frac = round(float(rng.uniform(0.0, 0.015)) + (0.04 if has_precursor else 0.0), 4)

    # Default healthy signals
    dur_s = round(float(rng.uniform(4.0, 11.0)), 2)
    mem_pct = round(float(rng.uniform(35.0, 62.0)), 1)
    cpu_pct = round(float(rng.uniform(22.0, 58.0)), 1)
    retries = 0
    rows_cnt = int(rng.integers(900, 1500))
    span_error = False
    log_errors = 0
    log_warns = 0
    exporter_drops = 0
    null_frac = round(float(rng.uniform(0.0, 0.015)), 4)
    dup_frac = round(float(rng.uniform(0.0, 0.008)), 4)
    schema_drift = 0
    constraint_fail = 0.0
    freshness_lag_s = round(float(rng.uniform(15.0, 180.0)), 1)
    psi_shift = round(float(rng.uniform(0.01, 0.09)), 4)
    detect_delay_s = round(float(rng.uniform(2.0, 12.0)), 2)

    # Fault-specific multi-modality signature
    if kind == "benign_warning":
        log_warns = int(rng.integers(1, 4))
        dur_s = round(float(rng.uniform(7.0, 16.0)), 2)
        mem_pct = round(float(rng.uniform(48.0, 70.0)), 1)
    elif kind == "failure":
        log_errors, span_error = 2, True
        dur_s = round(float(rng.uniform(2.0, 8.0)), 2)
    elif kind == "timeout":
        log_errors, span_error, retries = 2, True, 1
        dur_s = round(float(rng.uniform(45.0, 95.0)), 2)
        detect_delay_s = round(dur_s * 0.85, 2)
    elif kind == "retry_storm":
        retries = int(rng.integers(4, 9))
        log_errors, log_warns, span_error = retries, retries, True
        dur_s = round(float(rng.uniform(25.0, 65.0)), 2)
    elif kind == "delay":
        dur_s = round(float(rng.uniform(85.0, 210.0)), 2)
        cpu_pct = round(float(rng.uniform(55.0, 82.0)), 1)
        detect_delay_s = round(dur_s * 0.7, 2)
    elif kind == "unavailability":
        log_errors, span_error, exporter_drops = 2, True, int(rng.integers(5, 20))
    elif kind == "resource_pressure":
        log_errors, span_error = 2, True
        mem_pct = round(float(rng.uniform(89.0, 99.5)), 1)
        cpu_pct = round(float(rng.uniform(82.0, 98.0)), 1)
        dur_s = round(float(rng.uniform(30.0, 75.0)), 2)
    elif kind == "dependency_failure":
        log_errors, span_error, retries = 2, True, int(rng.integers(1, 3))
        dur_s = round(float(rng.uniform(12.0, 35.0)), 2)
    elif kind == "schema_mismatch":
        schema_drift = int(rng.integers(1, 4))
        detect_delay_s = round(float(rng.uniform(8.0, 20.0)), 2)
    elif kind == "missing_values_spike":
        null_frac = round(float(rng.uniform(0.18, 0.55)), 4)
        detect_delay_s = round(float(rng.uniform(8.0, 22.0)), 2)
    elif kind == "duplicate_records":
        dup_frac = round(float(rng.uniform(0.12, 0.40)), 4)
        detect_delay_s = round(float(rng.uniform(8.0, 22.0)), 2)
    elif kind == "constraint_violation":
        constraint_fail = round(float(rng.uniform(0.08, 0.35)), 4)
        log_warns = int(rng.integers(1, 3))
        detect_delay_s = round(float(rng.uniform(6.0, 18.0)), 2)
    elif kind == "freshness_lag":
        freshness_lag_s = round(float(rng.uniform(3600.0, 86400.0)), 1)
        detect_delay_s = round(float(rng.uniform(10.0, 25.0)), 2)
    elif kind == "distribution_shift":
        psi_shift = round(float(rng.uniform(0.32, 0.85)), 4)
        detect_delay_s = round(float(rng.uniform(10.0, 25.0)), 2)
    elif kind == "transformation_error":
        log_errors, span_error = 2, True
        constraint_fail = round(float(rng.uniform(0.02, 0.10)), 4)
    elif kind == "relational_integrity_failure":
        log_errors, span_error = 2, True
        dup_frac = round(float(rng.uniform(0.04, 0.15)), 4)
        constraint_fail = round(float(rng.uniform(0.05, 0.20)), 4)
    elif kind == "progressive_degradation":
        log_errors, log_warns, span_error = 1, 2, True
        dur_s = round(float(rng.uniform(40.0, 110.0)), 2)
        mem_pct = round(float(rng.uniform(82.0, 96.0)), 1)
    elif kind == "cascading_failure":
        log_errors, span_error, retries = 3, True, 2
        dur_s = round(float(rng.uniform(35.0, 85.0)), 2)
        null_frac = round(float(rng.uniform(0.06, 0.20)), 4)
    elif kind == "concurrent_incidents":
        log_errors, span_error, retries = 3, True, 2
        dur_s = round(float(rng.uniform(30.0, 90.0)), 2)
        mem_pct = round(float(rng.uniform(84.0, 97.0)), 1)
    elif kind == "ambiguous_cause":
        log_errors, log_warns, span_error = 1, 2, True
        dur_s = round(float(rng.uniform(22.0, 55.0)), 2)
        mem_pct = round(float(rng.uniform(74.0, 88.0)), 1)
    elif kind == "unknown_cause":
        log_errors, span_error = 2, True
        dur_s = round(float(rng.uniform(15.0, 45.0)), 2)

    # Realistic missing-modality rates (~8% missing logs, ~6% missing spans)
    has_logs = not (rng.random() < 0.08)
    has_spans = not (rng.random() < 0.06)
    available = ["metrics", "data_quality", "context"]
    if has_logs:
        available.insert(0, "logs")
    if has_spans:
        available.insert(1 if has_logs else 0, "spans")

    onset_ns = base_ts + 2 * SECOND
    decision_ns = base_ts + int((dur_s + 5.0) * SECOND)
    recovery_ns = decision_ns + 60 * SECOND if is_inc else None
    run_ids = (
        [f"r{ep_idx:04d}-a", f"r{ep_idx:04d}-b"]
        if kind in ("cascading_failure", "concurrent_incidents")
        else [f"r{ep_idx:04d}"]
    )

    msg = _LOG_TEMPLATES[kind][tmpl_idx].format(
        uid=uid,
        pipe=pipe,
        ln=ln,
        num=num,
        dur=dur_s,
        att=max(1, retries),
        mem=mem_pct,
        rows=rows_cnt,
    )
    logs_records: list[dict[str, Any]] = []
    if has_logs:
        logs_records.append(
            {
                "episode_id": ep_id,
                "run_id": run_ids[0],
                "timestamp": onset_ns,
                "event": "stage.failed"
                if log_errors
                else ("stage.retrying" if log_warns else "run.completed"),
                "stage": stage,
                "error_events": log_errors,
                "warning_events": log_warns,
                "retries_logged": retries,
                "raw_text": msg,
            }
        )

    spans_records: list[dict[str, Any]] = []
    if has_spans:
        spans_records.append(
            {
                "episode_id": ep_id,
                "run_id": run_ids[0],
                "timestamp": onset_ns + SECOND,
                "span_name": f"{pipe}.{stage}",
                "duration_s": dur_s,
                "status_error": span_error,
                "child_spans": 2 + len(run_ids),
                "clock_skew_ms": round(float(rng.uniform(-35.0, 35.0)), 1),
            }
        )

    metrics_records = [
        {
            "episode_id": ep_id,
            "run_id": run_ids[0],
            "timestamp": onset_ns + SECOND,
            "duration_s": dur_s,
            "mem_pct": mem_pct,
            "cpu_pct": cpu_pct,
            "retries": retries,
            "rows_processed": rows_cnt,
            "exporter_drops": exporter_drops,
            "prev_duration_s": prev_dur_s,
            "prev_mem_pct": prev_mem_pct,
            "prev_warn_count": prev_warn_cnt,
        }
    ]
    dq_records = [
        {
            "episode_id": ep_id,
            "run_id": run_ids[0],
            "timestamp": onset_ns + 2 * SECOND,
            "null_fraction": null_frac,
            "duplicate_fraction": dup_frac,
            "schema_drift_columns": schema_drift,
            "constraint_fail_rate": constraint_fail,
            "freshness_lag_s": freshness_lag_s,
            "psi_numeric_shift": psi_shift,
            "prev_null_fraction": prev_null_frac,
        }
    ]
    ctx_records = [
        {
            "episode_id": ep_id,
            "run_ids": run_ids,
            "timestamp": base_ts,
            "decision_ns": decision_ns,
            "topology": pipe,
            "stage": stage,
            "split": split,
            "template_group": f"tg_{ALL_KINDS.index(kind):02d}_{tmpl_idx}",
            "incident_group": f"ig_{ep_idx:04d}",
            "unseen_template": unseen,
            "available_modalities": available,
        }
    ]

    episode_truth = {
        "episode_id": ep_id,
        "run_ids": run_ids,
        "topology": pipe,
        "stage": stage,
        "fault_kind": kind,
        "fault_domain": FAULT_DOMAIN[kind],
        "episode_category": EPISODE_CATEGORY[kind],
        "is_incident": is_inc,
        "split": split,
        "template_group": ctx_records[0]["template_group"],
        "incident_group": ctx_records[0]["incident_group"],
        "unseen_template": unseen,
        "available_modalities": available,
        "has_precursor": has_precursor,
        "onset_ns": onset_ns,
        "decision_ns": decision_ns,
        "recovery_ns": recovery_ns,
        "detection_delay_s": detect_delay_s,
    }
    return episode_truth, {
        "logs": logs_records,
        "spans": spans_records,
        "metrics": metrics_records,
        "data_quality": dq_records,
        "context": ctx_records,
    }


def generate(seed: int = 2026, out: Path = Path("tmp_corpus"), scale: int = 4) -> dict[str, Any]:
    """Generate versioned multimodal operational corpus (`scale=4` -> 960 episodes)."""
    if scale < 1:
        raise ValueError("scale must be >= 1")
    out = elt_duckdb.check_output_dir(Path(out))
    rng = np.random.default_rng(seed)
    counts = {k: 8 * scale for k in FAULT_KINDS}
    counts["normal"] = 55 * scale
    counts["benign_warning"] = 25 * scale

    buckets: dict[str, list[dict[str, Any]]] = {name: [] for name in TELEMETRY_FILES}
    episodes: list[dict[str, Any]] = []
    ep_idx = 0
    for kind in ALL_KINDS:
        total = counts[kind]
        for j in range(total):
            truth, recs = _generate_episode(ep_idx, kind, j, total, rng)
            episodes.append(truth)
            for name in TELEMETRY_FILES:
                buckets[name].extend(recs[name])
            ep_idx += 1

    work = out.with_name(out.name + ".partial")
    shutil.rmtree(work, ignore_errors=True)
    (work / "telemetry").mkdir(parents=True)
    (work / "ground_truth").mkdir(parents=True)

    digests: dict[str, str] = {}
    for name in TELEMETRY_FILES:
        text = "".join(json.dumps(r, sort_keys=True) + "\n" for r in buckets[name])
        (work / "telemetry" / f"{name}.jsonl").write_text(text)
        digests[name] = hashlib.sha256(text.encode()).hexdigest()

    manifest = {
        "generator_version": GENERATOR_VERSION,
        "seed": seed,
        "scale": scale,
        "episode_count": len(episodes),
        "telemetry_digests": digests,
        "episodes": episodes,
    }
    (work / "ground_truth" / "episodes.json").write_text(
        json.dumps(manifest, indent=1, sort_keys=True) + "\n"
    )
    shutil.rmtree(out, ignore_errors=True)
    work.rename(out)
    return manifest


def detector_view(directory: Path) -> dict[str, list[dict[str, Any]]]:
    """Read only detector-visible telemetry files; never opens ground_truth."""
    tel = Path(directory) / "telemetry"
    return {
        name: [
            json.loads(line)
            for line in (tel / f"{name}.jsonl").read_text().splitlines()
            if line.strip()
        ]
        for name in TELEMETRY_FILES
    }


def verify_corpus(directory: Path) -> list[str]:
    """Verify telemetry digests and episode schema without leaking labels."""
    base = Path(directory)
    manifest = json.loads((base / "ground_truth" / "episodes.json").read_text())
    problems: list[str] = []
    if manifest.get("generator_version") != GENERATOR_VERSION:
        problems.append("generator_version mismatch")
    for name in TELEMETRY_FILES:
        path = base / "telemetry" / f"{name}.jsonl"
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != manifest.get("telemetry_digests", {}).get(name):
            problems.append(f"{name}.jsonl digest differs")
    if len(manifest.get("episodes", [])) != manifest.get("episode_count"):
        problems.append("episode_count mismatch")
    return problems


def evaluation_labels(directory: Path) -> dict[str, Any]:
    """Read verified ground-truth manifest for evaluation only."""
    problems = verify_corpus(directory)
    if problems:
        raise ValueError("; ".join(problems))
    return json.loads((Path(directory) / "ground_truth" / "episodes.json").read_text())


def audit_detector_view(directory: Path) -> list[str]:
    """Check detector-visible telemetry for ground-truth vocabulary or secret leaks."""
    view = detector_view(directory)
    findings: list[str] = []
    for name, records in view.items():
        for rec in records:
            findings.extend(obs_redaction.audit({k: v for k, v in rec.items() if k != "timestamp"}))
            for k, v in rec.items():
                if isinstance(v, str) and FORBIDDEN_WORD_RE.search(v):
                    findings.append(f"{name}.{k}: forbidden ground-truth token")
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--scale", type=int, default=4)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    man = generate(seed=args.seed, out=args.out, scale=args.scale)
    print(json.dumps({"episode_count": man["episode_count"], "seed": man["seed"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
