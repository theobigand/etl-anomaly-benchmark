"""Source-level utilization audit: every record, group and cluster with its evidence and reason.

Builds ``inventory.json`` (machine-readable) and ``utilization_matrix.md`` from committed
evidence only. A group is either evaluated (with its studies) or carries one concrete reason
code and text for the absence of an evaluation. Records, groups, clusters and participations stay
distinct units.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from e4_analysis import failure_reason

EVALUATED = {
    "pilot_evidence": "pilot",
    "exploratory_evaluation_e1": "E1",
    "exploratory_evaluation_e2": "E2",
    "exploratory_evaluation_e3": "E3",
}
REASON_CODES = (
    "evaluated",
    "reserved_confirmatory",
    "reserved_outcome_exposed",
    "below_registered_floor",
    "below_small_source_floor",
    "load_failed",
    "represented_in_cluster",
    "represented_by_cluster_sibling",
    "refused_below_floor",
    "injection_not_possible",
    "timeout_only",
    "other_failure",
    "not_run",
)


def _load(path: Path) -> Any:
    return json.loads(path.read_text())


def completed_groups(attempts: Path | None) -> dict[str, dict[str, Any]]:
    """Per group: completed and failed run counts (latest status per digest).

    ``attempts`` is one attempt log or a directory holding ``attempts*.jsonl`` logs.
    """
    if attempts is None or not attempts.exists():
        return {}
    files = sorted(attempts.glob("attempts*.jsonl")) if attempts.is_dir() else [attempts]
    latest: dict[str, dict[str, Any]] = {}
    for path in files:
        for line in path.read_text().splitlines():
            entry = json.loads(line)
            latest[entry["digest"]] = entry
    out: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"completed": 0, "failed": 0, "reasons": Counter()}
    )
    for entry in latest.values():
        cell = out[entry["config"]["groups"][0]]
        if entry["status"] == "completed":
            cell["completed"] += 1
        else:
            cell["failed"] += 1
            cell["reasons"][failure_reason(entry)] += 1
    for cell in out.values():
        cell["reasons"] = dict(cell["reasons"])
    return dict(out)


_FAILURE_CODES = {
    "refused_below_floor": (
        "refused_below_floor",
        "every run was refused: the injected positives or alerts fall below the profile floor",
    ),
    "injection_not_possible": (
        "injection_not_possible",
        "no run could inject faults: too few usable units for the operator",
    ),
    "timeout": ("timeout_only", "every run reached the 900 s limit"),
    "other_failure": ("other_failure", "every run failed; see the attempt log"),
}


def _selected_reason(cell: dict[str, Any] | None) -> tuple[str, str]:
    """Reason for a group selected for E4 without a completed run."""
    if not cell or not cell["failed"]:
        return "not_run", "selected for E4 but no run has been attempted"
    top = max(cell["reasons"], key=lambda k: cell["reasons"][k])
    return _FAILURE_CODES[top]


def reason(
    group: str,
    disposition: str,
    selection: dict[str, Any],
    e4: dict[str, dict[str, Any]],
) -> tuple[str, str]:
    """One (code, text) per group; the first rule that applies wins."""
    if disposition in EVALUATED:
        return "evaluated", f"evaluated exploratorily in {EVALUATED[disposition]}"
    if e4.get(group, {}).get("completed", 0) > 0:
        return "evaluated", "evaluated exploratorily in E4 (small-source profile)"
    if disposition.startswith("reserved"):
        if disposition == "reserved_holdout":
            return "reserved_confirmatory", "confirmatory reserve, unexposed; the lock stays active"
        return (
            "reserved_outcome_exposed",
            "reserved cluster that is outcome-exposed; excluded by D-02",
        )
    blocked = [b for b in selection.get("blocked", []) if b["group"] == group]
    blocked = [b for b in selection.get("blocked", []) if b["group"] == group]
    chosen = [s for s in selection.get("selected", []) if s["group"] == group]
    if chosen:
        return _selected_reason(e4.get(group))
    if blocked:
        code = blocked[0]["reason"].split(":")[0]
        text = "; ".join(sorted({b["reason"] for b in blocked}))
        return code if code in REASON_CODES else "load_failed", text
    if disposition == "represented_by_cluster_sibling":
        return "represented_by_cluster_sibling", "a sibling group of the same cluster is evaluated"
    return "below_registered_floor", "below the registered unit floor"


def build(root: Path, attempts: Path | None = None) -> dict[str, Any]:
    ev = root / "verification/evidence"
    matrix = _load(ev / "coverage/group_coverage_matrix_2026-12-05.json")
    audit = _load(ev / "dataset_registry_v2/corpus_technical_audit.json")["groups"]
    attributes = _load(ev / "dataset_registry_v2/source_attributes.json")
    ledger = _load(ev / "dataset_registry_v2/utilization_ledger.json")["groups"]
    strata = _load(ev / "dataset_registry_v2/stratum_gap.json")["strata"]
    records = _load(
        root
        / "docs/thesis-remediation/evidence/dataset-record-reconciliation-2026-12-04/records.json"
    )
    probe = {}
    selection = {"selected": [], "blocked": []}
    e4_dir = ev / "exploratory-e4-small-sources-2026-12-06"
    if (e4_dir / "selection.json").is_file():
        selection = _load(e4_dir / "selection.json")
        probe = {s["group"]: s for s in selection["selected"]}
    e4 = completed_groups(attempts)
    by_group_records: dict[str, list[str]] = defaultdict(list)
    for record in records:
        for group in record["groups"]:
            by_group_records[group].append(record["id"])
    licence_of: dict[str, set[str]] = defaultdict(set)
    for record in records:
        for group in record["groups"]:
            licence_of[group].add(record["licence_class"])
    groups = []
    for row in matrix["rows"]:
        g = row["group"]
        info, attr, led = audit[g], attributes[g], ledger[g]
        code, text = reason(g, row["disposition"], selection, e4)
        category = info["categories"][0]
        groups.append(
            {
                "group": g,
                "cluster": row["cluster"],
                "records": sorted(by_group_records.get(g, [])),
                "provider": attr["curator"],
                "producer": attr["producer"],
                "generating_system": attr["generating_system"],
                "domain": attr["domain"],
                "schema_family": attr["schema_family"],
                "data_structure": info["data_structure"],
                "categories": info["categories"],
                "protocols": info["execution_pathways"]["protocols"],
                "modalities": info["data_modalities"],
                "recorded_units": row["units"],
                "temporal_axes": info["temporal_characteristics"]["time_axes"],
                "labels": info["native_labels"],
                "licence_classes": sorted(licence_of.get(g, [])),
                "acquisition_purpose": (
                    f"stratum {category} ({strata.get(category, {}).get('stratum', '?')}): "
                    f"{attr.get('note') or 'source of the registered corpus'}"
                ),
                "profile_evidence_level": led["evidence_level"],
                "profile_limitations": led["limitations"],
                "exposure_class": info["exposure_restrictions"]["exposure_class"],
                "applicable_mechanisms": info["applicable_mechanisms"],
                "applicable_detectors": info["applicable_detectors"]["unit_level_technical"],
                "disposition_before": row["disposition"],
                "e4_probe": probe.get(g),
                "e4_runs": e4.get(g),
                "reason_code": code,
                "reason": text,
            }
        )
    clusters = Counter(g["cluster"] for g in groups)
    ungrouped = [
        {
            "record": r["id"],
            "family": r["family"],
            "stratum": r["stratum"],
            "licence_class": r["licence_class"],
            "upstream_status": r["upstream_status"],
            "reason": r["disposition"],
        }
        for r in records
        if not r["groups"]
    ]
    return {
        "counts": {
            "records": len(records),
            "records_in_groups": len(records) - len(ungrouped),
            "records_ungrouped": len(ungrouped),
            "groups": len(groups),
            "clusters": len(clusters),
            "groups_evaluated": sum(g["reason_code"] == "evaluated" for g in groups),
            "reason_codes": dict(sorted(Counter(g["reason_code"] for g in groups).items())),
        },
        "groups": groups,
        "ungrouped_records": ungrouped,
    }


def matrix_markdown(inventory: dict[str, Any]) -> str:
    c = inventory["counts"]
    lines = [
        "# Corpus utilization matrix",
        "",
        f"Records {c['records']} ({c['records_in_groups']} in groups, "
        f"{c['records_ungrouped']} ungrouped); "
        f"groups {c['groups']}; clusters {c['clusters']}; "
        f"groups evaluated {c['groups_evaluated']}.",
        "",
        "| Reason code | Groups |",
        "|---|---:|",
        *[f"| `{k}` | {v} |" for k, v in c["reason_codes"].items()],
        "",
        "| Group | Cluster | Domain | Protocols | Units | Exposure | Reason |",
        "|---|---|---|---|---:|---|---|",
    ]
    for g in sorted(inventory["groups"], key=lambda r: (r["reason_code"], r["group"])):
        lines.append(
            f"| {g['group']} | {g['cluster']} | {g['domain']} | {', '.join(g['protocols'])} | "
            f"{g['recorded_units']} | {g['exposure_class']} | `{g['reason_code']}`: {g['reason']} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--attempts", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    inventory = build(args.root, args.attempts)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "inventory.json").write_text(
        json.dumps(inventory, indent=1, sort_keys=True) + "\n"
    )
    (args.output / "utilization_matrix.md").write_text(matrix_markdown(inventory))
    print(json.dumps(inventory["counts"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
