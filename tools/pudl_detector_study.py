"""Run generic detectors on PUDL tables with faults fixed by a later release (issue #521).

Protocol: docs/roadmap/PUDL_DETECTOR_PROTOCOL_2026-12-27.md. The releases are the files that
tools.pudl_eligibility fetched.

    python -m tools.pudl_detector_study --cache DIR --store DIR --out FILE
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import roc_auc_score
from sklearn.neighbors import NearestNeighbors

from tools import pudl_eligibility as pl

SEEDS, ROWS, REFERENCE, BUDGET, FOUND = (13, 29, 47, 71, 101), 50_000, 10_000, 0.01, 0.7


def labelled(before: pd.DataFrame, after: pd.DataFrame, key: list[str], named: tuple[str, ...]):
    """The faulty table and, per row, whether a named cell differs from the fixed release."""
    on = pl.compare(before, after, key, named)["key"]
    left, right = pl.settled(before), pl.settled(after)
    left = left[~left.duplicated(on, keep=False)].reset_index(drop=True)
    right = right[~right.duplicated(on, keep=False)]
    both = left.merge(right, on=on, how="left", suffixes=("", "__b"), indicator=True)
    matched = (both["_merge"] == "both").to_numpy()
    columns = [c for c in named if f"{c}__b" in both]
    if named == (pl.MEASURES,):
        columns = [
            c
            for c in left.columns
            if f"{c}__b" in both and pd.api.types.is_float_dtype(right[c].dtype)
        ]
    faulty = np.zeros(len(left), dtype=bool)
    for c in columns:
        faulty |= pl.differs(both[c], both[f"{c}__b"])
    return left[matched].reset_index(drop=True), faulty[matched]


def numeric(column: pd.Series) -> pd.Series | None:
    if pd.api.types.is_bool_dtype(column) or pd.api.types.is_numeric_dtype(column):
        return column.astype("float64")
    present = column.dropna()
    first = present.iloc[0] if len(present) else None
    if pd.api.types.is_datetime64_any_dtype(column) or isinstance(first, datetime.date):
        dates = pd.to_datetime(column, errors="coerce")
        return ((dates - pd.Timestamp("1970-01-01")) / pd.Timedelta(days=1)).astype("float64")
    return None


def encode(table: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """The standardised matrix and, per column, the rank of each row's own deviation."""
    features, deviations = [], []
    for name in table.columns:
        values = numeric(table[name])
        if values is None:
            text = table[name].astype("string").fillna("<missing>")
            share = text.map(text.value_counts(normalize=True)).astype("float64")
            features.append(share.to_numpy())
            deviations.append(-np.log(share.to_numpy()))
            continue
        values = values.replace([np.inf, -np.inf], np.nan)
        missing = values.isna().to_numpy()
        median = values.median() if not missing.all() else 0.0
        filled = values.fillna(median).to_numpy()
        features.append(filled)
        if missing.any():
            features.append(missing.astype(float))
        distance = np.abs(filled - median)
        spread = np.median(distance) or distance.mean() or 1.0
        deviations.append(distance / spread)
    matrix = np.column_stack(features)
    scale = matrix.std(axis=0)
    matrix = (matrix - matrix.mean(axis=0)) / np.where(scale > 0, scale, 1.0)
    ranks = pd.DataFrame(np.column_stack(deviations)).rank(pct=True).to_numpy()
    return matrix, ranks


def scores(table: pd.DataFrame, seed: int) -> dict[str, np.ndarray]:
    matrix, ranks = encode(table)
    rng = np.random.default_rng(seed)
    reference = rng.choice(len(matrix), size=min(REFERENCE, len(matrix)), replace=False)
    neighbours = NearestNeighbors(n_neighbors=11).fit(matrix[reference])
    distance = neighbours.kneighbors(matrix)[0]
    # a reference row is its own nearest neighbour and must not count itself
    own = np.isin(np.arange(len(matrix)), reference)
    forest = IsolationForest(n_estimators=200, random_state=seed).fit(matrix)
    return {
        "missing_count": table.isna().sum(axis=1).to_numpy(dtype=float),
        "column_profile": ranks.max(axis=1),
        "isolation_forest": -forest.score_samples(matrix),
        "nearest_neighbour": np.where(own, distance[:, 10], distance[:, 9]),
    }


def measure(score: np.ndarray, faulty: np.ndarray, seed: int) -> dict[str, float]:
    top = max(1, int(np.ceil(BUDGET * len(score))))
    # ties are broken at random, not by row order
    order = np.lexsort((np.random.default_rng(seed).random(len(score)), -score))
    return {
        "auc": float(roc_auc_score(faulty, score)),
        "lift": float(faulty[order[:top]].mean() / faulty.mean()),
    }


def summary(rows: pd.DataFrame) -> dict[str, Any]:
    per_incident = rows.groupby(["arm", "incident"])[["auc", "lift", "prevalence"]].mean()
    return {
        arm: {
            "mean_auc": round(float(part["auc"].mean()), 3),
            "mean_lift": round(float(part["lift"].mean()), 2),
            "incidents_found": int((part["auc"] >= FOUND).sum()),
            "incidents": part.droplevel("arm").round(4).to_dict("index"),
        }
        for arm, part in per_incident.groupby(level="arm")
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    args.store.mkdir(parents=True, exist_ok=True)
    log = args.store / "cells.jsonl"
    done = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    seen = {(d["incident"], d["seed"]) for d in done}
    for name, (old, new, tables) in pl.INCIDENTS.items():
        for table, named in tables.items():
            if (name, SEEDS[-1]) in seen:
                continue
            paths = [args.cache / r / f"{table}.parquet" for r in (old, new)]
            if not all(p.exists() for p in paths):
                continue
            before, after = (pd.read_parquet(p) for p in paths)
            marks = pl.compare(before, after, pl.primary_key(new, table, args.cache), named)
            if sum(marks["marked_cells"].values()) < pl.MIN_CELLS:
                continue
            key = pl.primary_key(new, table, args.cache)
            data, faulty = labelled(before, after, key, named)
            for seed in SEEDS:
                if (name, seed) in seen:
                    continue
                rng = np.random.default_rng(seed)
                drawn = np.sort(rng.choice(len(data), size=min(ROWS, len(data)), replace=False))
                part, truth = data.iloc[drawn].reset_index(drop=True), faulty[drawn]
                new_rows = [
                    {"incident": name, "seed": seed, "arm": arm, "rows": len(part)}
                    | {"prevalence": float(truth.mean())}
                    | measure(score, truth, seed)
                    for arm, score in scores(part, seed).items()
                ]
                with log.open("a") as handle:
                    handle.writelines(json.dumps(r) + "\n" for r in new_rows)
                done += new_rows
                print(name, seed, {r["arm"]: round(r["auc"], 3) for r in new_rows}, flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary(pd.DataFrame(done)), indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
