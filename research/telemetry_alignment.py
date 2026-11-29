"""Align logs, traces and metrics into one multimodal run dataset (#174).

``align`` takes the log events, the spans and the metric samples of a window (each with the time
the source says it happened) and builds one row per run. It handles, and records, the faults of
real telemetry:

* **Duplicates**: an event or span exported twice is one (identical content and time).
* **Out of order**: rows are ordered by corrected event time, not by arrival.
* **Clock skew**: a per-source offset, estimated from events both sources saw
  (``estimate_skew``, the median difference) or given, is subtracted from that source's times.
* **Delay**: an item that arrived more than ``max_delay_ns`` after its event time is *late*. It is
  kept in ``late`` and excluded from the row, because a decision made at that time could not have
  seen it; nothing is silently used.
* **Missing modalities**: a run with no spans has ``span_count`` None, not 0, and
  ``modalities`` says which of logs, traces and metrics were available. Missing telemetry is never
  a normal zero.

The manifest holds the configuration, the counts of each fault found and the SHA-256 of the aligned
rows, so the same inputs and configuration reproduce the same digest. Operational telemetry only;
no benchmark view; outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any

import operational_features as of

MODALITIES = ("logs", "traces", "metrics")


def _key(item: Mapping[str, Any]) -> str:
    return json.dumps(item, sort_keys=True, default=str)


def deduplicate(items: Sequence[Mapping[str, Any]]) -> tuple[list[Mapping[str, Any]], int]:
    seen, kept = set(), []
    for item in items:
        key = _key(item)
        if key not in seen:
            seen.add(key)
            kept.append(item)
    return kept, len(items) - len(kept)


def estimate_skew(pairs: Sequence[tuple[int, int]]) -> int:
    """Median of ``other - reference`` over paired timestamps of the same event."""
    if not pairs:
        raise ValueError("no paired event to estimate the clock skew from")
    diffs = sorted(b - a for a, b in pairs)
    return diffs[len(diffs) // 2]


def align(
    logs: Sequence[Mapping[str, Any]],
    spans: Sequence[Mapping[str, Any]],
    samples: Sequence[Mapping[str, Any]],
    *,
    skew_ns: Mapping[str, int] | None = None,
    max_delay_ns: int | None = None,
) -> dict[str, Any]:
    """Rows per run, late items and the manifest; ``arrival_ns`` on an item is optional."""
    skew = {"logs": 0, "traces": 0, "metrics": 0, **(skew_ns or {})}
    counts = {"duplicates": {}, "late": {}, "out_of_order": {}}
    late: list[dict[str, Any]] = []
    clean: dict[str, list[dict[str, Any]]] = {}
    for name, items, field in (
        ("logs", logs, "timestamp"),
        ("traces", spans, "timestamp"),
        ("metrics", samples, "ts_ns"),
    ):
        items, dropped = deduplicate(items)
        counts["duplicates"][name] = dropped
        counts["out_of_order"][name] = sum(
            1 for a, b in zip(items, items[1:], strict=False) if b[field] < a[field]
        )
        kept = []
        for item in items:
            corrected = {**item, field: item[field] - skew[name]}
            if "end" in corrected:
                corrected["end"] -= skew[name]  # a span moves as a whole
            arrival = item.get("arrival_ns")
            if (
                max_delay_ns is not None
                and arrival is not None
                and arrival - item[field] > max_delay_ns
            ):
                late.append({"modality": name, **corrected})
            else:
                kept.append(corrected)
        counts["late"][name] = sum(1 for x in late if x["modality"] == name)
        clean[name] = sorted(kept, key=lambda x: (x[field], _key(x)))
    rows = _rows(clean)
    manifest = {
        "config": {"skew_ns": skew, "max_delay_ns": max_delay_ns},
        "faults": counts,
        "runs": len(rows),
        "rows_sha256": hashlib.sha256(
            json.dumps(rows, sort_keys=True, default=str).encode()
        ).hexdigest(),
    }
    return {"rows": rows, "late": late, "manifest": manifest}


def _rows(clean: Mapping[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    by_run: dict[str, dict[str, Any]] = {}
    trace_run: dict[str, str] = {}
    for event in clean["logs"]:
        run = of.run_key(event)
        if not run:
            continue
        row = by_run.setdefault(run, {"run_key": run, "events": [], "traces": set()})
        row["events"].append(event)
        if event.get("trace_id"):
            row["traces"].add(event["trace_id"])
            trace_run[event["trace_id"]] = run
    result = []
    for run, row in sorted(by_run.items()):
        spans = [s for s in clean["traces"] if trace_run.get(s["trace_id"]) == run]
        out = {
            "run_key": run,
            "first_ns": row["events"][0]["timestamp"],
            "last_ns": row["events"][-1]["timestamp"],
            "log_events": len(row["events"]),
            "span_count": len(spans) if spans else None,
            "span_total_ns": sum(s["end"] - s["timestamp"] for s in spans) if spans else None,
            "metric_samples": None,
            "modalities": {"logs": True, "traces": bool(spans), "metrics": False},
        }
        window = [m for m in clean["metrics"] if out["first_ns"] <= m["ts_ns"] <= out["last_ns"]]
        if window:
            out["metric_samples"] = len(window)
            out["modalities"]["metrics"] = True
        result.append(out)
    return result
