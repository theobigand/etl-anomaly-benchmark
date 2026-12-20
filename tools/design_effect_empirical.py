"""Empirical design effect from the exploratory studies: curator-block against plain bootstrap.

Every interval of the exploratory analyses that carries both a plain cluster-bootstrap interval and
a curator-block bootstrap interval gives a width ratio r; the squared ratio estimates the variance
inflation from dependence between clusters of one curator, that is the design effect of the sizing.
Intervals whose curator blocks are all singletons (curators equal to clusters ``n``) carry no
information and are counted apart. Descriptive only: a bootstrap over few blocks is noisy, and
the intervals of one analysis file are correlated.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np


def intervals(node: Any, found: list[dict[str, Any]]) -> None:
    if isinstance(node, dict):
        if "bootstrap_ci95" in node and "curator_block_ci95" in node:
            plain, block = node["bootstrap_ci95"], node["curator_block_ci95"]
            if plain[1] > plain[0]:
                found.append(
                    {
                        "curators": node.get("curators"),
                        "n": node.get("n"),
                        "ratio": (block[1] - block[0]) / (plain[1] - plain[0]),
                    }
                )
        for value in node.values():
            intervals(value, found)
    elif isinstance(node, list):
        for value in node:
            intervals(value, found)


def summarise(ratios: list[float]) -> dict[str, Any]:
    arr = np.asarray(ratios)
    if not len(arr):
        return {"intervals": 0}
    squared = arr**2
    return {
        "intervals": len(arr),
        "ratio_median": float(np.median(arr)),
        "ratio_quartiles": [float(np.quantile(arr, 0.25)), float(np.quantile(arr, 0.75))],
        "design_effect_median": float(np.median(squared)),
        "design_effect_mean": float(squared.mean()),
        "share_above_1.3": float((squared > 1.3).mean()),
    }


def build(root: Path) -> dict[str, Any]:
    per_study: dict[str, list[float]] = {}
    singletons = 0
    for path in sorted(root.glob("exploratory-*/analysis/*.json")):
        found: list[dict[str, Any]] = []
        intervals(json.loads(path.read_text()), found)
        for item in found:
            if item["curators"] is not None and item["curators"] == item["n"]:
                singletons += 1
                continue
            per_study.setdefault(path.parts[-3], []).append(item["ratio"])
    everything = [r for v in per_study.values() for r in v]
    return {
        "singleton_curator_intervals_set_apart": singletons,
        "all": summarise(everything),
        "by_study": {k: summarise(v) for k, v in sorted(per_study.items())},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--evidence", type=Path, default=Path("verification/evidence"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    result = build(args.evidence)
    args.output.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(json.dumps(result["all"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
