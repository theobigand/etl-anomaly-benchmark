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
