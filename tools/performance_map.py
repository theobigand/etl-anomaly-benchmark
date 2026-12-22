"""Exploratory, post-hoc performance maps (PERFORMANCE_MAP_SPECIFICATION_2026-12-23).

    PYTHONPATH=research:. python tools/performance_map.py --ledger CSV --descriptors JSON \
        --output JSON
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from tools import dataset_descriptors as dd

SEED, RESAMPLES, MIN_CLUSTERS = 20261223, 2000, 8
CORE = ("zscore", "iqr", "iforest", "ecod", "copod", "hbos", "pca", "lof", "knn")
NEURAL = ("autoencoder", "dif", "ae1svm", "vae", "deep_svdd", "lunar")
BREADTH_MECHANISMS = ("registered", "scale", "shift")
MECHANISM_METHODS = (
    "iforest",
    "knn",
    "autoencoder",
    "rules:train_constraints",
    "rules:ge_generic",
)
VARIANTS = ("tuned", "lean", "extended")


def interval(values: np.ndarray) -> dict[str, Any]:
    """Mean over clusters with a 90% cluster bootstrap; no interval below three clusters."""
    n = len(values)
    out: dict[str, Any] = {"clusters": n, "mean": float(values.mean()), "lo90": None, "hi90": None}
    if n >= 3:
        rng = np.random.default_rng(SEED)
        means = values[rng.integers(0, n, (RESAMPLES, n))].mean(axis=1)
        out["lo90"], out["hi90"] = (float(q) for q in np.quantile(means, [0.05, 0.95]))
    return out


def base_runs(ledger: pd.DataFrame) -> pd.DataFrame:
    """Tabular runs with a clean training set and the registered count, labels and split."""
    keep = (
        (ledger["protocol"] == "P-TAB")
        & ~ledger["superseded"]
        & (ledger["prevalence"] == 0)
        & (ledger["contamination"] == 0)
        & (ledger["label_definition"] == "intended")
        & (ledger["profile"] == "registered")
        & ledger["auroc"].notna()
    )
    return ledger[keep]


def per_cluster(runs: pd.DataFrame) -> pd.DataFrame:
    """One value per (cluster, mechanism, method): runs are averaged first."""
    keys = ["cluster", "operator", "method"]
    return runs.groupby(keys, as_index=False)["auroc"].mean()


def complete(values: pd.DataFrame, mechanism: str, methods: Sequence[str]) -> pd.DataFrame:
    """Cluster x method table of one mechanism, only clusters where every method has a value."""
    part = values[(values["operator"] == mechanism) & values["method"].isin(methods)]
    wide = part.pivot(index="cluster", columns="method", values="auroc")
    if not set(methods) <= set(wide.columns):
        return wide.iloc[:0]
    return wide[list(methods)].dropna()


def cells(wide: pd.DataFrame, total: int, minimum: int) -> list[dict[str, Any]]:
    """Per method: ROC area and standing against the mean of the compared methods."""
    if len(wide) < minimum:
        return []
    standing = wide.sub(wide.mean(axis=1), axis=0)
    return [
        {
            "method": method,
            "auroc": interval(wide[method].to_numpy()),
            "standing": interval(standing[method].to_numpy()),
            "clusters_dropped": total - len(wide),
        }
        for method in wide.columns
    ]


def thirds(values: pd.Series) -> pd.Series:
    """low / middle / high by rank; ties keep their order of appearance."""
    ranks = values.rank(method="first")
    return pd.cut(ranks, [0, len(ranks) / 3, 2 * len(ranks) / 3, len(ranks)], labels=False)


def cluster_descriptors(ledger: pd.DataFrame, described: dict[str, dict]) -> pd.DataFrame:
    """Median of each descriptor over the datasets of a cluster."""
    pairs = ledger[["cluster", "group"]].drop_duplicates()
    rows = [{"cluster": c, **described[g]} for c, g in pairs.to_numpy() if g in described]
    return pd.DataFrame(rows).groupby("cluster")[list(dd.NAMES)].median()


def descriptor_maps(
    values: pd.DataFrame, described: pd.DataFrame, methods: Sequence[str]
) -> list[dict[str, Any]]:
    out = []
    for mechanism in BREADTH_MECHANISMS:
        wide = complete(values, mechanism, methods)
        for name in dd.NAMES:
            found = described.loc[described.index.isin(wide.index), name].dropna()
            if len(found) < 3 * MIN_CLUSTERS:
                continue
            level = thirds(found)
            for code, label in enumerate(("low", "middle", "high")):
                members = level[level == code].index
                out.append(
                    {
                        "mechanism": mechanism,
                        "descriptor": name,
                        "third": label,
                        "range": [float(found[members].min()), float(found[members].max())],
                        "cells": cells(wide.loc[members], len(members), MIN_CLUSTERS),
                    }
                )
    return out


def variant_pairs(values: pd.DataFrame) -> list[dict[str, Any]]:
    """Variant minus default of the same method, paired by cluster and mechanism."""
    out = []
    wide = values.pivot_table(index=["cluster", "operator"], columns="method", values="auroc")
    for method in sorted(wide.columns):
        base, _, variant = method.rpartition("_")
        if variant not in VARIANTS or base not in wide.columns:
            continue
        paired = (wide[method] - wide[base]).dropna()
        by_cluster = paired.groupby(level="cluster").mean()
        out.append({"method": base, "variant": variant, **interval(by_cluster.to_numpy())})
    return out


def origin_note(runs: pd.DataFrame, clusters: Sequence[str]) -> dict[str, Any]:
    """Curator count and the share of the largest curator among the mapped clusters."""
    owner = runs[runs["cluster"].isin(clusters)].groupby("cluster")["curator"].first()
    if owner.empty:
        return {"clusters": 0, "curators": 0, "largest_curator_share": None}
    share = owner.value_counts(normalize=True).iloc[0]
    return {
        "clusters": len(owner),
        "curators": int(owner.nunique()),
        "largest_curator_share": round(float(share), 3),
    }


def build(ledger: pd.DataFrame, described: dict[str, dict]) -> dict[str, Any]:
    runs = base_runs(ledger)
    values = per_cluster(runs)
    properties = cluster_descriptors(runs, described)
    maps: dict[str, Any] = {"breadth": [], "neural": [], "mechanism": []}
    for name, methods, mechanisms, minimum in (
        ("breadth", CORE, BREADTH_MECHANISMS, MIN_CLUSTERS),
        ("neural", (*CORE, *NEURAL), BREADTH_MECHANISMS, MIN_CLUSTERS),
        ("mechanism", MECHANISM_METHODS, sorted(values["operator"].unique()), 3),
    ):
        for mechanism in mechanisms:
            wide = complete(values, mechanism, methods)
            total = values[values["operator"] == mechanism]["cluster"].nunique()
            found = cells(wide, total, minimum)
            if found:
                maps[name].append(
                    {
                        "mechanism": mechanism,
                        **origin_note(runs, list(wide.index)),
                        "cells": found,
                    }
                )
    return {
        "status": "exploratory, post hoc, injected faults; specification of 2026-12-23",
        "metric": "ROC area; standing = ROC area minus the mean of the compared methods",
        "runs_used": len(runs),
        **maps,
        "by_descriptor": descriptor_maps(values, properties, CORE),
        "configuration": variant_pairs(values),
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--descriptors", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    ledger = pd.read_csv(args.ledger, low_memory=False)
    described = json.loads(args.descriptors.read_text())["descriptors"]
    report = build(ledger, described)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps({k: len(v) for k, v in report.items() if isinstance(v, list)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
