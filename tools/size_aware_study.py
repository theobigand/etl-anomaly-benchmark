"""Size-aware reconciliation where loads are revised (#552).

Protocol: docs/roadmap/SIZE_AWARE_RECONCILIATION_PROTOCOL_2026-12-28.md.

    python -m tools.size_aware_study --cache DIR --pudl DIR --store DIR --out FILE [--only SERIES]
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from tools import clustered_revision_study as cr
from tools import producer_replication_study as ps
from tools import staged_reconciliation_study as st

MATERIAL = 1e-3
BUDGETS = (0.01, 0.05, 0.10)
CHANGES = (0.002, 0.01, 0.1, 1.0)
SCORES = ("count", "key", "size_sum", "size_max", "size_median", "size_p95", "unusual",
          "group_totals", "load_total")  # fmt: skip
NOT_SUMMABLE = ("EarnS",)  # a mean


def cell_size(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Per record, the largest bounded relative difference over measures, floor one unit."""
    with np.errstate(invalid="ignore"):
        d = np.abs(a - b) / np.maximum(np.maximum(np.abs(a), np.abs(b)), 1.0)
    d[np.isnan(a) & np.isnan(b)] = 0.0
    d[np.isnan(a) != np.isnan(b)] = 1.0
    return d.max(axis=1)


def sizes(m: cr.Month, present: np.ndarray, a: np.ndarray, copies: np.ndarray, base: np.ndarray):
    """Sizes of the disagreeing records of one output, and how many of them are key faults.

    A missing, additional or repeated record counts as size 1.
    """
    matched = present & m.new
    values = base[matched]
    keys = int((present & ~m.new).sum() + (m.new & ~present).sum() + copies.sum())
    return np.concatenate([values[values > MATERIAL], np.ones(keys)]), keys


def scores(m: cr.Month, present, a, copies, base, summed: np.ndarray, q99: float) -> dict:
    found, keys = sizes(m, present, a, copies, base)
    n = max(int(m.new.sum()), 1)
    width = int(m.group.max()) + 1
    weight = present + copies
    groups, total = 0.0, 0.0
    for j in summed:
        out = np.bincount(m.group, np.nan_to_num(a[:, j]) * weight, width)
        want = np.bincount(m.group, np.nan_to_num(m.b[:, j]) * m.new, width)
        scale = max(np.abs(want).sum(), 1.0)
        groups = max(groups, float(np.abs(out - want).sum() / scale))
        total = max(total, float(abs(out.sum() - want.sum()) / scale))
    return {
        "count": len(found) / n,
        "key": keys / n,
        "size_sum": float(found.sum()) / n,
        "size_max": float(found.max()) if len(found) else 0.0,
        "size_median": float(np.median(found)) if len(found) else 0.0,
        "size_p95": float(np.quantile(found, 0.95)) if len(found) else 0.0,
        "unusual": float((found > q99).sum()) / n,
        "group_totals": groups if groups > 1e-12 else 0.0,
        "load_total": total if total > 1e-12 else 0.0,
    }


def cases(m: cr.Month, rng_of):
    """(case, share, present, values, copies, changed rows) for every injected fault of a load."""
    pool = np.flatnonzero(m.old & m.new)
    none = np.zeros(len(m.old), dtype=int)
    kinds = ("missing", "added", *(f"change_{d:g}" for d in CHANGES), "zeroed", "small_0.1",
             "exchanged")  # fmt: skip
    number = 0
    for kind in kinds:
        for share in st.SHARES:
            number += 1
            rng = rng_of(number)
            j = int(rng.integers(m.a.shape[1]))
            k = max(2, round(share * len(pool)))
            usable = pool
            if kind not in ("missing", "added"):
                usable = pool[np.nan_to_num(m.a[pool, j]) != 0]
            if kind == "small_0.1":
                order = np.argsort(np.abs(m.a[usable, j]), kind="stable")
                usable = usable[order[: len(usable) // 10]]
            if len(usable) < 2:
                continue
            at = rng.choice(usable, min(k, len(usable)), replace=False)
            present, a, copies = m.old, m.a, none
            if kind == "missing":
                present = m.old.copy()
                present[at] = False
            elif kind == "added":
                copies = none.copy()
                copies[at] = 1
            else:
                a = m.a.copy()
                if kind == "zeroed":
                    a[at, j] = 0.0
                elif kind == "exchanged":
                    a[at, j] = a[np.roll(at, 1), j]
                else:
                    a[at, j] *= 1 + float(kind.split("_")[1])
            yield kind, share, present, a, copies, at


def replay(pairs, seeds=st.SEEDS, measure=None) -> pd.DataFrame:
    """One row per evaluated pair, seed, load and case. ``pairs`` yields (pair, loads, summed).

    The unusual-size score of earlier clean loads is recomputed with the evaluated pair's own
    percentile, so calibration and judged loads are read alike. ``measure`` replaces the size of
    a record, the sizes of an output and its scores (default: those of this protocol).
    """
    cell_size_, sizes_, scores_, names = measure or (cell_size, sizes, scores, SCORES)
    rows: list[dict] = []
    history: list[tuple[np.ndarray, int]] = []  # clean sizes and reference records, earlier loads
    for p, (pair, loads, summed) in enumerate(pairs):
        pooled = np.concatenate([f for f, _ in history]) if history else np.empty(0)
        q99 = float(np.quantile(pooled, 0.99)) if len(pooled) else MATERIAL
        if p:
            for f, n in history:
                row = {"pair": pair, "role": "calibration", "fault": "none", "share": 0.0}
                rows.append(row | {"seed": 0, "unusual": float((f > q99).sum()) / n})
        fresh, calibrated = [], {c: [] for c in names if c != "unusual"}
        for i, (month, m) in enumerate(loads):
            base = cell_size_(m.a, m.b)
            none = np.zeros(len(m.old), dtype=int)
            clean = scores_(m, m.old, m.a, none, base, summed, q99)
            fresh.append((sizes_(m, m.old, m.a, none, base)[0], max(int(m.new.sum()), 1)))
            for name, values in calibrated.items():
                values.append(clean[name])
            if not p:
                continue
            head = {"pair": pair, "load": month, "role": "judged"}
            rows.append(head | {"fault": "none", "share": 0.0, "seed": 0} | clean)
            for seed in seeds:

                def rng_of(c, seed=seed, p=p, i=i):
                    return np.random.default_rng([seed, p, i, c])

                for fault, share, present, a, copies, at in cases(m, rng_of):
                    changed = base
                    if a is not m.a:
                        changed = base.copy()
                        changed[at] = cell_size_(a[at], m.b[at])
                    got = scores_(m, present, a, copies, changed, summed, q99)
                    rows.append(head | {"fault": fault, "share": share, "seed": seed} | got)
        # earlier clean loads of the other scores do not depend on the evaluated pair
        rows += [
            {"pair": pair, "role": "history", "fault": "none", "share": 0.0, "seed": 0}
            | {name: values[i] for name, values in calibrated.items()}
            for i in range(len(fresh))
        ]
        history += fresh
        print(pair, len(fresh), flush=True)
    return pd.DataFrame(rows)


def summarise(raw: pd.DataFrame, names=SCORES) -> pd.DataFrame:
    """Recall and false alerts per evaluated pair, score and operating point, seeds averaged."""
    pairs = list(dict.fromkeys(raw["pair"]))
    out: list[dict] = []
    for e, pair in enumerate(pairs[1:], start=1):
        now = raw[(raw["pair"] == pair) & (raw["role"] == "judged")]
        clean = now[now["fault"] == "none"]
        faults = now[now["fault"] != "none"].groupby(["fault", "share"])
        for score in ("strict", *names):
            column = "count" if score == "strict" else score
            if score == "strict":
                points = {"strict": 0.0}
            else:
                if score == "unusual":
                    past = raw[(raw["pair"] == pair) & (raw["role"] == "calibration")]
                else:
                    past = raw[raw["pair"].isin(pairs[:e]) & (raw["role"] == "history")]
                earlier = past[column].to_numpy()
                points = {f"percentile_{round(100 * b)}": st.cutoff(earlier, b) for b in BUDGETS}
                judged = clean[column].to_numpy()
                points |= {f"matched_{round(100 * b)}": ps.matched_cut(judged, b) for b in BUDGETS}
            for point, cut in points.items():
                far = float((clean[column] > cut).mean())
                for (fault, share), part in faults:
                    recall = (
                        part.assign(hit=part[column] > cut).groupby("seed")["hit"].mean().mean()
                    )
                    row = {"pair": pair, "score": score, "point": point, "fault": fault}
                    out.append(row | {"share": share, "recall": float(recall), "far": far})
    return pd.DataFrame(out)


def over_pairs(per_pair: pd.DataFrame) -> pd.DataFrame:
    """Mean and range over pairs (for a producer with several series, over series and pairs)."""
    grouped = per_pair.groupby(["unit", "score", "point", "fault", "share"])
    out = grouped[["recall", "far"]].mean()
    for name in ("recall", "far"):
        out[f"{name}_low"], out[f"{name}_high"] = grouped[name].min(), grouped[name].max()
    out["pairs"] = grouped.size()
    for prior in (0.01, 0.1):
        flagged = prior * out["recall"] + (1 - prior) * out["far"]
        out[f"precision_at_{round(100 * prior)}pct"] = prior * out["recall"] / flagged
    return out.reset_index()


def loads_of(load, versions, key: list[str], total: str):
    old = load(versions[0])
    for first, second in zip(versions, versions[1:], strict=False):
        new = load(second)
        names = [c for c in old.columns if c in new and c not in key and old[c].dtype.kind == "f"]
        summed = np.array([i for i, c in enumerate(names) if c not in NOT_SUMMABLE])
        yield f"{first}..{second}", cr.months(old, new, key, total), summed
        old = new


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("cache", "pudl", "store", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--only", help="one producer, so that several can run side by side")
    args = parser.parse_args(argv)
    args.store.mkdir(parents=True, exist_ok=True)
    per_pair = []
    for name, producer, key, total, versions, load in ps.series(args.cache, args.pudl):
        if args.only and producer != args.only:
            continue
        path = args.store / f"{name}.parquet"
        if not path.exists():
            print(name, flush=True)
            raw = replay(loads_of(load, versions, key, total))
            raw.to_parquet(path.with_suffix(".part"), index=False)
            path.with_suffix(".part").replace(path)
        unit = name if producer == "PUDL" else producer
        per_pair.append(summarise(pd.read_parquet(path)).assign(unit=unit, series=name))
    if not args.only:
        over_pairs(pd.concat(per_pair)).round(4).to_csv(args.out, index=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
