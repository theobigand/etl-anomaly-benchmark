"""Corpus-wide 235-group technical audit and scientific allocation strategy (#258).

Joins committed registry v2 evidence artifacts into one authoritative audit covering every
acquired provenance group (all 235 groups, 231 clusters, 246 category participations) and
assigns each group an explicit prospective scientific role without touching raw cell values,
fitting any detector, injecting faults, or weakening the active scientific freeze.

Outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pilot_panel_design as ppd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "verification" / "evidence" / "dataset_registry_v2"
DEFAULT_JSON = EVIDENCE / "corpus_technical_audit.json"
DEFAULT_MD = ROOT / "verification" / "corpus_technical_audit.md"

PROTOCOL_MODALITY = {
    "P-TAB": "tabular",
    "P-TS": "time_series",
    "P-SEQ": "event_sequence",
    "P-REL": "relational_tables",
    "P-NEST": "nested_documents",
}
TECHNICAL_CELL_STATUSES = frozenset(
    {"supported_existing_adapter", "adapter_implemented_pending_approval"}
)


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text())


def _dry_by_group(dry_run: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    return dict(dry_run.get("groups", {}))


def _facts_by_group(
    readiness_facts: dict[str, Any], readiness: dict[str, Any]
) -> dict[str, list[dict[str, Any]]]:
    stratum = {d["id"]: d["stratum"] for d in readiness.get("datasets", [])}
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for fact_id, fact in readiness_facts.get("facts", {}).items():
        group = fact.get("independent_group")
        if group:
            grouped[group].append({"id": fact_id, "category": stratum.get(fact_id, ""), **fact})
    return dict(grouped)


def _detectors_by_protocol(applicability: dict[str, Any]) -> dict[str, list[str]]:
    by_proto: dict[str, list[str]] = defaultdict(list)
    for cell in applicability.get("matrix", []):
        if cell.get("status") in TECHNICAL_CELL_STATUSES:
            by_proto[cell["protocol"]].append(cell["detector"])
    return {p: sorted(set(ds)) for p, ds in by_proto.items()}


def _exposure_maps(exposure: dict[str, Any]) -> tuple[set[str], dict[str, str]]:
    inv = exposure.get("inventory", {})
    exposed_clusters = set(inv.get("outcome_exposed_clusters", []))
    group_class: dict[str, str] = {}
    for cls_name, groups in inv.get("classes", {}).items():
        for g in groups:
            group_class[g] = cls_name
    return exposed_clusters, group_class


def _schema_summary(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for r in records:
        facts = r.get("facts", {})
        item: dict[str, Any] = {
            "category": r["category"],
            "protocol": r["protocol"],
            "ok": bool(r["ok"]),
            "code": r.get("code", ""),
        }
        for key in (
            "table",
            "file",
            "rows",
            "columns",
            "continuous_columns",
            "numeric_columns",
            "events",
            "tables",
            "relationships",
            "documents_probed",
            "paths",
            "nested_paths",
        ):
            if key in facts and facts[key] is not None:
                item[key] = facts[key]
        out.append(item)
    return out


def _allocation_role(
    cluster: str,
    floor_met: bool,
    outcome_exposed: bool,
    pilot_clusters: set[str],
    tech_clusters: set[str],
) -> tuple[str, str]:
    if outcome_exposed:
        return (
            "outcome_exposed_exploratory",
            "Outcome-exposed in historical benchmark studies; excluded from strict unexposed "
            "confirmatory inference and reserved for exploratory/external-validity comparison.",
        )
    if cluster in tech_clusters:
        return (
            "technical_plumbing_calibration",
            "Below unit floor; assigned to the disjoint technical plumbing calibration panel.",
        )
    if cluster in pilot_clusters:
        return (
            "unit_pilot_candidate",
            "Unexposed, unit-floor-met cluster in the balanced 24-cluster Option A pilot panel.",
        )
    if floor_met:
        return (
            "strict_confirmatory_holdout",
            "Unexposed, unit-floor-met cluster reserved for strict post-freeze confirmatory runs.",
        )
    return (
        "below_floor_descriptive_or_sensitivity",
        "Unexposed cluster below the statistical unit floor; usable for technical/sensitivity "
        "checks and descriptive profiling rather than primary confirmatory power.",
    )


def build(evidence: Path = EVIDENCE) -> dict[str, Any]:
    """Build the complete 235-group technical audit and corpus allocation strategy."""
    ledger = _read_json(evidence / "utilization_ledger.json")
    dry_run = _read_json(evidence / "structural_dry_run.json")
    applicability = _read_json(evidence / "detector_applicability.json")
    source_attrs = _read_json(evidence / "source_attributes.json")
    exposure = _read_json(evidence / "exposure_inventory.json")
    pilot_alt = _read_json(evidence / "pilot_panel_alternatives.json")
    unit_panel_path = evidence / "unit_pilot_panel.json"
    unit_panel = _read_json(unit_panel_path)["table"] if unit_panel_path.is_file() else {}
    readiness = _read_json(evidence / "readiness.json")
    readiness_facts = _read_json(evidence / "readiness_facts.json")
    rel_keys_path = evidence / "relational_keys.json"
    rel_keys = _read_json(rel_keys_path) if rel_keys_path.is_file() else {}

    dry_map = _dry_by_group(dry_run)
    fact_map = _facts_by_group(readiness_facts, readiness)
    det_by_proto = _detectors_by_protocol(applicability)
    exposed_clusters, group_exp_class = _exposure_maps(exposure)

    tech_panel = set(pilot_alt["technical_validation_panel"]["clusters"])
    cluster_table: dict[str, dict[str, Any]] = {}
    if unit_panel:
        marked = ppd.with_exposure(unit_panel, exposure["inventory"]["outcome_exposed_groups"])
        cluster_table = ppd.cluster_table(marked)
        pilot_groups = ppd.balanced_panel(marked, 24, exposure.get("seed", 20261121))["groups"]
        strict_pilot = {unit_panel[g]["cluster"] for g in pilot_groups}
    else:
        strict_pilot = set(pilot_alt["panels"]["24"]["balanced"]["cluster_ids"]) - exposed_clusters

    groups_out: dict[str, dict[str, Any]] = {}
    role_clusters: dict[str, set[str]] = defaultdict(set)
    role_groups: Counter[str] = Counter()
    batch_overlap_by_role: Counter[str] = Counter()

    for gid, g in sorted(ledger["groups"].items()):
        cluster = g["cluster"]
        attrs = source_attrs.get(gid, {})
        recs = dry_map.get(gid, [])
        facts = fact_map.get(gid, [])
        protocols = g["protocols"]
        units_info = {
            f["category"]: {"units": f.get("units"), "min_units": f.get("min_units")}
            for f in facts
            if f.get("category")
        }
        if cluster in cluster_table:
            floor_met = cluster_table[cluster].get("floor") is True
        else:
            floor_met = bool(facts) and all(
                (f.get("units") or 0) >= (f.get("min_units") or 0) for f in facts
            )
        outcome_exposed = cluster in exposed_clusters or gid in group_exp_class
        role, rationale = _allocation_role(
            cluster, floor_met, outcome_exposed, strict_pilot, tech_panel
        )
        role_clusters[role].add(cluster)
        role_groups[role] += 1
        batch_ok = g["stages"]["executable"]["status"] == "yes"
        if batch_ok:
            batch_overlap_by_role[role] += 1

        rel_views = [
            {
                "view": v,
                "status": rel_keys[v].get("status"),
                "keys": len(rel_keys[v].get("keys", [])),
            }
            for v in g["views"]
            if v in rel_keys and isinstance(rel_keys[v], dict)
        ]
        nested_recs = [r for r in recs if r["protocol"] == "P-NEST"]
        temporal_recs = [r for r in recs if r["protocol"] in ("P-TS", "P-SEQ")]
        tech_detectors = sorted({d for p in protocols for d in det_by_proto.get(p, [])})
        tech_blockers = [
            f"{r['category']}/{r['protocol']}: {r.get('code', 'failed')} ({r.get('reason', '')})"
            for r in recs
            if not r["ok"]
        ]
        sci_blockers = [
            "Active scientific experiment freeze",
            "S03 unit-level amendment approval pending (#154 / D-13)",
            "Independent methodological review pending (#153)",
        ]

        groups_out[gid] = {
            "group_id": gid,
            "cluster_id": cluster,
            "generating_system": attrs.get("generating_system", ""),
            "curator": attrs.get("curator", ""),
            "domain": attrs.get("domain", ""),
            "schema_family": attrs.get("schema_family", ""),
            "categories": g["categories"],
            "views": g["views"],
            "data_structure": attrs.get("structure", {}),
            "data_modalities": sorted({PROTOCOL_MODALITY[p] for p in protocols}),
            "schema": _schema_summary(recs),
            "native_labels": {"available": g["natural_labels"], "origin": g["label_origin"]},
            "temporal_characteristics": {
                "batch_eligible": batch_ok,
                "temporal_protocols": [r["protocol"] for r in temporal_recs],
                "time_axes": [
                    {
                        "category": r["category"],
                        "protocol": r["protocol"],
                        "ok": bool(r["ok"]),
                        "time_column": r.get("facts", {}).get("time_column")
                        or r.get("facts", {}).get("order_column"),
                    }
                    for r in temporal_recs
                ],
            },
            "relational_structure": {
                "has_relational": "P-REL" in protocols,
                "verified_views": rel_views,
            },
            "nested_structure": {
                "has_nested": "P-NEST" in protocols,
                "checks": [
                    {
                        "category": r["category"],
                        "ok": bool(r["ok"]),
                        "code": r.get("code", ""),
                        "reason": r.get("reason", ""),
                    }
                    for r in nested_recs
                ],
            },
            "execution_pathways": {
                "temporal_batch": g["paths"][0],
                "unit_level": g["paths"][1],
                "protocols": protocols,
            },
            "applicable_units": sorted(
                {p["detection_unit"] for p in g["participations"]}
                | ({"temporal_batch"} if batch_ok else set())
            ),
            "applicable_mechanisms": g["fault_operators"],
            "applicable_detectors": {
                "temporal_batch_approved": g["detectors"]["temporal_batch"],
                "unit_level_technical": tech_detectors,
                "unit_level_approved": [],
            },
            "technical_blockers": tech_blockers,
            "scientific_authorization_blockers": sci_blockers,
            "exposure_restrictions": {
                "outcome_exposed": outcome_exposed,
                "exposure_class": group_exp_class.get(gid, "unexposed"),
                "plumbing_exposed": g["previous_exposure"],
            },
            "structural_eligibility": {
                "structurally_compatible": g["stages"]["structurally_compatible"]["status"]
                == "yes",
                "unit_floor_met": floor_met,
                "units_by_category": units_info,
            },
            "confirmatory_eligibility": {
                "eligible_strict_unexposed": floor_met and not outcome_exposed,
                "allocation_role": role,
                "allocation_rationale": rationale,
            },
            "utilization_status": {
                "evidence_level": g["evidence_level"],
                "readiness": g["readiness"],
                "stages": {k: v["status"] for k, v in g["stages"].items()},
            },
        }

    all_recs = [r for recs in dry_map.values() for r in recs]
    participation_passed = sum(1 for r in all_recs if r["ok"])
    participation_total = len(all_recs)
    return {
        "summary": {
            "groups_total": len(groups_out),
            "clusters_total": len({g["cluster_id"] for g in groups_out.values()}),
            "participations_total": participation_total,
            "participations_dry_run_passed": participation_passed,
            "participations_dry_run_failed": participation_total - participation_passed,
            "groups_technically_executable": sum(
                g["utilization_status"]["readiness"]["technically_executable"]
                for g in groups_out.values()
            ),
            "groups_scientifically_approved": sum(
                g["utilization_status"]["readiness"]["scientifically_approved"]
                for g in groups_out.values()
            ),
            "groups_executed": sum(
                g["utilization_status"]["readiness"]["executed"] for g in groups_out.values()
            ),
            "readiness_taxonomy": ledger["summary"]["readiness_taxonomy"],
        },
        "allocation_strategy": {
            "policy": (
                "Option A balanced unit-level pilot (excluding outcome-exposed clusters) paired "
                "with strict unexposed confirmatory holdout, disjoint technical plumbing panel, "
                "and separate outcome-exposed external-validity cohort."
            ),
            "cohorts": {
                role: {
                    "groups": role_groups[role],
                    "clusters": len(clusters),
                    "temporal_batch_overlap_groups": batch_overlap_by_role[role],
                }
                for role, clusters in sorted(role_clusters.items())
            },
            "exposure_inventory_scenarios": exposure.get("scenarios", {}).get(
                "plus_outcome_studies", {}
            ),
        },
        "groups": groups_out,
    }


def render_markdown(audit: dict[str, Any]) -> str:
    """Render a concise authoritative Markdown report of the 235-group audit and allocation."""
    s = audit["summary"]
    tax = s["readiness_taxonomy"]["total"]["groups"]
    lines = [
        "# Corpus-Wide Technical Audit and Scientific Allocation Strategy",
        "",
        "Authoritative audit generated by `research/corpus_utilization.py` from committed "
        "registry v2 evidence (`corpus_technical_audit.json`). All counts reflect read-only "
        "structural validation under the active scientific freeze; zero acquired groups have "
        "been executed for benchmark inference.",
        "",
        "## 1. Twelve-State Readiness Summary",
        "",
        "| Readiness state | Provenance groups | Provenance clusters |",
        "| --- | ---: | ---: |",
    ]
    tax_clusters = s["readiness_taxonomy"]["total"]["clusters"]
    for state, g_count in tax.items():
        lines.append(f"| `{state}` | {g_count} | {tax_clusters[state]} |")

    lines += [
        "",
        f"Structural dry-run participations: **{s['participations_dry_run_passed']} / "
        f"{s['participations_total']} passed** ({s['participations_dry_run_failed']} failed: "
        "`openalex` in `C6 / P-NEST`, whose frozen view holds relational CSVs without JSONL; "
        "`openalex` passes `C5 / P-REL`).",
        "",
        "## 2. Corpus-Wide Scientific Allocation Strategy",
        "",
        audit["allocation_strategy"]["policy"],
        "",
        "| Allocation cohort | Groups | Clusters | `temporal_batch` overlap |",
        "| --- | ---: | ---: | ---: |",
    ]
    for role, info in audit["allocation_strategy"]["cohorts"].items():
        lines.append(
            f"| `{role}` | {info['groups']} | {info['clusters']} | "
            f"{info['temporal_batch_overlap_groups']} |"
        )

    lines += [
        "",
        "## 3. Per-Group Technical Readiness Register (All 235 Provenance Groups)",
        "",
        (
            "| Group | Cluster | Categories | Protocols | Tech Exec | "
            "Batch Approved | Exposure | Allocation Role | Technical Blockers |"
        ),
        "| --- | --- | --- | --- | :---: | :---: | --- | --- | --- |",
    ]
    for gid, g in audit["groups"].items():
        r = g["utilization_status"]["readiness"]
        cats = ", ".join(g["categories"])
        protos = ", ".join(g["execution_pathways"]["protocols"])
        exp = g["exposure_restrictions"]["exposure_class"]
        role = g["confirmatory_eligibility"]["allocation_role"]
        blockers = "; ".join(g["technical_blockers"]) if g["technical_blockers"] else "none"
        lines.append(
            f"| `{gid}` | `{g['cluster_id']}` | {cats} | {protos} | "
            f"{'yes' if r['technically_executable'] else 'no'} | "
            f"{'yes' if r['scientifically_approved'] else 'no'} | "
            f"{exp} | `{role}` | {blockers} |"
        )
    lines.append("")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=EVIDENCE)
    parser.add_argument("--json-output", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-output", type=Path, default=DEFAULT_MD)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    audit = build(args.evidence)
    args.json_output.write_text(json.dumps(audit, indent=1, sort_keys=True) + "\n")
    args.md_output.write_text(render_markdown(audit))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
