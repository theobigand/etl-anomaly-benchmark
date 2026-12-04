"""Group to provenance-cluster and curator mapping for the pilot analysis.

Generated from the registry unit_pilot_panel.json (cluster and curator per group); never typed by
hand. A group without an entry, or a cluster with several curators, is an explicit error.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

EVIDENCE = Path(__file__).resolve().parent.parent / "verification/evidence/dataset_registry_v2"


def build(evidence: Path, groups: list[str]) -> dict[str, Any]:
    table = json.loads((evidence / "unit_pilot_panel.json").read_text())["table"]
    missing = sorted(set(groups) - set(table))
    if missing:
        raise ValueError(f"unmapped groups: {missing}")
    clusters = {g: table[g]["cluster"] for g in sorted(groups)}
    curators: dict[str, str] = {}
    for g, cluster in clusters.items():
        curator = table[g]["curator"]
        if curators.setdefault(cluster, curator) != curator:
            raise ValueError(f"cluster {cluster} has several curators")
    body = {"clusters": clusters, "curators": dict(sorted(curators.items()))}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    return {**body, "sha256": digest}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--evidence", type=Path, default=EVIDENCE)
    parser.add_argument("--panel", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    groups = json.loads(args.panel.read_text())["groups"]
    args.output.write_text(
        json.dumps(build(args.evidence, groups), indent=1, sort_keys=True) + "\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
