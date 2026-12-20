"""Check that the executor loads each relational view and how it stands against the unit floors.

For every group of an evidence directory with protocol P-REL it calls the executor's relational
loader (digest-free structural load of the declared key relation), then asks the protocol engine
whether the child table meets the registered floor and the small-source floor. It reads no label,
score or detector result and runs no detector.

    python -m tools.relational_loadability --evidence <dir> --views <dir> --out <file>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import protocol_engine as pe  # noqa: E402
import unit_executor as ue  # noqa: E402


def check(evidence: Path, views: Path) -> dict:
    manifest = json.loads((evidence / "experimental_views.json").read_text())
    facts = json.loads((evidence / "readiness_facts.json").read_text())["facts"]
    groups, failed = [], []
    for view, entry in sorted(manifest.items()):
        if facts[view]["protocol_id"] != "P-REL":
            continue
        try:
            _, meta = ue._load_rel(sorted((views / view).glob("*.csv")), entry, facts[view], views)
        except Exception as exc:  # a failure stays in the record
            failed.append({"view": view, "error": f"{type(exc).__name__}: {exc}"[:200]})
            continue
        rows = meta["child_rows"]
        groups.append(
            {
                "view": view,
                "child": meta["child"],
                "parent": meta["parent"],
                "child_rows": rows,
                "registered_floor": pe.meets_floor("P-REL", rows),
                "small_source_floor": pe.meets_floor("P-REL", rows, "small_source"),
            }
        )
    return {
        "loadable": len(groups),
        "failed": failed,
        "registered_floor": sum(g["registered_floor"] for g in groups),
        "small_source_floor": sum(g["small_source_floor"] for g in groups),
        "groups": groups,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    for name in ("evidence", "views", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    result = check(args.evidence, args.views)
    args.out.write_text(json.dumps(result, indent=1) + "\n")
    print({k: v for k, v in result.items() if k != "groups"})


if __name__ == "__main__":
    main()
