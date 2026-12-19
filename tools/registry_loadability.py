"""Check that the executor can load each registered group of a registry (structure only).

For every group of an evidence directory it calls the executor's loader for the table protocol,
which resolves the view, verifies its digests and shapes the table. It reads no label, score or
detector result and runs no detector; it records the rows loaded or the failure.

    python -m tools.registry_loadability --evidence <dir> --views <dir> --out <file> \\
        [--only <ids.json>]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import unit_executor as ue  # noqa: E402


def check(evidence: Path, views: Path, only: set[str] | None = None) -> dict[str, dict]:
    facts = json.loads((evidence / "readiness_facts.json").read_text())["facts"]
    strata = {
        d["id"]: d["stratum"]
        for d in json.loads((evidence / "readiness.json").read_text())["datasets"]
    }
    out: dict[str, dict] = {}
    for fact_id, fact in sorted(facts.items()):
        group = fact["independent_group"]
        if only is not None and group not in only:
            continue
        try:
            _, meta = ue.load_real("P-TAB", group, strata[fact_id], evidence, views)
            out[group] = {"loadable": True, "rows": meta["rows"]}
        except Exception as error:  # noqa: BLE001 - every failure is a recorded finding
            out[group] = {"loadable": False, "reason": f"{type(error).__name__}: {error}"[:200]}
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    for name in ("evidence", "views", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--only", type=Path)
    args = parser.parse_args()
    only = set(json.loads(args.only.read_text())) if args.only else None
    result = check(args.evidence, args.views, only)
    args.out.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(
        json.dumps({"groups": len(result), "loadable": sum(v["loadable"] for v in result.values())})
    )


if __name__ == "__main__":
    main()
