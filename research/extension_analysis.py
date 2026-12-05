"""Extension analysis: one-curator contrasts, recurrence against an earlier study, pooling.

For an exploratory study that repeats an earlier design on new clusters (E3 after E1). The
provenance cluster is the unit; arms are never pooled across operators or severities.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import campaign_analysis as ca
import numpy as np
import pilot_analysis as pa

CURATOR_KEYS = ("curator_block_ci95", "loco_range", "curators")


def single_curator_reports(
    runs: list[dict[str, Any]], cluster_of: dict[str, str], seed: int
) -> dict[ca.ArmKey, dict[str, Any]]:
    """Arm reports for a one-curator study; curator-based checks are undefined and dropped."""
    curator_of = {cluster: cluster for cluster in set(cluster_of.values())}
    reports = ca.arm_reports(runs, cluster_of, curator_of, seed)
    for report in reports.values():
        if report["analysis"] is not None:
            for key in CURATOR_KEYS:
                report["analysis"].pop(key, None)
    return reports


def recurrence(new: dict[str, float], old: dict[str, float], seed: int) -> dict[str, Any] | None:
    """Difference of the cluster means of two independent cluster sets, bootstrap interval."""
    if len(new) < 2 or len(old) < 2:
        return None
    a, b = np.array(list(new.values())), np.array(list(old.values()))
    rng = np.random.default_rng(seed)
    draws = a[rng.integers(0, len(a), (pa.RESAMPLES, len(a)))].mean(axis=1) - b[
        rng.integers(0, len(b), (pa.RESAMPLES, len(b)))
    ].mean(axis=1)
    return {
        "n_new": len(a),
        "n_old": len(b),
        "mean_new": float(a.mean()),
        "mean_old": float(b.mean()),
        "difference": float(a.mean() - b.mean()),
        "bootstrap_ci95": [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))],
        "same_sign": bool(a.mean() * b.mean() > 0),
        "seed": seed,
    }


def pooled(
    first: dict[str, float], second: dict[str, float], curator_of: dict[str, str], seed: int
) -> dict[str, Any] | None:
    """Cluster-level inference over two disjoint cluster sets with their real curators."""
    overlap = sorted(set(first) & set(second))
    if overlap:
        raise ValueError(f"clusters in both studies: {overlap}")
    values = {**first, **second}
    return pa.analyse(values, curator_of, seed) if len(values) >= 3 else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--new", type=Path, action="append", required=True)
    parser.add_argument("--old", type=Path, action="append", required=True)
    parser.add_argument("--new-mapping", type=Path, required=True)
    parser.add_argument("--old-mapping", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=207645263)
    args = parser.parse_args(argv)
    new_map = json.loads(args.new_mapping.read_text())
    old_map = json.loads(args.old_mapping.read_text())
    new_runs = [run for directory in args.new for run in ca.load_runs(directory)]
    old_runs = [run for directory in args.old for run in ca.load_runs(directory)]
    new_reports = single_curator_reports(new_runs, new_map["clusters"], args.seed)
    old_reports = ca.arm_reports(old_runs, old_map["clusters"], old_map["curators"], args.seed)
    curators = {**old_map["curators"], **new_map["curators"]}
    arms: dict[str, Any] = {}
    for arm in sorted(set(new_reports) & set(old_reports)):
        new_diffs, old_diffs = new_reports[arm]["differences"], old_reports[arm]["differences"]
        arms["|".join(str(x) for x in arm)] = {
            "new": new_reports[arm],
            "old": old_reports[arm],
            "recurrence": recurrence(new_diffs, old_diffs, args.seed),
            "pooled": pooled(new_diffs, old_diffs, curators, args.seed),
        }
    out = {
        "arms": arms,
        "new_study_curators": sorted(set(new_map["curators"].values())),
        "seed": args.seed,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
