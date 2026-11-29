"""Scripted nine-step incident investigation on the synthetic collection (#189).

``investigate`` runs the engineer's walkthrough of the issue on a seeded catalog and returns every
step with the output it came from, so a figure in the write-up is a value of this record and not a
typed number. ``render`` turns the record into Markdown. Nothing is fabricated: a step the synthetic
catalog cannot support says so (the catalog has logs only, and no data-quality modality), and the
fault is revealed in step 2 as the authorized scenario of the run while detection, grouping and
diagnosis read only the telemetry.

Steps: 1 run, 2 authorized fault, 3 symptoms, 4 detection, 5 logs, metrics and traces, 6 likely
component, 7 data-only against telemetry, 8 experiment review, 9 interpretation. Synthetic data
only; no benchmark view, no scientific result; outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

import aiops_feasibility as af
import incident_catalog as ic
import incident_correlation as icr
import leakage
import operational_baselines as ob
import operational_features as of
import root_cause as rc

CASE = "dependency_failure"
NOT_IN_CATALOG = "not in the synthetic catalog; the live stack covers them (OBSERVABILITY_E2E.md)"
LOOKBACK_NS = 600 * ic.SECOND


def investigate(seed: int = 2) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "catalog"
        manifest = ic.generate(seed, ic.KINDS * 2, out)
        events = ic.detector_view(out)
        labels = ic.evaluation_labels(out)
    units = leakage.units(labels, events)
    incident = next(r for r in labels["incidents"] if r["kind"] == CASE)
    mine = [e for e in events if of.run_key(e) in incident["runs"]]
    records = icr.group(events)
    record = next(r for r in records if set(r["runs"]) & set(incident["runs"]))
    diagnosis = rc.diagnose(record, events)
    rows = ob.rows_at(events, ob.decision_times(events))
    result = ob.evaluate(rows, ob.FailureCount().score(rows), units, threshold=0.0)
    diagnoses = [rc.diagnose(r, events) for r in records]
    feasibility = af.assess(events, labels, LOOKBACK_NS)
    return {
        "seed": seed,
        "telemetry_sha256": manifest["telemetry_sha256"],
        "run": {
            "events": len(events),
            "runs": len({of.run_key(e) for e in events}),
            "incidents_injected": len(labels["incidents"]),
        },
        "fault": {
            "scenario": incident["scenario_id"],
            "kind": incident["kind"],
            "runs": incident["runs"],
        },
        "symptoms": {
            "failed_events": sum(1 for e in mine if e["event"] in icr.FAILED),
            "event_counts": dict(sorted(Counter(e["event"] for e in mine).items())),
            "failure_classes": sorted({e["failure_class"] for e in mine if "failure_class" in e}),
        },
        "detection": {
            "rule": "failure count above 0",
            "detected": incident["scenario_id"] in result["detected"],
            "delay_ns": result["delay_ns"][incident["scenario_id"]],
            "collection_recall": result["recall"],
            "false_alerts": result["false_alerts"],
            "missed_kinds": sorted({u["kind"] for u in units if u["unit_id"] in result["missed"]}),
        },
        "telemetry": {
            "log_events": len(mine),
            "spans": NOT_IN_CATALOG,
            "metrics": NOT_IN_CATALOG,
        },
        "component": {
            "record": record["incident_id"],
            "basis": record["basis"],
            "status": diagnosis["status"],
            "component": diagnosis["component"],
            "top_cause": diagnosis["candidates"][0]["cause"],
            "top_score": diagnosis["candidates"][0]["score"],
        },
        "comparison": feasibility["modality_comparison"],
        "review": {
            "grouping": icr.score(records, labels),
            "diagnosis": rc.evaluate(diagnoses, records, labels),
        },
        "feasibility": feasibility,
    }


def _pct(value: float | None) -> str:
    return "not defined" if value is None else f"{value:.3f}"


def render(case: dict[str, Any]) -> str:
    fault, run, symptoms = case["fault"], case["run"], case["symptoms"]
    detection, component = case["detection"], case["component"]
    grouping, diag = case["review"]["grouping"], case["review"]["diagnosis"]
    feasibility = case["feasibility"]
    missed = ", ".join(detection["missed_kinds"]) or "none"
    lines = [
        f"# Investigation of a {fault['kind']} (seed {case['seed']})",
        "",
        f"Telemetry digest `{case['telemetry_sha256']}`. Synthetic scenarios only.",
        "",
        f"1. **Run.** {run['runs']} runs and {run['events']} events; "
        f"{run['incidents_injected']} faults injected.",
        f"2. **Authorized fault.** Scenario {fault['scenario']} ({fault['kind']}) on runs "
        f"{', '.join(fault['runs'])}. Detection, grouping and diagnosis read the telemetry only.",
        f"3. **Symptoms.** {symptoms['failed_events']} failed events on those runs; failure "
        f"classes {', '.join(symptoms['failure_classes'])}; events {symptoms['event_counts']}.",
        f"4. **Detection.** Rule: {detection['rule']}. Detected: {detection['detected']}, after "
        f"{detection['delay_ns']} ns. Over the collection recall "
        f"{_pct(detection['collection_recall'])}, {detection['false_alerts']} false alerts; "
        f"kinds it misses: {missed}.",
        f"5. **Logs, metrics, traces.** {case['telemetry']['log_events']} log events. Spans: "
        f"{case['telemetry']['spans']}. Metrics: {case['telemetry']['metrics']}.",
        f"6. **Likely component.** Record {component['record']} (grouping basis "
        f"{', '.join(component['basis'])}): component {component['component']}, top candidate "
        f"{component['top_cause']} (score {component['top_score']}), status {component['status']}.",
        f"7. **Data-only against telemetry.** {case['comparison']['verdict']}: "
        f"{case['comparison']['data_modality_events']} data-quality events in the catalog.",
        f"8. **Experiment review.** {grouping['predicted']} records for {grouping['injected']} "
        f"injected incidents; not found: {len(grouping['not_found'])}. Diagnosed "
        f"{diag['diagnosed']} of {diag['injected']} (coverage {_pct(diag['coverage_diagnosed'])}); "
        f"top-1 over diagnosed {_pct(diag['top1_diagnosed'])}, over all injected "
        f"{_pct(diag['top1_all_injected'])}.",
        "9. **Interpretation.** The diagnosis is a ranked candidate inferred from rules written "
        "from the generator's fault semantics, so a high score is a consistency check and not "
        f"evidence of skill; failure prediction is {feasibility['failure_prediction']['verdict']} "
        f"and deep models {feasibility['deep_models']['verdict'].replace('_', ' ')} on this "
        "collection. No claim is made about real operations.",
        "",
    ]
    return "\n".join(lines)
