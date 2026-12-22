"""Leave-curator-out selection proof of concept (ADAPTIVE_SELECTION_DESIGN_2026-12-23).

    PYTHONPATH=research:. python tools/selection_poc.py --ledger CSV --descriptors JSON \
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
from tools import performance_map as pm

NEIGHBOURS, MIN_NEIGHBOURS = 10, 5


def complete_table(values: pd.DataFrame) -> pd.DataFrame:
    """Cluster x (mechanism, method), clusters with every method on every mechanism."""
    part = values[values["operator"].isin(pm.BREADTH_MECHANISMS) & values["method"].isin(pm.CORE)]
    wide = part.pivot(index="cluster", columns=["operator", "method"], values="auroc")
    return wide.dropna()


def mean_by_method(wide: pd.DataFrame) -> pd.DataFrame:
    """Cluster x method, averaged over the mechanisms."""
    return wide.T.groupby(level="method").mean().T[list(pm.CORE)]


def ranks_against(train: pd.DataFrame, rows: pd.DataFrame) -> np.ndarray:
    """Each descriptor as its rank among the training values, in [0, 1]; missing is the middle."""
    out = np.full(rows.shape, 0.5)
    for j, column in enumerate(rows.columns):
        seen = np.sort(train[column].dropna().to_numpy())
        value = rows[column].to_numpy(dtype=float)
        known = np.isfinite(value)
        if len(seen):
            out[known, j] = np.searchsorted(seen, value[known]) / len(seen)
    return out


def select(table: pd.DataFrame, described: pd.DataFrame, curator: pd.Series) -> pd.DataFrame:
    """Per cluster: the selector's choice and the single best of the other curators."""
    out = []
    for held in sorted(curator.unique()):
        test = curator.index[curator == held]
        train = curator.index[curator != held]
        single = table.loc[train].mean().idxmax()
        train_ranks = ranks_against(described.loc[train], described.loc[train])
        test_ranks = ranks_against(described.loc[train], described.loc[test])
        for row, cluster in zip(test_ranks, test, strict=True):
            choice = single
            if len(train) >= MIN_NEIGHBOURS:
                distance = np.linalg.norm(train_ranks - row, axis=1)
                near = train[np.argsort(distance, kind="stable")[:NEIGHBOURS]]
                choice = table.loc[near].mean().idxmax()
            out.append({"cluster": cluster, "curator": held, "choice": choice, "single": single})
    return pd.DataFrame(out).set_index("cluster")


def evaluate(table: pd.DataFrame, chosen: pd.DataFrame) -> dict[str, Any]:
    oracle = table.max(axis=1)
    clusters = chosen.index
    picked = np.array([table.loc[c, chosen.loc[c, "choice"]] for c in clusters])
    single = np.array([table.loc[c, chosen.loc[c, "single"]] for c in clusters])
    best = oracle.loc[clusters].to_numpy()
    difference = pd.Series((best - picked) - (best - single), index=clusters)
    return {
        "clusters": len(clusters),
        "curators": int(chosen["curator"].nunique()),
        "regret": {
            "selector": pm.interval(best - picked),
            "single_best": pm.interval(best - single),
            "random": pm.interval(best - table.loc[clusters].mean(axis=1).to_numpy()),
            **{
                f"fixed:{m}": pm.interval(best - table.loc[clusters, m].to_numpy())
                for m in table.columns
            },
        },
        "selector_minus_single_best": pm.interval(difference.to_numpy()),
        "by_curator": pm.interval(difference.groupby(chosen["curator"]).mean().to_numpy()),
        "choices": chosen["choice"].value_counts().to_dict(),
        "singles": chosen["single"].value_counts().to_dict(),
    }


def build(ledger: pd.DataFrame, described: dict[str, dict]) -> dict[str, Any]:
    runs = pm.base_runs(ledger)
    table = mean_by_method(complete_table(pm.per_cluster(runs)))
    properties = pm.cluster_descriptors(runs, described).reindex(table.index)[list(dd.NAMES)]
    curator = runs.groupby("cluster")["curator"].first().loc[table.index]
    chosen = select(table, properties, curator)
    return {
        "status": "exploratory, post hoc, injected faults; design of 2026-12-23",
        "neighbours": NEIGHBOURS,
        **evaluate(table, chosen),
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
    args.output.write_text(json.dumps(report, indent=1) + "\n")
    print(
        json.dumps({k: report[k] for k in ("clusters", "curators", "selector_minus_single_best")})
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
