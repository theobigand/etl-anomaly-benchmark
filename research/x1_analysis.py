"""Study X1: descriptor, diversity, influence and stability analysis (exploratory, post hoc).

Plan: verification/studies/exploratory_x1_descriptor_stability_plan_2026-12-11.md (registered
before any analysis). Inputs are only the committed per-cluster contrasts (rule minus ML recall at
the registered alert budget) and committed registry metadata. No detector is run, no label is read
and no reserved cluster is touched. An arm with fewer than MIN_CLUSTERS clusters is described, never
modelled.
"""

from __future__ import annotations

import csv
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats

SEED = 20261211
RESAMPLES = 2000
MIN_CLUSTERS = 30
MIN_LEVEL = 5

EVIDENCE = "verification/evidence"
E3_DIR = f"{EVIDENCE}/exploratory-e3-new-clusters-2026-12-05/analysis"
E3_REPORT = f"{E3_DIR}/extension_report_e3_2026-12-05.json"


def holm(pvalues: dict[str, float]) -> dict[str, float]:
    """Holm step-down adjusted p-values, monotone and capped at one."""
    ordered = sorted(pvalues.items(), key=lambda item: item[1])
    m = len(ordered)
    adjusted: dict[str, float] = {}
    running = 0.0
    for rank, (key, p) in enumerate(ordered):
        running = max(running, min(1.0, (m - rank) * p))
        adjusted[key] = running
    return adjusted


def inverse_simpson(labels: list[str]) -> float:
    """Effective number of categories: 1 / sum of squared shares."""
    counts = Counter(labels)
    total = sum(counts.values())
    return 1.0 / sum((c / total) ** 2 for c in counts.values()) if total else 0.0


def kish_effective_n(weights: list[float]) -> float:
    total = sum(weights)
    squares = sum(w * w for w in weights)
    return total * total / squares if squares else 0.0


def spearman_bootstrap(x: list[float], y: list[float], seed: int = SEED) -> dict[str, Any]:
    """Spearman rho with a percentile interval from a cluster bootstrap."""
    xs, ys = np.asarray(x, float), np.asarray(y, float)
    if len(xs) < 3 or np.ptp(xs) == 0 or np.ptp(ys) == 0:
        return {"n": len(xs), "rho": None, "p": None, "ci95": None}
    result = stats.spearmanr(xs, ys)
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(RESAMPLES):
        pick = rng.integers(0, len(xs), len(xs))
        if np.ptp(xs[pick]) == 0 or np.ptp(ys[pick]) == 0:
            continue
        draws.append(stats.spearmanr(xs[pick], ys[pick]).statistic)
    ci = [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))] if draws else None
    return {"n": len(xs), "rho": float(result.statistic), "p": float(result.pvalue), "ci95": ci}


def influence(contrasts: dict[str, float], curator_of: dict[str, str]) -> dict[str, Any]:
    """Sign and mean of the arm after removing each curator and each single cluster."""
    values = list(contrasts.values())
    full = float(np.mean(values))

    def mean_without(keys: set[str]) -> float | None:
        kept = [v for k, v in contrasts.items() if k not in keys]
        return float(np.mean(kept)) if kept else None

    by_cluster = [m for k in contrasts if (m := mean_without({k})) is not None]
    curators = sorted(set(curator_of.get(k, k) for k in contrasts))
    by_curator = {
        c: mean_without({k for k in contrasts if curator_of.get(k, k) == c}) for c in curators
    }
    means = [m for m in by_curator.values() if m is not None]
    sign = math.copysign(1.0, full) if full else 0.0
    return {
        "mean": full,
        "leave_one_cluster_out_range": [min(by_cluster), max(by_cluster)],
        "leave_one_curator_out_range": [min(means), max(means)],
        "sign_survives_every_removal": all(
            math.copysign(1.0, m) == sign for m in by_cluster + means
        ),
        "largest_curator_share": max(Counter(curator_of.get(k, k) for k in contrasts).values())
        / len(contrasts),
    }


def selector_regret(
    contrasts: dict[str, float], feature: dict[str, float], curator_of: dict[str, str]
) -> dict[str, Any]:
    """Leave-one-curator-out regret of a one-threshold rule on one label-free descriptor.

    Regret of choosing a family is the contrast gap to the better family: choosing ML costs
    max(c, 0), choosing rules costs max(-c, 0). The rule picks the family that wins on the majority
    of the training clusters on each side of the best training threshold.
    """
    keys = [k for k in contrasts if k in feature]
    if len(keys) < MIN_CLUSTERS:
        return {
            "evaluated": False,
            "reason": f"fewer than {MIN_CLUSTERS} clusters with the descriptor",
        }

    def fit(train: list[str]) -> tuple[float, int, int]:
        xs = sorted(feature[k] for k in train)
        best = (len(train) + 1, xs[0], 1, 1)
        for lo, hi in zip(xs, xs[1:], strict=False):
            cut = (lo + hi) / 2
            left = [contrasts[k] for k in train if feature[k] <= cut]
            right = [contrasts[k] for k in train if feature[k] > cut]
            pick_l = 1 if np.mean(left) >= 0 else -1
            pick_r = 1 if np.mean(right) >= 0 else -1
            errors = sum(1 for c in left if (c >= 0) != (pick_l > 0)) + sum(
                1 for c in right if (c >= 0) != (pick_r > 0)
            )
            if errors < best[0]:
                best = (errors, cut, pick_l, pick_r)
        return best[1], best[2], best[3]

    def regret(pick: int, c: float) -> float:
        return max(-c, 0.0) if pick > 0 else max(c, 0.0)

    chosen, always_rule, always_ml = [], [], []
    for held in sorted({curator_of.get(k, k) for k in keys}):
        test = [k for k in keys if curator_of.get(k, k) == held]
        train = [k for k in keys if curator_of.get(k, k) != held]
        if len({feature[k] for k in train}) < 2:
            continue
        cut, pick_l, pick_r = fit(train)
        for k in test:
            pick = pick_l if feature[k] <= cut else pick_r
            chosen.append(regret(pick, contrasts[k]))
            always_rule.append(regret(1, contrasts[k]))
            always_ml.append(regret(-1, contrasts[k]))
    return {
        "evaluated": True,
        "n": len(chosen),
        "mean_regret_selector": float(np.mean(chosen)),
        "mean_regret_always_rules": float(np.mean(always_rule)),
        "mean_regret_always_ml": float(np.mean(always_ml)),
    }


def load_arms(root: Path) -> dict[str, dict[str, float]]:
    """Per-arm cluster contrasts: E1 and E3 (disjoint clusters) combined, and E2 alone."""
    arms: dict[str, dict[str, float]] = {}
    e3 = json.loads((root / E3_REPORT).read_text())["arms"]
    for arm, parts in e3.items():
        old, new = parts["old"]["differences"], parts["new"]["differences"]
        if set(old) & set(new):
            raise ValueError(f"E1 and E3 clusters overlap in arm {arm}")
        arms[f"E1+E3|{arm}"] = {**old, **new}
    e2 = json.loads(
        (root / f"{EVIDENCE}/exploratory-e2-structural-2026-12-04/analysis/report.json").read_text()
    )["arms"]
    for arm, body in e2.items():
        arms[f"E2|{arm}"] = dict(body["differences"])
    return arms


def descriptors(root: Path, clusters: set[str]) -> dict[str, dict[str, float]]:
    """Label-free descriptors in committed metadata: units, columns, missing-value flag."""
    out: dict[str, dict[str, float]] = {}
    with (root / f"{EVIDENCE}/coverage/dataset_inventory.csv").open() as handle:
        for row in csv.DictReader(handle):
            if row["id"] in clusters and row["rows"]:
                out[row["id"]] = {
                    "log10_units": math.log10(float(row["rows"])),
                    "columns": float(row["features"]),
                    "has_missing": 1.0 if row["has_missing"] == "True" else 0.0,
                }
    facts = json.loads((root / f"{EVIDENCE}/dataset_registry_v2/readiness_facts.json").read_text())[
        "facts"
    ]
    for name, fact in facts.items():
        if name in clusters and name not in out and fact.get("units"):
            out[name] = {"log10_units": math.log10(float(fact["units"]))}
    return out


def analyse(root: Path, curator_of: dict[str, str]) -> dict[str, Any]:
    arms = load_arms(root)
    report: dict[str, Any] = {
        "evidence_class": "exploratory_post_hoc_not_confirmatory",
        "plan": "verification/studies/exploratory_x1_descriptor_stability_plan_2026-12-11.md",
        "seed": SEED,
        "min_clusters": MIN_CLUSTERS,
        "arms": {},
    }
    families: dict[str, dict[str, float]] = {}
    for name, contrasts in sorted(arms.items()):
        n = len(contrasts)
        entry: dict[str, Any] = {
            "n_clusters": n,
            "mean": float(np.mean(list(contrasts.values()))) if n else None,
            "diversity": {
                "effective_curators": inverse_simpson([curator_of.get(k, k) for k in contrasts])
            },
        }
        if n < MIN_CLUSTERS:
            entry["status"] = f"described only: {n} clusters, fewer than {MIN_CLUSTERS}"
        else:
            entry["status"] = "modelled"
            entry["influence"] = influence(contrasts, curator_of)
            desc = descriptors(root, set(contrasts))
            entry["descriptor_coverage"] = len(desc)
            entry["moderators"] = {}
            for feature in ("log10_units", "columns", "has_missing"):
                have = [k for k in contrasts if k in desc and feature in desc[k]]
                if len(have) < MIN_CLUSTERS:
                    entry["moderators"][feature] = {
                        "status": f"not estimated: descriptor known for {len(have)} of {n} clusters"
                    }
                    continue
                res = spearman_bootstrap(
                    [desc[k][feature] for k in have], [contrasts[k] for k in have]
                )
                entry["moderators"][feature] = res
                if res["p"] is not None:
                    families.setdefault(name, {})[feature] = res["p"]
            entry["selector"] = {
                f: selector_regret(
                    contrasts,
                    {k: v[f] for k, v in desc.items() if f in v},
                    curator_of,
                )
                for f in ("log10_units",)
            }
        report["arms"][name] = entry
    for name, family in families.items():
        for feature, adjusted in holm(family).items():
            report["arms"][name]["moderators"][feature]["holm_p"] = adjusted
    return report


def curators_of(root: Path) -> dict[str, str]:
    """Curator of each cluster from the registered mappings (default: the cluster itself)."""
    mapping: dict[str, str] = {}
    for study in sorted((root / EVIDENCE).glob("exploratory-*/group_cluster_mapping.json")):
        mapping.update(json.loads(study.read_text()).get("curators", {}))
    return mapping


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("verification/studies/exploratory_x1_report_2026-12-11.json"),
    )
    args = parser.parse_args(argv)
    report = analyse(args.root, curators_of(args.root))
    (args.root / args.output).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    modelled = sum(1 for a in report["arms"].values() if a["status"] == "modelled")
    print(f"{len(report['arms'])} arms, {modelled} modelled -> {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
