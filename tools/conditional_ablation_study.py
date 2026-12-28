"""Prevalence, fitting size, leakage and representation in the conditional model (#521).

Protocol: docs/roadmap/CONDITIONAL_ABLATION_PROTOCOL_2026-12-28.md.

    python -m tools.conditional_ablation_study --cache DIR --store DIR --out FILE
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from tools import conditional_failure_study as cf
from tools import pudl_detector_study as ds
from tools import pudl_eligibility as pl
from tools import value_swap_study as vs

SHARES = {"clean": 0.0, "1pct": 0.01, "10pct": 0.10, "50pct": 0.50}
LEVELS = 50  # the model treats no text column with more distinct values


def entities(table: pd.DataFrame, key: list[str]) -> np.ndarray:
    """One code per entity: the key without its date and year columns."""
    columns = [c for c in key if "date" not in c and "year" not in c] or key
    return table.groupby(columns, dropna=False, sort=False).ngroup().to_numpy()


def split(groups: np.ndarray, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Row positions of two halves of the entities; no entity is in both."""
    codes = np.random.default_rng(seed).permutation(np.unique(groups))
    first = np.isin(groups, codes[: len(codes) // 2])
    return np.flatnonzero(first), np.flatnonzero(~first)


def arm(pool: np.ndarray, faulty: np.ndarray, share: float | None, size: int, rng) -> np.ndarray:
    """``size`` row positions of the pool, with the given faulty share (None: as found)."""
    if share is None:
        return rng.choice(pool, min(size, len(pool)), replace=False)
    bad, good = pool[faulty[pool]], pool[~faulty[pool]]
    wanted = round(share * size)
    drawn = [rng.choice(bad, wanted, replace=False), rng.choice(good, size - wanted, replace=False)]
    return rng.permutation(np.concatenate(drawn))


def common_size(pool: np.ndarray, faulty: np.ndarray) -> int:
    bad = int(faulty[pool].sum())
    return int(min(ds.REFERENCE, 2 * bad, len(pool) - bad))


def auc(data, encoded, targets, truth, evaluate, fit, seed) -> float:
    """Area over the evaluation rows of the model fitted on the ``fit`` rows."""
    best = np.zeros(len(evaluate))
    for column in targets:
        numeric = data[column].dtype.kind in "iuf"
        x, y = encoded.drop(columns=column), encoded[column].to_numpy()
        got = cf.fitted(x, y, fit, numeric, seed)
        if got is None:
            continue
        model, used = got
        if numeric:
            residual = np.abs(y[evaluate] - model.predict(x[used].iloc[evaluate]))
            surprise = residual / (np.nanmedian(residual) or np.nanmean(residual) or 1.0)
        else:
            surprise = vs.surprise(model, x[used].iloc[evaluate], y[evaluate])
        best = np.maximum(best, pd.Series(surprise).rank(pct=True).fillna(0).to_numpy())
    return float(roc_auc_score(truth[evaluate], best))


def lookup(fit: pd.DataFrame, column: str, other: str) -> pd.Series:
    """The commonest value of ``column`` for each value of ``other``."""
    pairs = fit[[other, column]].dropna().astype(str)
    counts = pairs.value_counts().reset_index()
    return counts.drop_duplicates(other).set_index(other)[column]


def representation(
    fit: pd.DataFrame, evaluated: pd.DataFrame, corrected: pd.DataFrame, truth: np.ndarray
) -> dict[str, dict]:
    """For corrected text columns the model skips: the best single-column lookup."""
    out: dict[str, dict] = {}
    half = np.random.default_rng(0).random(len(fit)) < 0.5
    texts = [c for c in fit.columns if fit[c].dtype.kind != "f"]
    for column in evaluated.columns:
        if evaluated[column].dtype.kind in "iuf" or evaluated[column].nunique() <= LEVELS:
            continue
        wrong = truth & pl.differs(evaluated[column], corrected[column])
        if wrong.sum() < cf.MINIMUM_CHANGED:
            continue

        def accuracy(rows: pd.DataFrame, table: pd.Series, other: str, column=column) -> float:
            guess = rows[other].astype(str).map(table)
            return float((guess == rows[column].astype(str)).mean())

        others = [c for c in texts if c != column]
        chosen = max(others, key=lambda o: accuracy(fit[~half], lookup(fit[half], column, o), o))
        table = lookup(fit, column, chosen)
        right = evaluated[~truth & evaluated[column].notna().to_numpy()]
        common = right[column].astype(str).value_counts(normalize=True).iloc[0]
        guess = evaluated.loc[wrong, chosen].astype(str).map(table).to_numpy()
        bad = guess != evaluated.loc[wrong, column].astype(str).to_numpy()
        fine = guess != corrected.loc[wrong, column].astype(str).to_numpy()
        out[column] = {
            "determinant": chosen,
            "faulty_rows": int(wrong.sum()),
            "predictability": accuracy(right, table, chosen) - float(common),
            "separation": float((bad & ~fine).mean() + 0.5 * (bad == fine).mean()),
        }
    return out


def read_logs(store: Path) -> list[dict]:
    """Every finished (incident, seed), from all logs, in the registered incident order."""
    found = {}
    for log in sorted(store.glob("arms*.jsonl")):
        for line in log.read_text().splitlines():
            row = json.loads(line)
            found[row["incident"], row["seed"]] = row
    order = list(pl.INCIDENTS)
    return sorted(found.values(), key=lambda r: (order.index(r["incident"]), r["seed"]))


def run(cache: Path, log: Path, only: str | None = None) -> None:
    done = {(r["incident"], r["seed"]) for r in read_logs(log.parent)}
    for name, (old, new, tables) in pl.INCIDENTS.items():
        if (only and name != only) or all((name, seed) in done for seed in ds.SEEDS):
            continue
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
        groups = entities(data, on)
        encoded = vs.Encoder(data)(data).astype("float64").replace([np.inf, -np.inf], np.nan)
        for seed in ds.SEEDS:
            if (name, seed) in done:
                continue
            rng = np.random.default_rng(seed)
            first, second = split(groups, seed)
            evaluate = np.sort(rng.choice(first, min(ds.REFERENCE, len(first)), replace=False))
            size = common_size(second, faulty)
            large = int(min(ds.REFERENCE, (~faulty[second]).sum()))
            targets = cf.targets_of(data.iloc[evaluate], encoded.iloc[evaluate])
            row = {"incident": name, "seed": seed, "entities": int(len(np.unique(groups)))}
            row |= {"evaluation_rows": len(evaluate), "N": size, "N_large": large}
            row["evaluation_faulty"] = int(faulty[evaluate].sum())
            arms = {"natural": (None, ds.REFERENCE)}
            arms |= {k: (v, size) for k, v in SHARES.items()}
            arms |= {"clean_large": (0.0, large), "1pct_large": (0.01, large)}
            for label, (share, n) in arms.items():
                if share is not None and round(share * n) > faulty[second].sum():
                    continue
                fit = arm(second, faulty, share, n, np.random.default_rng([seed, n]))
                row[label] = auc(data, encoded, targets, faulty, evaluate, fit, seed)
            # the earlier corrected-values comparison, with random and with entity folds
            drawn = np.sort(rng.choice(len(data), min(ds.ROWS, len(data)), replace=False))
            part, truth = data.iloc[drawn].reset_index(drop=True), faulty[drawn]
            corrected = part[on].merge(fixed, on=on, how="left")[part.columns]
            a, b = split(groups[drawn], seed)
            row["B_random"] = cf.crossed_auc(part, corrected, truth, seed)
            row["B_entity"] = cf.crossed_auc(part, corrected, truth, seed, [(a, b), (b, a)])
            observed = data.iloc[evaluate].reset_index(drop=True)
            truthful = observed[on].merge(fixed, on=on, how="left")[observed.columns]
            clean_fit = data.iloc[second[~faulty[second]]]
            row["columns"] = representation(clean_fit, observed, truthful, faulty[evaluate])
            with log.open("a") as handle:
                handle.write(json.dumps(row, default=float) + "\n")
            print(name, seed, {k: round(v, 3) for k, v in row.items() if k in arms}, flush=True)


def folds_again(cache: Path, out: Path) -> None:
    """Only the corrected-values comparison, rerun after the fold truncation fix (2026-12-28)."""
    report: dict = {}
    for name, data, corrected, faulty, groups in loaded(cache):
        got = []
        for seed in ds.SEEDS:
            rng = np.random.default_rng(seed)
            first, _ = split(groups, seed)
            rng.choice(first, min(ds.REFERENCE, len(first)), replace=False)  # as in run()
            drawn = np.sort(rng.choice(len(data), min(ds.ROWS, len(data)), replace=False))
            part, truth = data.iloc[drawn].reset_index(drop=True), faulty[drawn]
            fixed = corrected.iloc[drawn].reset_index(drop=True)
            a, b = split(groups[drawn], seed)
            row = {"random": cf.crossed_auc(part, fixed, truth, seed)}
            row["entity"] = cf.crossed_auc(part, fixed, truth, seed, [(a, b), (b, a)])
            got.append(row)
            print(name, seed, {k: round(v, 3) for k, v in row.items()}, flush=True)
        report[name] = {k: round(float(np.mean([r[k] for r in got])), 4) for k in got[0]}
    out.write_text(json.dumps(report, indent=1) + "\n")


def loaded(cache: Path):
    """(name, faulty table, its corrected rows, faulty flags, entities) of the six incidents."""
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
        corrected = data[on].merge(fixed, on=on, how="left")[data.columns]
        yield name, data, corrected, faulty, entities(data, on)


def summarise(rows: list[dict]) -> dict:
    out: dict[str, dict] = {}
    for name in dict.fromkeys(r["incident"] for r in rows):
        mine = [r for r in rows if r["incident"] == name]
        entry: dict = {}
        for k in dict.fromkeys(k for r in mine for k in r):
            if k in ("incident", "seed", "columns"):
                continue
            values = [r[k] for r in mine if k in r]
            entry[k] = {"mean": round(float(np.mean(values)), 4), "seeds": len(values)}
            entry[k] |= {"low": round(float(min(values)), 4), "high": round(float(max(values)), 4)}
        entry["columns"] = {}
        for column in dict.fromkeys(c for r in mine for c in r["columns"]):
            got = [r["columns"][column] for r in mine if column in r["columns"]]
            entry["columns"][column] = {
                k: round(float(np.mean([g[k] for g in got])), 4)
                for k in ("faulty_rows", "predictability", "separation")
            } | {"determinant": sorted({g["determinant"] for g in got}), "seeds": len(got)}
        out[name] = entry
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("cache", "store", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--only", help="one incident, so that several can run side by side")
    parser.add_argument("--folds-only", action="store_true", help=folds_again.__doc__)
    args = parser.parse_args(argv)
    args.store.mkdir(parents=True, exist_ok=True)
    if args.folds_only:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        folds_again(args.cache, args.out)
        return 0
    run(args.cache, args.store / f"arms{'-' + args.only if args.only else ''}.jsonl", args.only)
    if args.only:
        return 0
    report = summarise(read_logs(args.store))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
