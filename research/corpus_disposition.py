"""Assign every provenance group one scientific disposition (priority order, outcome-blind)."""

from __future__ import annotations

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
        if group in context.get("outcome_exposed", ()):
            return "reserved_outcome_exposed"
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


def _outcome_exposed(audit: Path | None) -> set[str]:
    if audit is None:
        return set()
    groups = json.loads(audit.read_text())["groups"]
    return {
        g for g, e in groups.items() if e["exposure_restrictions"]["exposure_class"] != "unexposed"
    }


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

    ``audit`` is the corpus technical audit; a reserved group whose exposure class is not
    ``unexposed`` cannot count as confirmatory capacity (D-02).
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
        "outcome_exposed": _outcome_exposed(audit),
    }
    siblings: dict[str, set[str]] = defaultdict(set)
    for group, entry in table.items():
        siblings[entry["cluster"]].add(group)
    out = {
        group: classify(group, table[group], ledger[group]["protocols"], context, siblings)
        for group in sorted(ledger)
    }
    return {"dispositions": out, "counts": dict(sorted(Counter(out.values()).items()))}
