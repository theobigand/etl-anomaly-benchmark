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
