"""Pilot analysis of real unit-level runs: family means, cluster differences, inference, sizing.

Implements ``verification/pilot_protocol_v1.md``: per-participation recall of the rule family minus the
classical-ML family, averaged per provenance cluster, analysed with an equal-weight Student t and
registered sensitivities, then sized with the D-04 planning rule. Reads completed run directories
only; failed runs are counted and never imputed.
"""

from __future__ import annotations

import argparse
import itertools
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import target_framework as tf
from scipy import stats

ML_FAMILY = ("iforest", "hbos", "ecod", "copod", "pca", "knn", "lof")
RULE_FAMILY = {
    "P-TAB": ("zscore", "iqr"),
    "P-TS": ("zscore", "iqr"),
    "P-SEQ": ("rule_baseline",),
    "P-REL": ("rule_baseline",),
    "P-NEST": ("rule_baseline",),
}
PRIMARY_PROTOCOLS = ("P-TAB", "P-TS")
DESIGN_EFFECTS = (1.0, 1.3, 1.6, 2.0)
RATIOS = (1.4, 1.55, 1.7)
PILOT_DESIGN_EFFECT = 1.3
RATIO_FLOOR = 1.55
DELTA = 0.05
RESAMPLES = 10_000
PERMUTATIONS = 20_000


def participations(runs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Family means per (group, category, protocol); a run is a completed result record."""
    cells: dict[tuple[str, str, str], dict[str, list[float]]] = defaultdict(
        lambda: {"rule": [], "ml": []}
    )
    for run in runs:
        config = run["config"]
        protocol = config["protocol"]
        detector = config["detector"]
        key = (config["groups"][0], config.get("category", ""), protocol)
        if detector in RULE_FAMILY[protocol]:
            cells[key]["rule"].append(run["recall_at_k"])
        elif detector in ML_FAMILY:
            cells[key]["ml"].append(run["recall_at_k"])
    out = []
    for (group, category, protocol), fam in sorted(cells.items()):
        complete = bool(fam["rule"]) and bool(fam["ml"])
        rule = float(np.mean(fam["rule"])) if fam["rule"] else None
        ml = float(np.mean(fam["ml"])) if fam["ml"] else None
        out.append(
            {
                "group": group,
                "category": category,
                "protocol": protocol,
                "rule": rule,
                "ml": ml,
                "rule_members": len(fam["rule"]),
                "ml_members": len(fam["ml"]),
                "complete": complete,
                "difference": rule - ml if complete else None,
            }
        )
    return out


def cluster_differences(
    parts: list[dict[str, Any]],
    cluster_of: dict[str, str],
    protocols: tuple[str, ...] | None = PRIMARY_PROTOCOLS,
) -> dict[str, float]:
    """Equal-weight mean of complete participation differences per provenance cluster."""
    by_cluster: dict[str, list[float]] = defaultdict(list)
    for part in parts:
        if not part["complete"] or (protocols is not None and part["protocol"] not in protocols):
            continue
        by_cluster[cluster_of[part["group"]]].append(part["difference"])
    return {c: float(np.mean(v)) for c, v in sorted(by_cluster.items())}


def _percentile_ci(draws: np.ndarray) -> list[float]:
    return [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))]


def analyse(diffs: dict[str, float], curator_of: dict[str, str], seed: int) -> dict[str, Any]:
    """Equal-weight t analysis with cluster, curator-block, leave-one-curator-out and sign-flip checks."""
    clusters = sorted(diffs)
    x = np.array([diffs[c] for c in clusters])
    n = len(x)
    if n < 3:
        raise ValueError("at least three clusters are needed")
    mean, sd = float(x.mean()), float(x.std(ddof=1))
    se = sd / np.sqrt(n)
    tcrit = stats.t.ppf(0.975, n - 1)
    rng = np.random.default_rng(seed)
    boot = x[rng.integers(0, n, size=(RESAMPLES, n))].mean(axis=1)
    curators = sorted({curator_of[c] for c in clusters})
    members = {u: np.array([diffs[c] for c in clusters if curator_of[c] == u]) for u in curators}
    block = np.empty(RESAMPLES)
    for i in range(RESAMPLES):
        picked = rng.integers(0, len(curators), size=len(curators))
        block[i] = np.concatenate([members[curators[j]] for j in picked]).mean()
    loco = [
        float(np.concatenate([m for u, m in members.items() if u != v]).mean()) for v in curators
    ]
    if n <= 15:
        signs = np.array(list(itertools.product((-1, 1), repeat=n)))
    else:
        signs = rng.choice((-1, 1), size=(PERMUTATIONS, n))
    perm = np.abs((signs * x).mean(axis=1)) >= abs(mean) - 1e-12
    q1, q3 = np.percentile(x, [25, 75])
    fence = 1.5 * (q3 - q1)
    return {
        "n": n,
        "curators": len(curators),
        "mean": mean,
        "sd": sd,
        "t_ci95": [float(mean - tcrit * se), float(mean + tcrit * se)],
        "t_p": float(2 * stats.t.sf(abs(mean / se), n - 1)) if se > 0 else 1.0,
        "bootstrap_ci95": _percentile_ci(boot),
        "curator_block_ci95": _percentile_ci(block),
        "loco_range": [min(loco), max(loco)],
        "permutation_p": float(perm.mean()),
        "median": float(np.median(x)),
        "outliers": [c for c, v in zip(clusters, x) if v < q1 - fence or v > q3 + fence],
        "seed": seed,
    }


def sizing(sd: float, n: int) -> dict[str, Any]:
    """Registered D-04/D-15 planning: ratio = max(floor, upper SD endpoint at n_eff), by design effect."""
    n_eff = max(2, int(np.floor(n / PILOT_DESIGN_EFFECT)))
    upper = tf.effective_sd_interval(n, PILOT_DESIGN_EFFECT)[1]
    ratio = max(RATIO_FLOOR, upper)
    return {
        "sd": sd,
        "n": n,
        "n_eff": n_eff,
        "upper_ratio": float(upper),
        "ratio": float(ratio),
        "delta": DELTA,
        "by_design_effect": [
            {
                "design_effect": de,
                "clusters": tf.paired_sources(sd * ratio, DELTA, design_effect=de),
            }
            for de in DESIGN_EFFECTS
        ],
        "sensitivity": [
            {
                "ratio": r,
                "design_effect": de,
                "clusters": tf.paired_sources(sd * r, DELTA, design_effect=de),
            }
            for r in RATIOS
            for de in DESIGN_EFFECTS
        ],
    }


def _read_runs(directory: Path) -> tuple[list[dict[str, Any]], int]:
    runs, failed = [], 0
    for result in sorted(directory.glob("*/result.json")):
        record = json.loads(result.read_text())
        if record.get("status") == "completed":
            runs.append(record)
    failed = len(list(directory.glob("*/failure.json")))
    return runs, failed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument(
        "--mapping", type=Path, required=True, help="clusters: group->cluster, curators"
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=207645263)
    args = parser.parse_args(argv)
    mapping = json.loads(args.mapping.read_text())
    runs, failed = _read_runs(args.runs)
    parts = participations(runs)
    primary = cluster_differences(parts, mapping["clusters"])
    pooled = cluster_differences(parts, mapping["clusters"], protocols=None)
    report: dict[str, Any] = {
        "failed_runs": failed,
        "completed_runs": len(runs),
        "participations": {
            "total": len(parts),
            "incomplete": sum(not p["complete"] for p in parts),
            "items": parts,
        },
        "cluster_differences_primary": primary,
        "primary": analyse(primary, mapping["curators"], args.seed) if len(primary) >= 3 else None,
        "pooled_secondary": analyse(pooled, mapping["curators"], args.seed)
        if len(pooled) >= 3
        else None,
    }
    if len(primary) < 3:
        report["primary"] = {"n": len(primary), "note": "fewer than three clusters"}
    else:
        report["sizing"] = sizing(report["primary"]["sd"], len(primary))
    args.output.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
