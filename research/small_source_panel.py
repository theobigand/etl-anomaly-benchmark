"""Outcome-blind selection of the small-source extension panel (E4) from load-only probe rows.

A probe row carries only structure (status, protocol unit total); no label or outcome is read.
Each participation is either selected or blocked with one concrete reason.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from typing import Any

import protocol_engine as pe

PROFILE = "small_source"
CANDIDATE_DISPOSITIONS = frozenset(
    {
        "descriptive_profile_only",
        "excluded_with_evidence",
        "prior_evidence_exposed",
        "represented_by_cluster_sibling",
    }
)


def select(
    rows: Iterable[Mapping[str, Any]],
    dispositions: Mapping[str, str],
    clusters: Mapping[str, str],
    reserved_clusters: Iterable[str],
) -> dict[str, Any]:
    """Split probe rows into selected participations and blocked ones (with reasons).

    Within a cluster and protocol only the participation with the most units is selected (the
    cluster is the unit of inference); a group represented by an evaluated sibling is kept as
    descriptive within-cluster evidence and never enters cluster-level inference.
    """
    reserved = frozenset(reserved_clusters)
    blocked: list[dict[str, Any]] = []
    eligible: list[dict[str, Any]] = []
    for row in rows:
        group, protocol = row["group"], row["protocol"]
        entry = {"group": group, "protocol": protocol, "category": row.get("category")}
        disposition = dispositions.get(group)
        if disposition not in CANDIDATE_DISPOSITIONS:
            blocked.append({**entry, "reason": f"not_a_candidate: disposition {disposition}"})
        elif clusters[group] in reserved:
            blocked.append(
                {**entry, "reason": "reserved_cluster: confirmatory reserve is untouched"}
            )
        elif row["status"] != "ok":
            blocked.append({**entry, "reason": f"load_failed: {row.get('error', 'unknown')}"})
        elif not pe.meets_floor(protocol, row["total"], PROFILE):
            test = pe.plan_partitions(protocol, row["total"], profile=PROFILE)["test"]
            need = pe.PROFILES[PROFILE].min_test_units
            blocked.append(
                {**entry, "reason": f"below_small_source_floor: {test} test units, need {need}"}
            )
        else:
            eligible.append(
                {
                    **entry,
                    "total": row["total"],
                    "test_units": pe.plan_partitions(protocol, row["total"], profile=PROFILE)[
                        "test"
                    ],
                    "disposition": disposition,
                    "cluster": clusters[group],
                }
            )
    best: dict[tuple[str, str], dict[str, Any]] = {}
    for item in sorted(eligible, key=lambda r: (-r["total"], r["group"])):
        best.setdefault((item["cluster"], item["protocol"]), item)
    selected = []
    for item in eligible:
        if best[(item["cluster"], item["protocol"])] is not item:
            blocked.append(
                {
                    "group": item["group"],
                    "protocol": item["protocol"],
                    "category": item["category"],
                    "reason": "represented_in_cluster: a larger group of this cluster is selected",
                }
            )
            continue
        sibling = item["disposition"] == "represented_by_cluster_sibling"
        selected.append({**item, "inference": "descriptive_only" if sibling else "cluster_level"})
    selected.sort(key=lambda r: (r["protocol"], r["group"]))
    by_protocol: dict[str, int] = defaultdict(int)
    for item in selected:
        by_protocol[item["protocol"]] += 1
    return {"selected": selected, "blocked": blocked, "by_protocol": dict(by_protocol)}
