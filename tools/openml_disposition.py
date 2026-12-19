"""One explicit disposition for every table selected in the confirmatory acquisition.

Reads the selection, the fetch log, the structure check, the registered groups, the separate
registry and the exploratory panel; writes ``dispositions.json`` with one row per selected table.
No label, score or detector result is read.

    python -m tools.openml_disposition --acquisition <dir> --registry <dir> \\
        --panel <panel.json> --out <file>
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path


def _lines(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def _floor():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
    import protocol_engine as pe

    return pe.meets_floor


def dispositions(acquisition: Path, registry: Path, panel: Path, study: str) -> dict:
    meets_floor = _floor()
    selection = json.loads((acquisition / "selection.json").read_text())
    chosen = {str(d["did"]): "reserve" for d in selection["reserve_candidates"]}
    chosen |= {str(d["did"]): "exploratory" for d in selection["exploratory_candidates"]}
    fetch = {r["did"]: r for r in _lines(acquisition / "fetch_log.jsonl")}
    structure = {r["did"]: r for r in _lines(acquisition / "structure.jsonl")}
    registered = {
        g["id"].split(":")[1]: g
        for g in json.loads((acquisition / "registered_groups.json").read_text())["groups"]
    }
    facts = json.loads((registry / "readiness_facts.json").read_text())["facts"]
    by_did = {f["independent_group"].split("_")[1]: f for f in facts.values()}
    evaluated = set(json.loads(panel.read_text())["groups"])
    rows = []
    for did, part in sorted(chosen.items(), key=lambda kv: int(kv[0])):
        if fetch.get(did, {}).get("status") != "stored":
            disposition, why = "not_stored", "the file could not be fetched"
        elif not structure.get(did, {}).get("usable"):
            disposition, why = (
                "excluded_structure",
                structure.get(did, {}).get("reason", "unreadable"),
            )
        elif did not in registered:
            disposition, why = "excluded_structure", "not registered"
        elif did not in by_did:
            disposition, why = (
                "excluded_after_cleaning",
                "too few usable rows or columns after cleaning",
            )
        else:
            fact = by_did[did]
            floor = meets_floor("P-TAB", min(fact["units"], 200_000))
            if fact["independent_group"] in evaluated:
                disposition, why = "exploratory_evaluation", f"evaluated in {study}"
            elif fact["protected_reserve"]:
                disposition = (
                    "protected_reserve_floor_met" if floor else "protected_reserve_below_floor"
                )
                why = "sealed; no label, score or detector result read" + (
                    "" if floor else "; below the registered size floor"
                )
            else:
                disposition, why = (
                    "exploratory_not_evaluated",
                    "below the registered size floor" if not floor else "not in the panel",
                )
        rows.append(
            {
                "did": did,
                "name": fetch.get(did, {}).get("name"),
                "partition": part,
                "disposition": disposition,
                "reason": why,
            }
        )
    return {"study": study, "counts": dict(Counter(r["disposition"] for r in rows)), "rows": rows}


def main() -> None:
    parser = argparse.ArgumentParser()
    for name in ("acquisition", "registry", "panel", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--study", default="exploratory-e5-non-uci-2026-12-19")
    args = parser.parse_args()
    result = dispositions(args.acquisition, args.registry, args.panel, args.study)
    args.out.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(json.dumps(result["counts"], sort_keys=True))


if __name__ == "__main__":
    main()
