"""Leakage-prevention splits and audit for operational evaluation (#177).

A unit is an injected incident (``incident_catalog`` manifest record) or a background run. Splits
are made over units, never over log lines, so every event of one incident lands on one side:
``chronological`` trains on units that ended before a cut and tests on units that start after the
cut plus an embargo (units that straddle the cut or fall in the embargo are dropped and reported),
and ``scenario_held_out`` tests on the fault kinds it is given and trains on the others.

``audit`` checks a split and returns every finding: a unit or a run on both sides, a test unit that
does not start after every training unit ended (chronological), a held-out kind that also appears in
training, an empty side, and a unit that is in neither side and not reported as dropped. A random
split of events fails it, and the tests include that deliberately leaky split. Operational
telemetry only; no benchmark view; outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import operational_features as of

Unit = Mapping[str, Any]
BACKGROUND = "normal"


def units(manifest: Mapping[str, Any], events: Sequence[Mapping[str, Any]]) -> list[dict]:
    """Incidents from the manifest plus every run no incident touches, as background units."""
    result = [
        {
            "unit_id": r["scenario_id"],
            "kind": r["kind"],
            "runs": list(r["runs"]),
            "start_ns": r["start_ns"],
            "end_ns": r["end_ns"],
        }
        for r in manifest["incidents"]
    ]
    claimed = {run for u in result for run in u["runs"]}
    spans: dict[str, list[int]] = {}
    for event in events:
        key = of.run_key(event)
        if key and key not in claimed:
            spans.setdefault(key, []).append(event["timestamp"])
    for key, stamps in sorted(spans.items()):
        result.append(
            {
                "unit_id": key,
                "kind": BACKGROUND,
                "runs": [key],
                "start_ns": min(stamps),
                "end_ns": max(stamps),
            }
        )
    return sorted(result, key=lambda u: (u["start_ns"], u["unit_id"]))


def chronological(all_units: Sequence[Unit], cut_ns: int, embargo_ns: int = 0) -> dict[str, Any]:
    train = [u for u in all_units if u["end_ns"] <= cut_ns]
    test = [u for u in all_units if u["start_ns"] > cut_ns + embargo_ns]
    kept = {u["unit_id"] for u in train + test}
    dropped = [u["unit_id"] for u in all_units if u["unit_id"] not in kept]
    return {"scheme": "chronological", "train": train, "test": test, "dropped": dropped}


def scenario_held_out(all_units: Sequence[Unit], held_out: Sequence[str]) -> dict[str, Any]:
    held = set(held_out)
    train = [u for u in all_units if u["kind"] not in held]
    test = [u for u in all_units if u["kind"] in held]
    return {
        "scheme": "scenario_held_out",
        "held_out": sorted(held),
        "train": train,
        "test": test,
        "dropped": [],
    }


def audit(split: Mapping[str, Any], all_units: Sequence[Unit]) -> list[str]:
    """Every way the split lets test information reach training; none means clean."""
    train, test = split["train"], split["test"]
    findings = []
    if not train or not test:
        findings.append("a side of the split is empty")
    both = {u["unit_id"] for u in train} & {u["unit_id"] for u in test}
    findings += [f"unit {unit} is on both sides" for unit in sorted(both)]
    shared = {r for u in train for r in u["runs"]} & {r for u in test for r in u["runs"]}
    findings += [f"run {run} is on both sides" for run in sorted(shared)]
    placed = {u["unit_id"] for u in train + test} | set(split.get("dropped", []))
    findings += [
        f"unit {u['unit_id']} is in no side and not reported dropped"
        for u in all_units
        if u["unit_id"] not in placed
    ]
    late = train and test and max(u["end_ns"] for u in train) >= min(u["start_ns"] for u in test)
    if split["scheme"] == "chronological" and late:
        findings.append("a test unit does not start after every training unit ended")
    if split["scheme"] == "scenario_held_out":
        leaked = {u["kind"] for u in train} & set(split["held_out"])
        findings += [f"held-out kind {kind} appears in training" for kind in sorted(leaked)]
        if any(u["kind"] not in split["held_out"] for u in test):
            findings.append("a test unit is not of a held-out kind")
    return findings


def event_split(events: Sequence[Mapping[str, Any]], fraction: float, seed: int) -> dict:
    """The forbidden split (events assigned at random), kept to show the audit catches it."""
    import numpy as np

    rng = np.random.default_rng(seed)
    side = rng.random(len(events)) < fraction

    def runs(keep: bool) -> list[dict]:
        names = {of.run_key(e) for e, s in zip(events, side, strict=True) if s == keep}
        return [
            {"unit_id": r, "kind": BACKGROUND, "runs": [r], "start_ns": 0, "end_ns": 0}
            for r in sorted(n for n in names if n)
        ]

    return {"scheme": "random_events", "train": runs(True), "test": runs(False), "dropped": []}
