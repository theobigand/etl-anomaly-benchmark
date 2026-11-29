"""Group failure events into incident records and score the grouping against the manifest (#181).

Read-only: it reads the events a detector may read (``incident_catalog.detector_view``) and writes
nothing. Grouping rules, applied in order and recorded on each incident as ``basis``:

1. **retry**: every failed attempt and failed stage of one run is one failure episode of that run,
   however many log lines and attempts it has, and whether or not the run later recovered.
2. **dependency**: an episode whose failed stage names an upstream run (``upstream``) joins the
   upstream run's incident; a downstream effect is not a second incident.
3. **component**: episodes of different runs with the same failure class and the same failing stage,
   each starting within ``gap_s`` of the previous one, join (an outage over several runs). Failure
   class and stage must both match: closeness alone never merges two failures. This rule is only
   circumstantial evidence, so the incident is marked ``ambiguous``.

An incident has a stable identifier derived from its sorted runs and first event time, so
reprocessing the same evidence gives the same records, and the evidence references (run, time,
event) that justify it. A run that never failed is not an incident: a slow run needs a duration
detector (#178), which is not this module. ``score`` compares the records with the manifest: how
many injected incidents each record touches (purity), how many records each injected incident is
split over (fragmentation) and the counts, never raw event volume. No automatic suppression or
remediation. Synthetic operational data only; outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from typing import Any

import operational_features as of

SECOND = of.SECOND
FAILED = ("run.failed", "stage.failed")


def episodes(events: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """One failure episode per run that has any failed event."""
    found: dict[str, dict[str, Any]] = {}
    for event in sorted(events, key=lambda e: (e["timestamp"], e["event"])):
        key = of.run_key(event)
        if not key or event["event"] not in FAILED:
            continue
        episode = found.setdefault(
            key,
            {
                "run": key,
                "first_ns": event["timestamp"],
                "last_ns": event["timestamp"],
                "failure_class": event.get("failure_class"),
                "stage": None,
                "upstream": None,
                "evidence": [],
            },
        )
        episode["last_ns"] = event["timestamp"]
        episode["evidence"].append((key, event["timestamp"], event["event"]))
        if event["event"] == "stage.failed":
            episode["stage"] = episode["stage"] or event.get("stage")
            episode["upstream"] = episode["upstream"] or event.get("upstream")
    outcome = {}
    for event in sorted(events, key=lambda e: (e["timestamp"], e["event"])):
        if of.run_key(event) and event["event"] in ("run.completed", "run.failed"):
            outcome[of.run_key(event)] = event["event"]
    for key, episode in found.items():
        episode["recovered"] = outcome.get(key) == "run.completed"
    return found


def group(events: Sequence[Mapping[str, Any]], gap_s: float = 30.0) -> list[dict[str, Any]]:
    """Incident records from the failure episodes of ``events``."""
    found = episodes(events)
    parent = {run: run for run in found}

    def root(run: str) -> str:
        while parent[run] != run:
            run = parent[run]
        return run

    basis: dict[str, set[str]] = {run: {"retry"} for run in found}

    def join(a: str, b: str, reason: str) -> None:
        ra, rb = root(a), root(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
        basis[min(ra, rb)] |= basis[max(ra, rb)] | {reason}

    for run, episode in found.items():
        if episode["upstream"] in found:
            join(run, episode["upstream"], "dependency")
    ordered = sorted(found.values(), key=lambda e: (e["first_ns"], e["run"]))
    last: dict[tuple, Mapping[str, Any]] = {}
    for episode in ordered:
        signature = (episode["failure_class"], episode["stage"])
        before = last.get(signature)
        if (
            before
            and episode["stage"]
            and episode["first_ns"] - before["last_ns"] <= gap_s * SECOND
            and root(before["run"]) != root(episode["run"])
        ):
            join(before["run"], episode["run"], "component")
        last[signature] = episode
    members: dict[str, list[dict]] = {}
    for run, episode in found.items():
        members.setdefault(root(run), []).append(episode)
    incidents = []
    for top, eps in members.items():
        runs = sorted(e["run"] for e in eps)
        first = min(e["first_ns"] for e in eps)
        reasons = sorted(basis[top] | basis[root(top)])
        incidents.append(
            {
                "incident_id": "i" + hashlib.sha256(f"{runs}|{first}".encode()).hexdigest()[:12],
                "runs": runs,
                "first_ns": first,
                "last_ns": max(e["last_ns"] for e in eps),
                "failure_class": sorted({e["failure_class"] for e in eps if e["failure_class"]}),
                "components": sorted({e["stage"] for e in eps if e["stage"]}),
                "recovered": all(e["recovered"] for e in eps),
                "basis": reasons,
                "ambiguous": "component" in reasons,
                "evidence": sorted(ref for e in eps for ref in e["evidence"]),
            }
        )
    return sorted(incidents, key=lambda i: (i["first_ns"], i["incident_id"]))


def score(incidents: Sequence[Mapping[str, Any]], manifest: Mapping[str, Any]) -> dict[str, Any]:
    """Grouping quality against the manifest: counts, purity and fragmentation per incident."""
    truth = {r["scenario_id"]: set(r["runs"]) for r in manifest["incidents"]}
    owner = {run: sid for sid, runs in truth.items() for run in runs}
    mixed, unknown, covered = [], [], {}
    for record in incidents:
        sids = {owner[r] for r in record["runs"] if r in owner}
        if len(sids) > 1:
            mixed.append(record["incident_id"])
        if not sids:
            unknown.append(record["incident_id"])
        for sid in sids:
            covered.setdefault(sid, []).append(record["incident_id"])
    return {
        "injected": len(truth),
        "predicted": len(incidents),
        "found": sorted(covered),
        "not_found": sorted(set(truth) - set(covered)),
        "merged_incidents": sorted(mixed),
        "unmatched_records": sorted(unknown),
        "split_incidents": sorted(s for s, ids in covered.items() if len(ids) > 1),
        "pure": not mixed and not unknown,
    }
