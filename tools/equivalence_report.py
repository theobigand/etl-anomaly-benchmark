"""Equivalence comparison of the rule and classical families on the stored cluster differences.

Reads the extension report of an exploratory study (cluster differences of the new and the
earlier panel) with the two cluster-to-curator mappings, and reports both approaches per arm
against one margin that is given on the command line (registered in the analysis note, before
this run).

    python -m tools.equivalence_report --report <json> --new-mapping <json> \\
        --old-mapping <json> --margin 0.05 --out <file>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import equivalence_comparison as ec  # noqa: E402


def report(ext: dict, new_map: dict, old_map: dict, margin: float, seed: int) -> dict:
    curators = {**old_map["curators"], **new_map["curators"]}
    arms = {}
    for arm in sorted(ext["arms"]):
        if not arm.startswith("P-TAB|"):
            continue
        diffs = {**ext["arms"][arm]["old"]["differences"], **ext["arms"][arm]["new"]["differences"]}
        arms[arm] = ec.compare(diffs, curators, margin, seed)
    return {"arms": arms, "margin": margin, "seed": seed, "units": "provenance cluster"}


def main() -> None:
    parser = argparse.ArgumentParser()
    for name in ("report", "new-mapping", "old-mapping", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--margin", type=float, required=True)
    parser.add_argument("--seed", type=int, default=207645263)
    args = parser.parse_args()
    load = lambda p: json.loads(p.read_text())  # noqa: E731
    result = report(
        load(args.report),
        load(args.new_mapping),
        load(args.old_mapping),
        args.margin,
        args.seed,
    )
    args.out.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
