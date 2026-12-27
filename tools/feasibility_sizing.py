"""Clusters needed by candidate confirmatory contrasts, from exposed stored runs only (issue #331).

Note: docs/roadmap/CONFIRMATORY_FEASIBILITY_2026-12-27.md. The registered planning rule is applied
unchanged: effect of interest 0.05 (0.10 shown beside it), standard deviation times 1.755, design
effect 1.3, two-sided 0.05, power 0.80. No reserve table is opened.

    python -m tools.feasibility_sizing --runs DIR... --store S --out FILE
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from tools import external_generator_study as eg

SD_FACTOR, DESIGN_EFFECT = 1.755, 1.3
EFFECTS = (0.05, 0.10)
CLASSICAL = ("isolation_forest", "iforest", "knn")
# contrast -> (arm, arm); learned arms keep classical detectors only
CONTRASTS = {
    "training_rows_domain_rules_minus_encoded_classical": ("domain_train", "encoded"),
    "training_rows_constraint_rules_minus_encoded_classical": ("train_rules", "encoded"),
    "encoded_minus_numeric_classical": ("encoded", "numeric_only"),
}


def clusters_needed(sd: float, effect: float) -> int:
    """Smallest number of independent clusters for a one-sample t test with power 0.80."""
    n = 2
    while True:
        critical = stats.t.ppf(0.975, n - 1)
        if stats.nct.sf(critical, n - 1, effect * math.sqrt(n) / sd) >= 0.80:
            return n
        n += 1


def sizing(differences: list[float]) -> dict[str, Any]:
    sd = float(np.std(differences, ddof=1))
    planning = sd * SD_FACTOR
    out = {"clusters": len(differences), "mean": float(np.mean(differences)), "sd": sd}
    out["planning_sd"] = planning
    for effect in EFFECTS:
        effective = clusters_needed(planning, effect)
        out[f"effect_{effect}"] = {
            "effective": effective,
            "raw": math.ceil(effective * DESIGN_EFFECT),
        }
    return out


def per_table(cells: pd.DataFrame, kinds: dict, first: str, second: str) -> list[float]:
    learned = cells["arm"].isin(("encoded", "numeric_only"))
    kept = cells[~learned | cells["detector"].isin(CLASSICAL)]
    table = eg.by_kind(kept, kinds)
    return (table.loc[first] - table.loc[second]).tolist()


def report(directories: list[Path], store: Path) -> dict[str, Any]:
    external = pd.DataFrame(
        json.loads(line)
        for log in sorted(store.glob("runs_*.jsonl"))
        for line in log.read_text().splitlines()
    )
    out: dict[str, Any] = {}
    for directory in directories:
        sources = {
            "internal": (eg.internal_cells(directory, store), eg.INTERNAL_KINDS),
            "external": (
                external[(external["seeds"] == directory.name) & external["recall"].notna()],
                eg.KINDS,
            ),
        }
        out[directory.name] = {
            name: {
                source: sizing(per_table(cells, kinds, first, second))
                for source, (cells, kinds) in sources.items()
            }
            for name, (first, second) in CONTRASTS.items()
        }
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=Path, nargs="+", required=True)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report(args.runs, args.store), indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
