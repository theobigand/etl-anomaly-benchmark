"""Freeze the unit-level pilot panel from registry metadata only (D-01, D-02, D-11).

Draws the balanced panel of ``pilot_panel_design.balanced_panel`` with the recorded seed after
marking every outcome-exposed group as exposed. No detector result, label outcome or held-out value
is read. The output records the seed and the SHA-256 of each input so the draw can be reproduced; a
rerun never overwrites an existing frozen panel.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import pilot_panel_design as ppd

EVIDENCE = Path(__file__).resolve().parent.parent / "verification/evidence/dataset_registry_v2"
INPUTS = ("unit_pilot_panel.json", "exposure_inventory.json")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze(
    evidence: Path, seed: int, size: int, technical_exclusions: dict[str, str] | None = None
) -> dict[str, Any]:
    """Deterministic panel of ``size`` unexposed, floor-meeting clusters.

    ``technical_exclusions`` maps clusters to a structural reason (unit count below the floor,
    unloadable view) established before any detector ran; they are treated as below the floor.
    """
    technical_exclusions = technical_exclusions or {}
    table = json.loads((evidence / "unit_pilot_panel.json").read_text())["table"]
    known = {row["cluster"] for row in table.values()}
    for cluster in technical_exclusions:
        if cluster not in known:
            raise ValueError(f"unknown cluster {cluster!r}")
    table = {
        g: {**row, "floor": False} if row["cluster"] in technical_exclusions else row
        for g, row in table.items()
    }
    exposure = json.loads((evidence / "exposure_inventory.json").read_text())
    marked = ppd.with_exposure(table, exposure["inventory"]["outcome_exposed_groups"])
    panel = ppd.balanced_panel(marked, size, seed)
    body = {
        "metadata_only": True,
        "seed": seed,
        "size": size,
        "quotas": panel["quotas"],
        "clusters": panel["clusters"],
        "groups": panel["groups"],
        "profile": ppd.panel_profile(marked, panel["groups"]),
        "technical_exclusions": dict(sorted(technical_exclusions.items())),
        "input_sha256": {name: _sha(evidence / name) for name in INPUTS},
    }
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    return {**body, "panel_sha256": digest}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--evidence", type=Path, default=EVIDENCE)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--size", type=int, default=24)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="CLUSTER=REASON",
        help="technical exclusion decided before any detector ran (repeatable)",
    )
    args = parser.parse_args(argv)
    if args.output.exists():
        raise FileExistsError(f"{args.output} exists: a frozen panel is never redrawn")
    exclusions = dict(item.split("=", 1) for item in args.exclude)
    panel = freeze(args.evidence, args.seed, args.size, exclusions)
    args.output.write_text(json.dumps(panel, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
