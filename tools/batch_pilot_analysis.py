"""Estimation step of the batch-level variance pilot (design addendum of 2026-12-19).

Reads the per-group result files, takes the clean-reference arm, averages recall over the
registered mechanism-severity cells per source and detector, and reports the primary and secondary
paired contrasts, the between-source SD with its interval, the confirmatory size it implies, the
variance components, the achieved false-alert rate and the planned sensitivity analyses. It ranks
no detector and decides nothing beyond the registered rule.

    python -m tools.batch_pilot_analysis --results <dir> --plan <pilot_plan.json> \\
        --readiness <readiness.json> --out <file>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import batch_statistics as bs  # noqa: E402
import target_framework as tf  # noqa: E402

PRIMARY = ("constraint_rules", "isolation_forest")
SECONDARY = (
    ("constraint_rules", "volume_freshness"),
    ("constraint_rules", "distribution_distance"),
)
DETECTORS = ("constraint_rules", "isolation_forest", "volume_freshness", "distribution_distance")
DELTA, ALPHA, POWER = 0.05, 0.05, 0.80


def cells(arm: dict[str, Any], metric: str) -> np.ndarray:
    """Detector x (mechanism, severity) values of one arm, in a fixed order."""
    out = []
    for detector in DETECTORS:
        by_mechanism = arm["results"][detector]
        out.append(
            [
                by_mechanism[m][lv][metric]
                for m in sorted(by_mechanism)
                for lv in sorted(by_mechanism[m])
            ]
        )
    return np.array(out, dtype=float)


def _contrast(y: np.ndarray, clusters: list[str], first: str, second: str, seed: int) -> dict:
    a, b = DETECTORS.index(first), DETECTORS.index(second)
    per_source = y[:, a].mean(axis=1) - y[:, b].mean(axis=1)
    sigma = float(per_source.std(ddof=1))
    low, high = tf.effective_sd_interval(len(per_source))
    needed = lambda s: tf.paired_sources(s, DELTA, ALPHA, POWER) if s > 0 else 2  # noqa: E731
    return {
        "bootstrap": bs.cluster_bootstrap(per_source, clusters, seed),
        "p_t": float(stats.ttest_1samp(per_source, 0.0).pvalue),
        "required_sources_at_sigma_hat": needed(sigma),
        "required_sources_at_sigma_upper": needed(sigma * high),
        "sigma_hat": sigma,
        "sigma_interval": [sigma * low, sigma * high],
        "sources": len(per_source),
    }


def analyse(
    results: Path, plan: dict, category_of: dict[str, str], clusters_left: int, seed: int
) -> dict[str, Any]:
    files = {p.stem: json.loads(p.read_text()) for p in sorted(results.glob("*.json"))}
    groups = sorted(set(plan["pilot"]) & set(files))
    arm = {g: files[g]["arms"]["clean_reference"] for g in groups}
    y = np.stack([cells(arm[g], "recall") for g in groups])
    far = np.stack([cells(arm[g], "false_alert_rate") for g in groups])
    clusters = list(groups)  # no linked set falls inside the panel (checked below)
    fresh = [i for i, g in enumerate(groups) if g not in plan["exposed"]]
    primary = _contrast(y, clusters, *PRIMARY, seed)
    rule = primary["required_sources_at_sigma_upper"]
    diff = y[:, DETECTORS.index(PRIMARY[0])] - y[:, DETECTORS.index(PRIMARY[1])]
    by_category: dict[str, list[int]] = {}
    for i, g in enumerate(groups):
        by_category.setdefault(category_of.get(g, "unknown"), []).append(i)
    secondary = {f"{a}|{b}": _contrast(y, clusters, a, b, seed) for a, b in SECONDARY}
    # post hoc: the same primary contrast on threshold-free scores, so it does not depend on the
    # alert threshold each detector ends up with
    threshold_free = {
        metric: _contrast(
            np.stack([cells(arm[g], metric) for g in groups]), clusters, *PRIMARY, seed
        )
        for metric in ("roc_auc", "ap")
    }
    adjusted = tf.holm_adjust([v["p_t"] for v in secondary.values()])
    for value, p in zip(secondary.values(), adjusted, strict=True):
        value["p_holm"] = p
    return {
        "achieved_false_alert_rate": {d: float(far[:, i].mean()) for i, d in enumerate(DETECTORS)},
        "clusters_left_for_confirmation": clusters_left,
        "decision": {
            "confirmatory_supported": bool(rule <= clusters_left),
            "required_sources_at_sigma_upper": rule,
            "rule": "required size at the upper end of the sigma interval <= clusters left",
        },
        "icc_within_source_primary_cells": bs.icc_oneway(diff),
        "primary": primary,
        "primary_without_exposed_groups": _contrast(
            y[fresh], [clusters[i] for i in fresh], *PRIMARY, seed
        ),
        "secondary": secondary,
        "sensitivity": {
            "category_balanced_mean": float(
                np.mean([diff[idx].mean() for idx in by_category.values()])
            ),
            "leave_one_category_out": {
                c: _contrast(
                    y[[i for i in range(len(groups)) if i not in idx]],
                    [groups[i] for i in range(len(groups)) if i not in idx],
                    *PRIMARY,
                    seed,
                )["sigma_hat"]
                for c, idx in by_category.items()
                if len(idx) < len(groups) - 1
            },
        },
        "sources": groups,
        "threshold_free_post_hoc": threshold_free,
        "variance_components": bs.variance_components(y),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    for name in ("results", "plan", "readiness", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20261121)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text())
    ready = json.loads(args.readiness.read_text())["ready_groups"]
    category_of = {g: c for c, gs in ready.items() for g in gs}
    result = analyse(args.results, plan, category_of, plan["clusters"]["holdout"], args.seed)
    args.out.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
