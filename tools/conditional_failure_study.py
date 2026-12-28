"""Why the conditional model misses natural faults: controlled comparisons (#521).

Protocol: docs/roadmap/CONDITIONAL_FAILURE_PROTOCOL_2026-12-27.md.

    python -m tools.conditional_failure_study --cache DIR --store DIR --out FILE
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import roc_auc_score

from tools import pudl_detector_study as ds
from tools import pudl_eligibility as pl
from tools import value_swap_study as vs

PREVALENCES, MINIMUM_CHANGED = (0.01, 0.10, 0.50), 30


def targets_of(table: pd.DataFrame, encoded: pd.DataFrame) -> list[str]:
    return [
        c
        for c in table.columns
        if encoded[c].nunique() >= 2 and (table[c].dtype.kind in "iuf" or table[c].nunique() <= 50)
    ]


def halves(n: int, seed: int) -> list[tuple[np.ndarray, np.ndarray]]:
    a, b = np.array_split(np.random.default_rng(seed).permutation(n), 2)
    return [(a, b), (b, a)]


def fitted(x: pd.DataFrame, y: np.ndarray, rows: np.ndarray, numeric: bool, seed: int):
    """A model of one column from the others and the columns it reads, or None."""
    fit = rows[: ds.REFERENCE]
    fit = fit[~np.isnan(y[fit])]
    used = x.columns[x.iloc[fit].notna().any()]
    if len(fit) < 2 or (not numeric and len(np.unique(y[fit])) < 2):
        return None
    model = HistGradientBoostingRegressor(random_state=seed) if numeric else vs.model(seed)
    return model.fit(x[used].iloc[fit], y[fit]), used


def crossed_auc(
    scored: pd.DataFrame, fit_on: pd.DataFrame, truth: np.ndarray, seed: int, folds=None
) -> float:
    """Area when the model of each half of ``scored`` is fitted on the other half of ``fit_on``.

    ``fit_on`` is ``scored`` itself, or the same rows with their corrected values.
    """
    n = len(scored)
    joined = pd.concat([scored, fit_on], ignore_index=True)
    encoded = vs.Encoder(joined)(joined).astype("float64").replace([np.inf, -np.inf], np.nan)
    best = np.zeros(n)
    if folds:  # sorted positions would let the reference cap keep only the start of the table
        rng = np.random.default_rng(seed)
        folds = [(held, rng.permutation(other)) for held, other in folds]
    for column in targets_of(scored, encoded.iloc[:n]):
        numeric = scored[column].dtype.kind in "iuf"
        x, y = encoded.drop(columns=column), encoded[column].to_numpy()
        surprise = np.full(n, np.nan)
        for held, other in folds or halves(n, seed):
            got = fitted(x, y, n + other, numeric, seed)
            if got is None:
                continue
            model, used = got
            if numeric:
                residual = np.abs(y[held] - model.predict(x[used].iloc[held]))
                scale = np.nanmedian(residual) or np.nanmean(residual) or 1.0
                surprise[held] = residual / scale
            else:
                surprise[held] = vs.surprise(model, x[used].iloc[held], y[held])
        best = np.maximum(best, pd.Series(surprise).rank(pct=True).fillna(0).to_numpy())
    return float(roc_auc_score(truth, best))


def columns_report(
    scored: pd.DataFrame,
    corrected: pd.DataFrame,
    pool: pd.DataFrame,
    truth: np.ndarray,
    seed: int,
) -> dict[str, dict]:
    """Predictability and separation of each corrected column, models fitted on ``pool``."""
    changed = {c: pl.differs(scored[c], corrected[c]) for c in scored.columns}
    count = sum(v.astype(int) for v in changed.values())
    n = len(scored)
    joined = pd.concat([scored, corrected, pool[scored.columns]], ignore_index=True)
    encoded = vs.Encoder(joined)(joined).astype("float64").replace([np.inf, -np.inf], np.nan)
    targets = set(targets_of(scored, encoded.iloc[:n]))
    out: dict[str, dict] = {}
    for column, moved in changed.items():
        wrong = np.flatnonzero(moved & truth)
        if len(wrong) < MINIMUM_CHANGED:
            continue
        row = {
            "faulty_rows": len(wrong),
            "modelled": column in targets,
            "other_columns_changed": float((count[wrong] > 1).mean()),
        }
        out[column] = row
        if column not in targets:
            continue
        numeric = scored[column].dtype.kind in "iuf"
        x, y = encoded.drop(columns=column), encoded[column].to_numpy()
        got = fitted(
            x, y, 2 * n + np.random.default_rng(seed).permutation(len(pool)), numeric, seed
        )
        if got is None:
            row["modelled"] = False
            continue
        model, used = got
        right = np.flatnonzero(~truth & ~np.isnan(y[:n]))
        inputs, good = x[used].iloc[wrong], y[n + wrong]
        if numeric:
            residual = np.abs(y[right] - model.predict(x[used].iloc[right]))
            spread = np.median(np.abs(y[right] - np.median(y[right])))
            row["predictability"] = float(1 - np.median(residual) / spread) if spread else None
            guess = model.predict(inputs)
            bad, fine = np.abs(y[wrong] - guess), np.abs(good - guess)
        else:
            common = pd.Series(y[right]).value_counts(normalize=True).iloc[0]
            accuracy = (model.predict(x[used].iloc[right]) == y[right]).mean()
            row["predictability"] = float(accuracy - common)
            bad = vs.surprise(model, inputs, y[wrong])
            fine = vs.surprise(model, inputs, good)
        row["separation"] = float((bad > fine).mean() + 0.5 * (bad == fine).mean())
    return out


def at_prevalence(truth: np.ndarray, share: float, seed: int) -> np.ndarray:
    """Row positions of a draw with the given share of faulty rows, as large as supplies allow."""
    bad, good = np.flatnonzero(truth), np.flatnonzero(~truth)
    size = int(min(ds.ROWS, len(bad) / share, len(good) / (1 - share)))
    rng = np.random.default_rng(seed)
    wanted = round(share * size)
    return np.sort(
        np.concatenate(
            [rng.choice(bad, wanted, replace=False), rng.choice(good, size - wanted, replace=False)]
        )
    )


def run(cache: Path, log: Path) -> list[dict]:
    rows: list[dict] = []
    for name, (old, new, tables) in pl.INCIDENTS.items():
        ((table, named),) = list(tables.items())[:1]
        paths = [cache / r / f"{table}.parquet" for r in (old, new)]
        if len(tables) != 1 or not all(p.exists() for p in paths):
            continue
        before, after = (pd.read_parquet(p) for p in paths)
        key = pl.primary_key(new, table, cache)
        marks = pl.compare(before, after, key, named)
        if sum(marks["marked_cells"].values()) < pl.MIN_CELLS:
            continue
        data, faulty = ds.labelled(before, after, key, named)
        on, fixed = marks["key"], pl.settled(after).reset_index(drop=True)
        fixed = fixed[~fixed.duplicated(on, keep=False)]
        for seed in ds.SEEDS:
            rng = np.random.default_rng(seed)
            drawn = np.sort(rng.choice(len(data), size=min(ds.ROWS, len(data)), replace=False))
            part, truth = data.iloc[drawn].reset_index(drop=True), faulty[drawn]
            corrected = part[on].merge(fixed, on=on, how="left")[part.columns]
            used = fixed.merge(part[on].drop_duplicates(), on=on, how="left", indicator=True)
            pool = fixed[(used["_merge"] == "left_only").to_numpy()]
            pool = pool.sample(min(len(pool), ds.REFERENCE), random_state=seed)
            row = {"incident": name, "seed": seed, "rows": len(part), "prevalence": truth.mean()}
            row["A"] = crossed_auc(part, part, truth, seed)
            row["B"] = crossed_auc(part, corrected, truth, seed)
            row["columns"] = columns_report(part, corrected, pool, truth, seed)
            for share in PREVALENCES:
                at = at_prevalence(faulty, share, seed)
                sample = data.iloc[at].reset_index(drop=True)
                row[f"D{round(100 * share)}"] = crossed_auc(sample, sample, faulty[at], seed)
                row[f"D{round(100 * share)}_rows"] = len(at)
            rows.append(row)
            with log.open("a") as handle:
                handle.write(json.dumps(row, default=float) + "\n")
            print(name, seed, round(row["A"], 3), round(row["B"], 3), flush=True)
    return rows


def summarise(rows: list[dict]) -> dict:
    out: dict[str, dict] = {}
    for name in dict.fromkeys(r["incident"] for r in rows):
        mine = [r for r in rows if r["incident"] == name]
        entry = {
            k: round(float(np.mean([r[k] for r in mine])), 4)
            for k in mine[0]
            if k not in ("incident", "seed", "columns")
        }
        columns: dict[str, list[dict]] = {}
        for r in mine:
            for column, values in r["columns"].items():
                columns.setdefault(column, []).append(values)
        entry["columns"] = {
            c: {
                k: round(float(np.mean([v[k] for v in got if v.get(k) is not None])), 4)
                for k in got[0]
                if any(v.get(k) is not None for v in got)
            }
            for c, got in columns.items()
        }
        out[name] = entry
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("cache", "store", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)
    args.store.mkdir(parents=True, exist_ok=True)
    report = summarise(run(args.cache, args.store / "comparisons.jsonl"))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
