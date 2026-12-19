"""Registration files of the exploratory study on the newly acquired non-UCI tables.

The population rule is fixed before any run: tables of the new registry that are not in the
protected reserve (the exploratory partition and the reserve candidates that name a known benchmark
collection), that are P-TAB participations and that meet the registered floor of the protocol
engine. The protected reserve is listed as reserved holdout and is not accessed. Arms, detectors,
budget and seed are those of the earlier exploratory studies, unchanged.

    python -m tools.openml_study_registration --registry <dir> --groups <registered_groups.json> \\
        --study <name> --out <dir> --spec-from <earlier study_spec.json>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path


def _floor():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
    import protocol_engine as pe

    return pe.meets_floor, pe.MAX_REAL_ROWS if hasattr(pe, "MAX_REAL_ROWS") else 200_000


def register(registry: Path, groups: Path, study: str, out: Path, spec_from: Path) -> dict:
    meets_floor, cap = _floor()
    facts = json.loads((registry / "readiness_facts.json").read_text())["facts"]
    readiness = json.loads((registry / "readiness.json").read_text())
    category = {d["id"]: d["stratum"] for d in readiness["datasets"]}
    curator = {
        f"openml:{g['id'].split(':')[1]}": g["curator"]
        for g in json.loads(groups.read_text())["groups"]
    }
    panel_groups, reserved = [], []
    for fact_id, fact in sorted(facts.items()):
        if fact["protected_reserve"]:
            reserved.append(fact["independent_group"])
        elif fact["protocol_id"] == "P-TAB" and meets_floor("P-TAB", min(fact["units"], cap)):
            panel_groups.append((fact["independent_group"], fact_id))
    names = sorted(g for g, _ in panel_groups)
    earlier = json.loads(spec_from.read_text())
    panel = {
        "groups": names,
        "purpose": "exploratory",
        "seed": earlier["owner_seed"],
        "selection_rule": (
            "newly acquired non-UCI tables outside the protected reserve (exploratory partition "
            "and reserve candidates naming a known benchmark collection), P-TAB, meeting the "
            "registered floor of protocol_engine.meets_floor; one participation per table; "
            "protected reserve not accessed"
        ),
        "study": study,
    }
    digest = hashlib.sha256(json.dumps(panel, sort_keys=True).encode()).hexdigest()
    panel["panel_sha256"] = digest
    out.mkdir(parents=True, exist_ok=True)
    spec = {
        "arms": [a for a in earlier["arms"] if a["protocol"] == "P-TAB"],
        "owner_seed": earlier["owner_seed"],
        "participations": [
            {"category": category[fact_id], "group": g, "protocol": "P-TAB"}
            for g, fact_id in sorted(panel_groups)
        ],
        "purpose": "exploratory",
        "study": study,
    }
    by_group = {f["independent_group"]: curator[fid.rsplit(":", 1)[0]] for fid, f in facts.items()}
    mapping = {
        "clusters": {g: g for g in names},
        "curators": {
            g: by_group[g] if by_group[g] != "unstated" else f"unstated:{g}" for g in names
        },
    }
    mapping["sha256"] = hashlib.sha256(json.dumps(mapping, sort_keys=True).encode()).hexdigest()
    worst = {
        "clusters": mapping["clusters"],
        "curators": {g: "unstated" if by_group[g] == "unstated" else by_group[g] for g in names},
    }
    ledger = {
        "exposed_groups": names,
        "panel_sha256": digest,
        "purpose": "exploratory",
        "rule": "exposed at launch regardless of run outcome",
        "study": study,
    }
    files = {
        "panel.json": panel,
        "study_spec.json": spec,
        "exposure_ledger.json": ledger,
        "group_cluster_mapping.json": mapping,
        "group_cluster_mapping_worst_case.json": worst,
        "reserved_holdout.json": {
            "clusters": sorted(reserved),
            "disposition": (
                "protected reserve: not accessed by this study; "
                "any use needs a new registered study"
            ),
            "selection": "see panel.json selection_rule",
        },
    }
    for name, content in files.items():
        (out / name).write_text(json.dumps(content, indent=1, sort_keys=True) + "\n")
    return {
        "panel": len(names),
        "reserved": len(reserved),
        "runs": len(names) * len(spec["arms"]) * 9,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    for name in ("registry", "groups", "out", "spec-from"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--study", required=True)
    args = parser.parse_args()
    print(json.dumps(register(args.registry, args.groups, args.study, args.out, args.spec_from)))


if __name__ == "__main__":
    main()
