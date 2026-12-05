"""Exploratory common-budget rank fusion over stored per-unit detector scores (study F1).

Registered in ``verification/studies/exploratory_fusion_f1_2026-12-05.md``; the analysis refuses
to run when that document differs from the frozen hash. No detector is re-run: stored
``scores.csv`` and ``ground_truth.json`` are re-ranked. The provenance cluster is the unit of
inference; operators and severities are never pooled.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pilot_analysis as pa
from paired_inference import holm
from scipy.stats import rankdata

REGISTRATION_SHA256 = "07f2c59c62a9328e53264e73eadd76e9e10bd87fffeee2129acefeb0732e5499"
RULES = ("zscore", "iqr")
ML = ("iforest", "hbos", "ecod", "copod", "pca", "knn", "lof")
C_PRIMARY = 60
C_SENSITIVITY = (10, 100)
ArmKey = tuple[str, str, float, str]


def _sha(unit: str) -> str:
    return hashlib.sha256(unit.encode()).hexdigest()


def _tie_position(units: pd.Index) -> np.ndarray:
    """Position of each unit in the registered tie order (SHA-256 of the identifier)."""
    order = np.argsort(np.array([_sha(str(u)) for u in units]), kind="stable")
    position = np.empty(len(units), dtype=np.int64)
    position[order] = np.arange(len(units))
    return position


def _top_index(values: np.ndarray, tie: np.ndarray, k: int) -> np.ndarray:
    return np.lexsort((tie, -values))[: max(0, k)]


def average_ranks(scores: pd.Series) -> pd.Series:
    """Rank 1 = highest score; units with identical scores share the mean rank of their block."""
    return pd.Series(rankdata(-scores.to_numpy(float), method="average"), index=scores.index)


def rrf_scores(members: list[pd.Series], c: int = C_PRIMARY) -> pd.Series:
    """Reciprocal-rank fusion: the sum over members of 1 / (c + rank)."""
    total = None
    for member in members:
        term = 1.0 / (c + average_ranks(member))
        total = term if total is None else total + term
    return total


def order(scores: pd.Series) -> pd.Index:
    """Units from most to least anomalous; ties by the registered SHA-256 key."""
    tie = _tie_position(scores.index)
    return scores.index[np.lexsort((tie, -scores.to_numpy(float)))]


def alerts(scores: pd.Series, k: int) -> list[str]:
    if scores.isna().any():
        raise ValueError("a missing score is not a score")
    return [str(u) for u in order(scores)[: max(0, k)]]


def recall(found: list[str], truth: list[str]) -> float:
    if not truth:
        raise ValueError("recall needs at least one positive unit")
    return len(set(found) & set(truth)) / len(set(truth))


def complementarity(
    rule_alerts: list[str], ml_alerts: list[str], truth: list[str]
) -> dict[str, int]:
    rule, ml, injected = set(rule_alerts) & set(truth), set(ml_alerts) & set(truth), set(truth)
    return {
        "both": len(rule & ml),
        "rule_only": len(rule - ml),
        "ml_only": len(ml - rule),
        "neither": len(injected - rule - ml),
    }


def pair_name(rule: str, ml: str) -> str:
    return f"{rule}+{ml}"


def evaluate_participation(
    scores: dict[str, pd.Series], truth: list[str], k: int, c: int = C_PRIMARY
) -> dict[str, Any]:
    """Singles, the 14 rule x ML pairs, the family fusions, and budget and constant sensitivity."""
    units = scores[RULES[0]].index
    aligned = {d: scores[d].reindex(units).to_numpy(float) for d in RULES + ML}
    if any(np.isnan(v).any() for v in aligned.values()):
        raise ValueError("a missing score is not a score")
    tie = _tie_position(units)
    names = np.array([str(u) for u in units])
    ranks = {d: rankdata(-v, method="average") for d, v in aligned.items()}
    n, injected = len(units), len(set(truth))

    def fuse(members: tuple[str, ...], constant: int) -> np.ndarray:
        return sum(1.0 / (constant + ranks[m]) for m in members)

    def top(values: np.ndarray, budget: int) -> list[str]:
        return names[_top_index(values, tie, budget)].tolist()

    def pair_metrics(rule: str, ml: str, budget: int) -> dict[str, Any]:
        a, b = top(aligned[rule], budget), top(aligned[ml], budget)
        fused = top(fuse((rule, ml), c), budget)
        union = set(a) | set(b)
        return {
            "fusion": recall(fused, truth),
            "rule": recall(a, truth),
            "ml": recall(b, truth),
            "union": recall(list(union), truth),
            "union_size": len(union),
            **complementarity(a, b, truth),
        }

    budgets = {"half": max(1, k // 2), "k": k, "double": min(2 * k, n)}
    record: dict[str, Any] = {
        "k": k,
        "units": n,
        "positives": injected,
        "max_recall": min(1.0, k / injected),
        "singles": {d: recall(top(aligned[d], k), truth) for d in RULES + ML},
        "budgets": {
            label: {
                "k": budget,
                "pairs": {
                    pair_name(r, m): pair_metrics(r, m, budget)
                    for r, m in itertools.product(RULES, ML)
                },
            }
            for label, budget in budgets.items()
        },
    }
    record["pairs"] = record["budgets"]["k"]["pairs"]
    record["families"] = {}
    for label, members in (("rule", RULES), ("ml", ML), ("all", RULES + ML)):
        record["families"][label] = {
            "fusion": recall(top(fuse(members, c), k), truth),
            "members_mean": float(np.mean([record["singles"][m] for m in members])),
        }
    record["c_sensitivity"] = {
        str(constant): {
            pair_name(r, m): recall(top(fuse((r, m), constant), k), truth)
            for r, m in itertools.product(RULES, ML)
        }
        for constant in C_SENSITIVITY
    }
    return record


def read_scores(directory: Path) -> pd.Series:
    with (directory / "scores.csv").open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    return pd.Series({row["unit"]: float(row["score"]) for row in rows})


def arm_of(config: dict[str, Any]) -> ArmKey:
    return (
        config["protocol"],
        config.get("operator", "registered"),
        float(config.get("severity", 0.0)),
        config.get("preprocessing", "pooled"),
    )


def load_participations(
    directories: list[Path],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], int]:
    """Complete participation-arms (all nine detectors), incomplete ones, alert mismatches.

    A mismatch is a run whose stored alert set differs from the top k of its stored scores under the
    registered tie rule; the study requires none.
    """
    grouped: dict[tuple[str, ArmKey, int], dict[str, Any]] = {}
    mismatches = 0
    for directory in directories:
        for result in sorted(directory.glob("*/result.json")):
            record = json.loads(result.read_text())
            if record.get("status") != "completed":
                continue
            config = record["config"]
            detail = json.loads((result.parent / "ground_truth.json").read_text())
            if set(map(str, detail["alerts"])) != set(
                alerts(read_scores(result.parent), record["k"])
            ):
                mismatches += 1
            key = (config["groups"][0], arm_of(config), config["seed"])
            entry = grouped.setdefault(
                key,
                {
                    "group": key[0],
                    "arm": key[1],
                    "seed": key[2],
                    "k": record["k"],
                    "truth": [str(u) for u in detail["truth"]],
                    "runs": {},
                    "runtime": {},
                },
            )
            if config["detector"] in entry["runs"]:
                raise ValueError(f"duplicate completed run for {key} {config['detector']}")
            entry["runs"][config["detector"]] = result.parent
            entry["runtime"][config["detector"]] = record["runtime"]
    complete, incomplete = [], []
    for key in sorted(grouped, key=str):
        entry = grouped[key]
        missing = [d for d in RULES + ML if d not in entry["runs"]]
        if missing:
            incomplete.append({"group": entry["group"], "arm": entry["arm"], "missing": missing})
        else:
            complete.append(entry)
    return complete, incomplete, mismatches


def cluster_values(parts: list[dict[str, Any]], arm: ArmKey, value) -> dict[str, float]:
    """Mean over a cluster's participations of a per-participation value."""
    by_cluster: dict[str, list[float]] = defaultdict(list)
    for part in parts:
        if part["arm"] == arm:
            by_cluster[part["cluster"]].append(value(part["record"]))
    return {c: float(np.mean(v)) for c, v in sorted(by_cluster.items())}


def _mean_pairs(record: dict[str, Any], fn) -> float:
    return float(np.mean([fn(p) for p in record["pairs"].values()]))


def cluster_contrasts(parts: list[dict[str, Any]], arm: ArmKey, member: str) -> dict[str, float]:
    """Fusion minus its rule (``rule``) or ML (``ml``) member, per cluster."""
    return cluster_values(parts, arm, lambda r: _mean_pairs(r, lambda p: p["fusion"] - p[member]))


def selected_member(means: dict[str, tuple[float, float]], cluster: str) -> str | None:
    """Member with the higher mean recall over the *other* clusters; None if undecidable."""
    others = [v for c, v in means.items() if c != cluster]
    if not others:
        return None
    rule, ml = np.mean([v[0] for v in others]), np.mean([v[1] for v in others])
    if abs(rule - ml) < 1e-12:
        return None
    return "rule" if rule > ml else "ml"


def selected_contrasts(parts: list[dict[str, Any]], arm: ArmKey) -> dict[str, float]:
    """Fusion minus the leave-one-cluster-out selected member, averaged over pairs per cluster."""
    pairs = [pair_name(r, m) for r, m in itertools.product(RULES, ML)]
    per_pair: dict[str, dict[str, float]] = {}
    for pair in pairs:
        fusion = cluster_values(parts, arm, lambda r, p=pair: r["pairs"][p]["fusion"])
        rule = cluster_values(parts, arm, lambda r, p=pair: r["pairs"][p]["rule"])
        ml = cluster_values(parts, arm, lambda r, p=pair: r["pairs"][p]["ml"])
        means = {c: (rule[c], ml[c]) for c in rule}
        chosen = {c: selected_member(means, c) for c in means}
        per_pair[pair] = {
            c: fusion[c] - (rule[c] if chosen[c] == "rule" else ml[c])
            for c in means
            if chosen[c] is not None
        }
    clusters = sorted({c for v in per_pair.values() for c in v})
    return {c: float(np.mean([v[c] for v in per_pair.values() if c in v])) for c in clusters}


def infer(values: dict[str, float], curator_of: dict[str, str], seed: int) -> dict[str, Any] | None:
    return pa.analyse(values, curator_of, seed) if len(values) >= 3 else None


def verify_registration(path: Path, expected: str = REGISTRATION_SHA256) -> str:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != expected:
        raise SystemExit(
            f"registration {path} has sha256 {digest}, expected {expected}: the study is frozen"
        )
    return digest


def _cost(parts: list[dict[str, Any]]) -> dict[str, Any]:
    """Estimated fusion cost from member runs (not an end-to-end measurement)."""
    seconds = [{d: p["runtime"][d]["seconds"] for d in RULES + ML} for p in parts]
    rss = [{d: p["runtime"][d]["peak_rss_mb"] for d in RULES + ML} for p in parts]
    out: dict[str, Any] = {}
    for label, members in (
        ("pair_mean", None),
        ("rule_family", RULES),
        ("ml_family", ML),
        ("all_nine", RULES + ML),
    ):
        if members is None:
            totals = [
                np.mean([s[r] + s[m] for r, m in itertools.product(RULES, ML)]) for s in seconds
            ]
            peaks = [
                np.mean([max(x[r], x[m]) for r, m in itertools.product(RULES, ML)]) for x in rss
            ]
        else:
            totals = [sum(s[m] for m in members) for s in seconds]
            peaks = [max(x[m] for m in members) for x in rss]
        out[label] = {
            "median_seconds": float(np.median(totals)),
            "median_peak_rss_mb": float(np.median(peaks)),
        }
    out["single_median_seconds"] = {
        d: float(np.median([s[d] for s in seconds])) for d in RULES + ML
    }
    return out


def _mean_of_clusters(values: dict[str, float]) -> float:
    return float(np.mean(list(values.values())))


def _budget_pairs(budget: str):
    """Accessor of one budget's pair metrics, shaped like a record for ``_mean_pairs``."""

    def pairs(record: dict[str, Any]) -> dict[str, Any]:
        return {"pairs": record["budgets"][budget]["pairs"]}

    return pairs


def _with_analysis(
    values: dict[str, float], curator_of: dict[str, str], seed: int
) -> dict[str, Any]:
    return {"by_cluster": values, "analysis": infer(values, curator_of, seed)}


def _arm_report(
    parts: list[dict[str, Any]],
    arm: ArmKey,
    curator_of: dict[str, str],
    seed: int,
) -> dict[str, Any]:
    in_arm = [p for p in parts if p["arm"] == arm]

    def contrast(fn) -> dict[str, Any]:
        return _with_analysis(cluster_values(parts, arm, fn), curator_of, seed)

    def family(name: str) -> dict[str, Any]:
        def gain(r: dict[str, Any]) -> float:
            return r["families"][name]["fusion"] - r["families"][name]["members_mean"]

        return contrast(gain)

    def budget_gain(budget: str, member: str) -> float:
        accessor = _budget_pairs(budget)
        values = cluster_values(
            parts,
            arm,
            lambda r: _mean_pairs(accessor(r), lambda p: p["fusion"] - p[member]),
        )
        return _mean_of_clusters(values)

    def share(key: str) -> float:
        values = cluster_values(
            parts, arm, lambda r: _mean_pairs(r, lambda p: p[key] / r["positives"])
        )
        return _mean_of_clusters(values)

    def double_mean(key: str) -> float:
        accessor = _budget_pairs("double")
        values = cluster_values(parts, arm, lambda r: _mean_pairs(accessor(r), lambda p: p[key]))
        return _mean_of_clusters(values)

    def c_mean(constant: int) -> float:
        values = cluster_values(
            parts,
            arm,
            lambda r: float(np.mean(list(r["c_sensitivity"][str(constant)].values()))),
        )
        return _mean_of_clusters(values)

    return {
        "participations": len(in_arm),
        "clusters": sorted({p["cluster"] for p in in_arm}),
        "units_and_k_by_cluster": {
            p["cluster"]: {
                "units": p["record"]["units"],
                "k": p["record"]["k"],
                "max_recall": p["record"]["max_recall"],
            }
            for p in in_arm
        },
        "co_primary": {
            "fusion_minus_rule": _with_analysis(
                cluster_contrasts(parts, arm, "rule"), curator_of, seed
            ),
            "fusion_minus_ml": _with_analysis(
                cluster_contrasts(parts, arm, "ml"), curator_of, seed
            ),
        },
        "secondary": {
            "fusion_minus_member_average": contrast(
                lambda r: _mean_pairs(r, lambda p: p["fusion"] - (p["rule"] + p["ml"]) / 2),
            ),
            "fusion_minus_best_member_in_hindsight_oracle": contrast(
                lambda r: _mean_pairs(r, lambda p: p["fusion"] - max(p["rule"], p["ml"])),
            ),
            "fusion_minus_leave_one_cluster_out_member": _with_analysis(
                selected_contrasts(parts, arm), curator_of, seed
            ),
        },
        "family_fusions_minus_members_mean": {name: family(name) for name in ("rule", "ml", "all")},
        "complementarity_share_of_injected": {
            key: share(key) for key in ("both", "rule_only", "ml_only", "neither")
        },
        "budget_sensitivity_mean_over_clusters": {
            budget: {
                "fusion_minus_rule": budget_gain(budget, "rule"),
                "fusion_minus_ml": budget_gain(budget, "ml"),
            }
            for budget in ("half", "k", "double")
        },
        "budget_double_reference": {
            "union_recall": double_mean("union"),
            "fusion_recall": double_mean("fusion"),
        },
        "c_sensitivity_fusion_recall_mean_over_clusters": {
            str(constant): c_mean(constant) for constant in C_SENSITIVITY
        },
        "cost_estimate": _cost(in_arm),
        "fusion_step_median_seconds": float(
            np.median([p["record"]["evaluation_seconds"] for p in in_arm])
        ),
    }


def report(parts: list[dict[str, Any]], curator_of: dict[str, str], seed: int) -> dict[str, Any]:
    arm_reports: dict[str, Any] = {}
    p_values: list[tuple[str, str, float]] = []
    for arm in sorted({p["arm"] for p in parts}):
        label = "|".join(str(x) for x in arm)
        arm_reports[label] = _arm_report(parts, arm, curator_of, seed)
        for name, block in arm_reports[label]["co_primary"].items():
            if block["analysis"] is not None:
                p_values.append((label, name, block["analysis"]["permutation_p"]))
    adjusted = holm([p for _, _, p in p_values]) if p_values else []
    for (label, name, _), value in zip(p_values, adjusted, strict=True):
        arm_reports[label]["co_primary"][name]["analysis"]["holm_p"] = float(value)
    return {"arms": arm_reports, "holm_family_size": len(p_values)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=Path, action="append", required=True)
    parser.add_argument("--mapping", type=Path, required=True)
    parser.add_argument("--registration", type=Path, required=True)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=207645263)
    args = parser.parse_args(argv)
    digest = verify_registration(args.registration)
    mapping = json.loads(args.mapping.read_text())
    complete, incomplete, mismatches = load_participations(args.runs)
    if mismatches:
        raise SystemExit(f"{mismatches} stored alert sets differ from the registered rule")
    parts = []
    for part in complete:
        scores = {d: read_scores(path) for d, path in part["runs"].items()}
        started = time.perf_counter()
        record = evaluate_participation(scores, part["truth"], part["k"])
        record["evaluation_seconds"] = time.perf_counter() - started
        parts.append(
            {
                "cluster": mapping["clusters"][part["group"]],
                "arm": part["arm"],
                "runtime": part["runtime"],
                "record": record,
            }
        )
    out = {
        "study": "exploratory-fusion-f1-2026-12-05",
        "registration_sha256": digest,
        "manifest_sha256": hashlib.sha256(args.manifest.read_bytes()).hexdigest()
        if args.manifest
        else None,
        "stored_alert_mismatches": mismatches,
        "participation_arms": len(parts),
        "incomplete": incomplete,
        **report(parts, mapping["curators"], args.seed),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
