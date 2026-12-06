"""Assign every provenance group one scientific disposition (priority order, outcome-blind)."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

STRUCTURAL = {"P-SEQ", "P-REL", "P-NEST"}


def classify(
    group: str,
    entry: dict[str, Any],
    protocols: list[str],
    context: dict[str, Any],
    siblings: dict[str, set[str]],
) -> str:
    """One disposition per group; the first matching rule wins."""
    cluster = entry["cluster"]
    if group in context["pilot"]:
        return "pilot_evidence"
    if group in context["exploratory"]:
        return "exploratory_evaluation_e1"
    extensions = context.get("extensions", {})
    for label, groups in extensions.items():
        if group in groups:
            return label
    if cluster in context["reserved_clusters"]:
        members = siblings.get(cluster, set()) | {group}
        evaluated = context["pilot"] | context["exploratory"] | set().union(*extensions.values())
        if (
            cluster in context.get("exposed_clusters", ())
            or members & context.get("outcome_exposed", set())
            or members & evaluated
        ):
            return "reserved_outcome_exposed"
        if members & context.get("exposure_unknown", set()):
            return "reserved_exposure_unknown"
        return "reserved_holdout"
    if entry["exposed"]:
        return "prior_evidence_exposed"
    selected = context["pilot"] | context["exploratory"] | set().union(*extensions.values())
    if siblings.get(cluster, set()) & selected:
        return "represented_by_cluster_sibling"
    if group in context["floor_failed_load"]:
        return "excluded_with_evidence"
    if not entry["floor"]:
        return "descriptive_profile_only"
    if group in context["eligible"]:
        if set(protocols) <= STRUCTURAL:
            return "planned_exploratory_structural"
        return "pending_selection"
    return "pending_executor_probe"


def _exposure_classes(audit: Path | None, groups: set[str]) -> tuple[set[str], set[str]]:
    """(outcome-exposed groups, groups whose exposure is unknown).

    Fail closed: without an audit, or for a group the audit does not describe or whose class is
    absent or not a string, exposure is unknown and the group cannot count as confirmatory capacity.
    """
    described = json.loads(audit.read_text())["groups"] if audit is not None else {}
    exposed: set[str] = set()
    unknown: set[str] = set()
    for group in groups:
        restrictions = described.get(group, {}).get("exposure_restrictions")
        label = restrictions.get("exposure_class") if isinstance(restrictions, dict) else None
        if not isinstance(label, str) or not label:
            unknown.add(group)
        elif label != "unexposed":
            exposed.add(group)
    return exposed, unknown


def build(
    evidence: Path,
    pilot: Path,
    e1: Path,
    reserved: Path,
    loadpool: Path,
    extensions: dict[str, tuple[Path, Path | None]] | None = None,
    audit: Path | None = None,
) -> dict[str, Any]:
    """``extensions`` maps a disposition label to the (panel, reserved holdout) of a later study;
    the reserved holdout is None when the study set none aside.

    ``audit`` is the corpus technical audit. A reserved group is confirmatory capacity only if no
    group of its cluster is evaluated, flagged as exposed in the ledger or outcome-exposed in the
    audit (D-02), and the audit describes every group of the cluster; otherwise it is
    ``reserved_outcome_exposed`` or, when the audit is absent or silent,
    ``reserved_exposure_unknown``.
    """
    ledger = json.loads((evidence / "utilization_ledger.json").read_text())["groups"]
    table = json.loads((evidence / "unit_pilot_panel.json").read_text())["table"]
    rows = json.loads(loadpool.read_text())
    eligible = {r["group"] for r in rows if r["status"] == "ok" and r["test_units"] >= 1000}
    probed = {r["group"] for r in rows}
    technical = set(json.loads(pilot.read_text())["technical_exclusions"])
    structural = {g for g, e in table.items() if e["cluster"] in technical}
    failed = (probed - eligible) | structural
    later = extensions or {}
    exposed_groups, unknown_groups = _exposure_classes(audit, set(ledger) | set(table))
    context = {
        "pilot": set(json.loads(pilot.read_text())["groups"]),
        "exploratory": set(json.loads(e1.read_text())["groups"]),
        "extensions": {
            label: set(json.loads(panel.read_text())["groups"])
            for label, (panel, _held) in later.items()
        },
        "reserved_clusters": set(json.loads(reserved.read_text())["clusters"]).union(
            *(
                set(json.loads(held.read_text())["clusters"])
                for _panel, held in later.values()
                if held is not None
            )
        ),
        "eligible": eligible,
        "floor_failed_load": failed,
        "outcome_exposed": exposed_groups,
        "exposure_unknown": unknown_groups,
        "exposed_clusters": {e["cluster"] for e in table.values() if e["exposed"]},
    }
    siblings: dict[str, set[str]] = defaultdict(set)
    for group, entry in table.items():
        siblings[entry["cluster"]].add(group)
    out = {
        group: classify(group, table[group], ledger[group]["protocols"], context, siblings)
        for group in sorted(ledger)
    }
    return {"dispositions": out, "counts": dict(sorted(Counter(out.values()).items()))}


RESERVED = {"reserved_holdout", "reserved_exposure_unknown"}


def with_extension(previous: dict[str, str], evaluated: set[str], label: str) -> dict[str, Any]:
    """Relabel the groups an exploratory study evaluated; every other disposition is kept.

    The confirmatory reserve is never relabelled: a reserved group in ``evaluated`` is an error.
    """
    for group in sorted(evaluated):
        if group not in previous:
            raise ValueError(f"unknown group: {group}")
        if previous[group] in RESERVED:
            raise ValueError(f"reserved group evaluated: {group}")
    out = {g: (label if g in evaluated else d) for g, d in previous.items()}
    return {"dispositions": out, "counts": dict(sorted(Counter(out.values()).items()))}


def main(argv: list[str] | None = None) -> int:
    from utilization_audit import completed_groups

    parser = argparse.ArgumentParser(description="Relabel the groups a later study evaluated")
    parser.add_argument("--previous", type=Path, required=True)
    parser.add_argument("--attempts", type=Path, required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    previous = json.loads(args.previous.read_text())["dispositions"]
    runs = completed_groups(args.attempts)
    evaluated = {g for g, cell in runs.items() if cell["completed"]}
    result = with_extension(previous, evaluated, args.label)
    args.output.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
