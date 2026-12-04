"""Pilot analysis of real unit-level runs: family means, cluster differences, inference, sizing.

Implements ``verification/pilot_protocol_v1.md``: per-participation recall of the rule family minus
the classical-ML family, averaged per provenance cluster, analysed with an equal-weight Student t
and registered sensitivities, then sized with the D-04 planning rule. Reads completed runs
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
    cells: dict[tuple[str, str, str], dict[str, Any]] = defaultdict(
        lambda: {"rule": [], "ml": [], "ids": set(), "seen": [], "dup": False}
    )
    for run in runs:
        config = run["config"]
        protocol = config["protocol"]
        detector = config["detector"]
        key = (config["groups"][0], config.get("category", ""), protocol)
        cell = cells[key]
        cell["dup"] = cell["dup"] or detector in cell["seen"]
        cell["seen"].append(detector)
        cell["ids"].add(
            (config.get("seed"), run.get("k"), run.get("positives"), run.get("units_scored"))
        )
        if detector in RULE_FAMILY[protocol]:
            cells[key]["rule"].append(run["recall_at_k"])
        elif detector in ML_FAMILY:
            cells[key]["ml"].append(run["recall_at_k"])
    out = []
    for (group, category, protocol), fam in sorted(cells.items()):
        pairing_valid = len(fam["ids"]) == 1 and not fam["dup"]
        complete = bool(fam["rule"]) and bool(fam["ml"]) and pairing_valid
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
                "pairing_valid": pairing_valid,
                "complete": complete,
                "difference": rule - ml if complete else None,
            }
        )
    return out


def attrition(runs: list[dict[str, Any]], scheduled: list[dict[str, Any]]) -> dict[str, Any]:
    """Scheduled versus completed runs, per detector, and participations with no result at all."""
    done = {
        (
            r["config"]["groups"][0],
            r["config"].get("category", ""),
            r["config"]["protocol"],
            r["config"]["detector"],
        )
        for r in runs
    }
    by_detector: dict[str, dict[str, int]] = defaultdict(lambda: {"scheduled": 0, "completed": 0})
    cells: dict[tuple[str, str, str], int] = defaultdict(int)
    for row in scheduled:
        key = (row["group"], row["category"], row["protocol"])
        hit = (*key, row["detector"]) in done
        by_detector[row["detector"]]["scheduled"] += 1
        by_detector[row["detector"]]["completed"] += int(hit)
        cells[key] += int(hit)
    return {
        "scheduled_runs": len(scheduled),
        "completed_runs": sum(d["completed"] for d in by_detector.values()),
        "by_detector": dict(sorted(by_detector.items())),
        "participations_scheduled": len(cells),
        "participations_without_result": sorted([list(k) for k, n in cells.items() if n == 0]),
    }


def bounds(
    parts: list[dict[str, Any]],
    scheduled: list[tuple[str, str, str]],
    cluster_of: dict[str, str],
    protocols: tuple[str, ...] = PRIMARY_PROTOCOLS,
) -> dict[str, float]:
    """Mean cluster difference with every scheduled but incomplete participation set to 0, +1, -1.

    Each cluster's difference is the equal-weight mean over its scheduled participations in the
    primary protocols; the extremes use the largest possible recall difference, 1.
    """
    value = {
        (p["group"], p["category"], p["protocol"]): p["difference"] for p in parts if p["complete"]
    }
    out: dict[str, float] = {}
    for label, fill in (
        ("observed_only", None),
        ("missing_as_zero", 0.0),
        ("missing_as_plus_max", 1.0),
        ("missing_as_minus_max", -1.0),
    ):
        by_cluster: dict[str, list[float]] = defaultdict(list)
        for key in scheduled:
            if key[2] not in protocols:
                continue
            got = value.get(key, fill)
            if got is not None:
                by_cluster[cluster_of[key[0]]].append(got)
        means = [float(np.mean(v)) for v in by_cluster.values()]
        out[label] = float(np.mean(means)) if means else float("nan")
    return out


def fixed_membership_differences(
    runs: list[dict[str, Any]],
    parts: list[dict[str, Any]],
    cluster_of: dict[str, str],
    protocols: tuple[str, ...] = PRIMARY_PROTOCOLS,
) -> dict[str, Any]:
    """Cluster differences with the ML family restricted to members present in every primary cell.

    Removes the confound between compute-driven attrition (large groups lose slow members) and the
    family mean: every participation then compares the rule family with the same ML detectors.
    """
    keep = {
        (p["group"], p["category"], p["protocol"])
        for p in parts
        if p["complete"] and p["protocol"] in protocols
    }
    members: dict[tuple[str, str, str], dict[str, float]] = defaultdict(dict)
    rules: dict[tuple[str, str, str], list[float]] = defaultdict(list)
    for run in runs:
        c = run["config"]
        key = (c["groups"][0], c.get("category", ""), c["protocol"])
        if key not in keep:
            continue
        if c["detector"] in ML_FAMILY:
            members[key][c["detector"]] = run["recall_at_k"]
        elif c["detector"] in RULE_FAMILY[c["protocol"]]:
            rules[key].append(run["recall_at_k"])
    common = set(ML_FAMILY)
    for found in members.values():
        common &= set(found)
    by_cluster: dict[str, list[float]] = defaultdict(list)
    for key in sorted(keep):
        if common and key in members and rules[key]:
            ml = float(np.mean([members[key][d] for d in sorted(common)]))
            by_cluster[cluster_of[key[0]]].append(float(np.mean(rules[key])) - ml)
    return {
        "members": sorted(common),
        "differences": {c: float(np.mean(v)) for c, v in sorted(by_cluster.items())},
    }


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
    """Equal-weight t analysis with cluster, curator-block, leave-one-out and sign-flip checks."""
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
        "outliers": [
            c for c, v in zip(clusters, x, strict=True) if v < q1 - fence or v > q3 + fence
        ],
        "seed": seed,
    }


def sizing(sd: float, n: int) -> dict[str, Any]:
    """Registered D-04/D-15 planning: ratio = max(floor, upper SD endpoint at n_eff)."""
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


def artifact_integrity(directory: Path, exposed: set[str], purpose: str) -> dict[str, Any]:
    """Compare every run with its ledger event, the registered purpose and the exposure ledger."""
    found: dict[str, list[str]] = defaultdict(list)
    runs = sorted(p.parent for p in directory.glob("*/result.json"))
    for run in runs:
        result = json.loads((run / "result.json").read_text())
        config = result["config"]
        event_path = run / "ledger_event.json"
        if not event_path.is_file():
            found["missing_ledger_event"].append(run.name)
            continue
        event = json.loads(event_path.read_text())
        if event.get("config_sha256") != result.get("config_sha256"):
            found["digest"].append(run.name)
        if config.get("purpose") != purpose or event.get("purpose") != purpose:
            found["purpose"].append(run.name)
        if not set(config["groups"]) <= exposed or not set(event.get("groups", [])) <= exposed:
            found["unexposed_group"].append(run.name)
    return {"runs": len(runs), "violations": dict(found)}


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
    parser.add_argument("--exposure-ledger", type=Path)
    parser.add_argument("--schedule", type=Path, help="JSON list of scheduled run rows")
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
    attempts = args.runs / "attempts.jsonl"
    statuses: dict[str, int] = {}
    if attempts.is_file():
        for line in attempts.read_text().splitlines():
            status = json.loads(line)["status"]
            statuses[status] = statuses.get(status, 0) + 1
    if args.exposure_ledger:
        ledger = json.loads(args.exposure_ledger.read_text())
        report["artifact_integrity"] = artifact_integrity(
            args.runs, set(ledger["exposed_groups"]), ledger["purpose"]
        )
    report["attempt_statuses"] = dict(sorted(statuses.items()))
    report["evidence_class"] = "pilot_design_evidence_not_confirmatory"
    fixed = fixed_membership_differences(runs, parts, mapping["clusters"])
    report["fixed_membership"] = {
        "members": fixed["members"],
        "n": len(fixed["differences"]),
        "analysis": analyse(fixed["differences"], mapping["curators"], args.seed)
        if len(fixed["differences"]) >= 3
        else None,
    }
    if args.schedule is not None:
        scheduled = json.loads(args.schedule.read_text())
        report["attrition"] = attrition(runs, scheduled)
        keys = sorted({(r["group"], r["category"], r["protocol"]) for r in scheduled})
        report["bounds"] = bounds(parts, keys, mapping["clusters"])
    if len(primary) < 3:
        report["primary"] = {"n": len(primary), "note": "fewer than three clusters"}
    else:
        report["sizing"] = sizing(report["primary"]["sd"], len(primary))
    args.output.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
