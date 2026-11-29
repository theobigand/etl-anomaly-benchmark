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


TASK_FEATURE_ALLOWLISTS: dict[str, tuple[str, ...]] = {
    "data_only": ("data_quality",),
    "logs_only": ("logs_structured", "logs_text"),
    "metrics_traces": ("metrics", "traces"),
    "all_telemetry": ("logs_structured", "logs_text", "metrics", "traces"),
    "hybrid": ("data_quality", "logs_structured", "logs_text", "metrics", "traces"),
    "pre_incident_prediction": ("pre_onset",),
}
FORBIDDEN_FEATURE_KEYS = frozenset(
    {"fault_kind", "fault_domain", "is_incident", "episode_category", "ground_truth"}
)


def audit_corpus_and_features(
    corpus_dir: Any,
    feature_rows: Sequence[Mapping[str, Any]],
    *,
    preprocessing_fit_splits: set[str] | None = None,
) -> list[str]:
    """Audit all 8 named leakage classes (#177): ground_truth, run_name, path, duplicate,
    window, related_source, repeated_realization, and preprocessing."""
    import operational_corpus as oc

    findings: list[str] = []
    # 1. ground_truth
    for row in feature_rows:
        leaked_keys = FORBIDDEN_FEATURE_KEYS & set(row)
        if leaked_keys:
            findings.append(f"ground_truth: forbidden keys {sorted(leaked_keys)}")
            break

    # 2. run_name
    for row in feature_rows:
        for rid in row.get("run_ids", ()):
            low = str(rid).lower()
            if any(w in low for w in oc.FORBIDDEN_TELEMETRY_WORDS):
                findings.append(f"run_name: fault label leaked in run_id {rid!r}")
                break

    # 3. path
    for row in feature_rows:
        src = str(row.get("source_path", ""))
        low_src = src.lower()
        if any(w in low_src for w in oc.FORBIDDEN_TELEMETRY_WORDS) or any(
            seg in src.split("/") for seg in ("train", "val", "test")
        ):
            findings.append(f"path: split or label encoded in path {src!r}")
            break

    # 4. duplicate payload across splits
    digests_by_split: dict[str, set[str]] = {}
    for row in feature_rows:
        digests_by_split.setdefault(str(row["split"]), set()).add(str(row["payload_digest"]))
    splits = sorted(digests_by_split)
    for i, a in enumerate(splits):
        for b in splits[i + 1 :]:
            if digests_by_split[a] & digests_by_split[b]:
                findings.append(f"duplicate: identical payload_digest across {a} and {b}")

    # 5. window (post-decision availability)
    for row in feature_rows:
        if row["available_at_ns"] > row["decision_ns"]:
            findings.append(f"window: episode {row['episode_id']} uses post-decision data")
            break

    # 6. related_source (shared incident_group across splits)
    groups_by_split: dict[str, set[str]] = {}
    for row in feature_rows:
        groups_by_split.setdefault(str(row["split"]), set()).add(str(row["incident_group"]))
    for i, a in enumerate(splits):
        for b in splits[i + 1 :]:
            if groups_by_split[a] & groups_by_split[b]:
                findings.append(f"related_source: incident_group shared across {a} and {b}")

    # 7. repeated_realization (unseen test template appearing in train)
    train_templates = {str(r["template_group"]) for r in feature_rows if r["split"] == "train"}
    for row in feature_rows:
        if (
            row["split"] == "test"
            and row.get("unseen_template")
            and str(row["template_group"]) in train_templates
        ):
            findings.append("repeated_realization: unseen test template_group found in train")
            break

    # 8. preprocessing fit split contamination
    if preprocessing_fit_splits and (set(preprocessing_fit_splits) - {"train"}):
        findings.append(
            f"preprocessing: fitted on non-train splits {sorted(preprocessing_fit_splits)}"
        )

    return findings
