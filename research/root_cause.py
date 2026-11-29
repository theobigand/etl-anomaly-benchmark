"""Candidate causes for an incident, with evidence and abstention, and their evaluation (#182).

``diagnose`` reads an incident record (``incident_correlation.group``) and the events it came
from, never the manifest, and returns every cause in ``CAUSES`` ranked by a transparent rule score
in [0, 1], the component of the earliest failure, and a status: ``diagnosed`` when the best
candidate scores at least ``MIN_SCORE`` and leads the second by at least ``MARGIN`` (a ranked
candidate inferred from observed evidence, never a confirmed cause or a causal claim), and
``insufficient_evidence`` otherwise, with the ranking still returned.

Each candidate carries the evidence references (run, time, event) of the incident; a diagnosis
citing evidence that is not among the incident's evidence is *unsupported*. The rules are written
from what each fault does to the telemetry, so on the synthetic catalog they check consistency and
say nothing about real operations or faults they do not model.

``evaluate`` compares diagnoses with the manifest, which only this function sees: top-1, top-k and
mean reciprocal rank of the injected cause, the component, the share of unsupported diagnoses and
the coverage (incidents with a record, and records diagnosed rather than abstained). Accuracy over
diagnosed records is always reported next to coverage, and an incident without a record or an
abstention is a miss, never dropped. The unit is the injected incident; the several events of one
incident are one case. Operational synthetic data only; outside the scientific fingerprint
(ADR-0001).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import incident_catalog as ic
import operational_features as of

CAUSES = tuple(k for k in ic.KINDS if k != "delay")
MIN_SCORE = 0.5
MARGIN = 0.1
STORM_ATTEMPTS = 4


def _facts(incident: Mapping[str, Any], events: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    runs = set(incident["runs"])
    mine = [e for e in events if of.run_key(e) in runs]
    failed = [e for e in mine if e["event"] == "run.failed"]
    stages = sorted(
        (e for e in mine if e["event"] == "stage.failed"),
        key=lambda e: (e["timestamp"], e["dag_run_id"]),
    )
    per_run = [sum(1 for e in failed if of.run_key(e) == r) for r in runs]
    return {
        "attempts": max(per_run, default=0),
        "runs": len(runs),
        "transient": bool(failed) and all(e.get("transient") is True for e in failed),
        "delay": any("delay_s" in e for e in stages),
        "processing": any(e.get("failure_class") == "processing" for e in failed),
        "component": stages[0].get("stage") if stages else None,
    }


def _scores(facts: Mapping[str, Any], incident: Mapping[str, Any]) -> dict[str, tuple[float, str]]:
    basis, recovered = set(incident["basis"]), incident["recovered"]
    single = facts["runs"] == 1
    return {
        "dependency_failure": (
            0.9 if "dependency" in basis else 0.0,
            "a failed stage names its upstream run",
        ),
        "retry_storm": (
            0.9 if facts["attempts"] >= STORM_ATTEMPTS else 0.0,
            "many failed attempts of one run",
        ),
        "unavailability": (
            (0.8 if not single and "dependency" not in basis else 0.0),
            "several runs failed in the same stage with the same class",
        ),
        "timeout": (
            0.8
            if single and recovered and facts["delay"] and facts["attempts"] < STORM_ATTEMPTS
            else 0.0,
            "a slow transient failure followed by a recovery",
        ),
        "resource_pressure": (
            0.7
            if single
            and not recovered
            and facts["transient"]
            and facts["delay"]
            and facts["attempts"] < STORM_ATTEMPTS
            else 0.0,
            "a slow transient failure with no recovery",
        ),
        "failure": (
            0.8
            if single and facts["processing"] and not facts["transient"] and not recovered
            else 0.0,
            "one permanent processing failure",
        ),
    }


def diagnose(incident: Mapping[str, Any], events: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    facts = _facts(incident, events)
    ranked = sorted(
        ((cause, score, why) for cause, (score, why) in _scores(facts, incident).items()),
        key=lambda c: (-c[1], c[0]),
    )
    best, second = ranked[0][1], ranked[1][1]
    status = (
        "diagnosed" if best >= MIN_SCORE and best - second >= MARGIN else "insufficient_evidence"
    )
    evidence = [list(ref) for ref in incident["evidence"]]
    return {
        "incident_id": incident["incident_id"],
        "status": status,
        "component": facts["component"],
        "candidates": [
            {"cause": c, "score": s, "rule": w, "evidence": evidence if s > 0 else []}
            for c, s, w in ranked
        ],
    }


def evaluate(
    diagnoses: Sequence[Mapping[str, Any]],
    incidents: Sequence[Mapping[str, Any]],
    manifest: Mapping[str, Any],
    k: int = 3,
) -> dict[str, Any]:
    """Diagnosis quality over the injected incidents; ``manifest`` is read only here."""
    by_id = {i["incident_id"]: i for i in incidents}
    truth = {r["scenario_id"]: r for r in manifest["incidents"]}
    owner = {run: sid for sid, r in truth.items() for run in r["runs"]}
    cases: dict[str, Mapping[str, Any]] = {}
    for diagnosis in diagnoses:
        sids = {owner[r] for r in by_id[diagnosis["incident_id"]]["runs"] if r in owner}
        if len(sids) == 1:
            cases.setdefault(next(iter(sids)), diagnosis)
    diagnosed = {s: d for s, d in cases.items() if d["status"] == "diagnosed"}

    def rank(sid: str, d: Mapping[str, Any]) -> int | None:
        order = [c["cause"] for c in d["candidates"]]
        return order.index(truth[sid]["kind"]) + 1 if truth[sid]["kind"] in order else None

    ranks = {s: rank(s, d) for s, d in diagnosed.items()}
    hit = [s for s, r in ranks.items() if r == 1]
    cited = {tuple(ref) for i in incidents for ref in i["evidence"]}
    unsupported = [
        s
        for s, d in diagnosed.items()
        if not d["candidates"][0]["evidence"]
        or any(tuple(ref) not in cited for ref in d["candidates"][0]["evidence"])
    ]
    return {
        "injected": len(truth),
        "with_record": len(cases),
        "diagnosed": len(diagnosed),
        "abstained": sorted(set(cases) - set(diagnosed)),
        "no_record": sorted(set(truth) - set(cases)),
        "top1_diagnosed": len(hit) / len(diagnosed) if diagnosed else None,
        "topk_diagnosed": (
            sum(1 for r in ranks.values() if r is not None and r <= k) / len(diagnosed)
            if diagnosed
            else None
        ),
        "mrr_diagnosed": (
            sum(1 / r for r in ranks.values() if r) / len(diagnosed) if diagnosed else None
        ),
        "top1_all_injected": len(hit) / len(truth) if truth else None,
        "component_diagnosed": (
            sum(1 for s, d in diagnosed.items() if d["component"] == truth[s]["component"])
            / len(diagnosed)
            if diagnosed
            else None
        ),
        "unsupported_rate": len(unsupported) / len(diagnosed) if diagnosed else None,
        "coverage_record": len(cases) / len(truth) if truth else None,
        "coverage_diagnosed": len(diagnosed) / len(truth) if truth else None,
        "k": k,
    }
