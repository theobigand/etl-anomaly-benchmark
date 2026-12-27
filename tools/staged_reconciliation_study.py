"""Faults at pipeline stages, checked against imperfect references (issue #521).

Protocol: docs/roadmap/STAGED_RECONCILIATION_PROTOCOL_2026-12-27.md.

    python -m tools.staged_reconciliation_study --data data/experimental --store DIR --out FILE
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

SEEDS = (20261227, 20261228)
SHARES = (0.01, 0.05, 0.20)
RATES = (0.01, 0.05)
LEVEL, PRIOR, PREVIOUS, MINIMUM = 0.05, 0.1, 8, 20
MISSING = ("missing_random", "missing_tail")
FAULTS = (*MISSING, "duplicates", "swapped_amounts", "wrong_group", "scaled", "upstream_scaled")
PERSISTENT = ("wrong_group", "scaled")
CONDITIONS = ("exact", "unknown_rule") + tuple(
    f"{name}:{q}"
    for name in ("late_arrivals", "corrections", "incomplete_copy", "outdated_mapping", "burst")
    for q in RATES
)
WATCHERS = ("volume", "profile", "row_detector", "constraints")
CHECKERS = ("key_reconciliation", "total_reconciliation", "record_reconciliation")


class Load(NamedTuple):
    """Records of one period: key (ascending), mapping key, amount, kept by the business rule."""

    key: np.ndarray
    ref: np.ndarray
    amount: np.ndarray
    keep: np.ndarray


class Out(NamedTuple):
    key: np.ndarray
    group: np.ndarray
    amount: np.ndarray


# --- sources ----------------------------------------------------------------------------------


def loads_of(period: pd.Series, ref: pd.Series, amount: pd.Series, keep: pd.Series) -> list[Load]:
    order = np.argsort(period.to_numpy(), kind="stable")
    table = Load(
        np.arange(len(order)),
        ref.to_numpy()[order],
        amount.fillna(0).to_numpy(dtype=float)[order],
        keep.to_numpy(dtype=bool)[order],
    )
    ends = np.flatnonzero(np.diff(pd.factorize(period.to_numpy()[order])[0])) + 1
    parts = [Load(*p) for p in zip(*(np.split(c, ends) for c in table), strict=True)]
    return [p for p in parts if p.keep.sum() >= MINIMUM]


def retail(root: Path) -> tuple[list[Load], np.ndarray]:
    t = pd.read_csv(root / "uci_online_retail/lines.csv", dtype={"stock_code": str})
    ref, names = pd.factorize(t["stock_code"])
    group = pd.factorize(pd.Series(names).str[:2])[0]
    keep = ~t["cancellation"].astype(bool) & (t["quantity"] > 0) & (t["unit_price"] > 0)
    day = pd.to_datetime(t["timestamp"]).dt.floor("D")
    return loads_of(day, pd.Series(ref), t["quantity"] * t["unit_price"], keep), group


def fines(root: Path) -> tuple[list[Load], np.ndarray]:
    t = pd.read_csv(root / "4tu_road_fines/events.csv", low_memory=False)
    t = t[t["activity"] == "Create Fine"]
    ref, names = pd.factorize(t["resource"].astype(str))
    when = pd.to_datetime(t["time"], utc=True).dt.tz_localize(None)
    week = when.dt.to_period("W").dt.start_time
    group = np.arange(len(names)) % 10
    return loads_of(week, pd.Series(ref), t["amount"], t["amount"] > 0), group


def sales(root: Path) -> tuple[list[Load], np.ndarray]:
    t = pd.read_csv(root / "dgfip_dvf/sales.csv", dtype={"commune": str})
    ref, names = pd.factorize(t["commune"])
    group = np.arange(len(names)) % 10  # amendment 1: the extract covers a single department
    keep = (t["nature"] == "Vente") & (t["value_eur"] > 0)
    return loads_of(pd.to_datetime(t["date"]), pd.Series(ref), t["value_eur"], keep), group


SOURCES = {"online_retail": retail, "road_fines": fines, "property_sales": sales}


# --- pipeline, faults and the checker's copy ---------------------------------------------------


def pipeline(load: Load, group: np.ndarray) -> Out:
    k = load.keep
    return Out(load.key[k], group[load.ref[k]], load.amount[k])


def other_group(values: np.ndarray, groups: int, rng: np.random.Generator) -> np.ndarray:
    return (values + rng.integers(1, groups, len(values))) % groups


def faulted(
    load: Load, group: np.ndarray, kind: str, share: float, rng: np.random.Generator
) -> tuple[Load, Out]:
    """Source and output of a load with one fault. Only the upstream fault changes the source."""
    if kind == "upstream_scaled":
        kept = np.flatnonzero(load.keep)
        at = rng.choice(kept, max(1, round(share * len(kept))), replace=False)
        amount = load.amount.copy()
        amount[at] *= 1.1
        load = load._replace(amount=amount)
        return load, pipeline(load, group)
    out = pipeline(load, group)
    n = len(out.key)
    k = max(2, round(share * n))
    at = rng.choice(n, k, replace=False)
    if kind in MISSING:
        keep = np.ones(n, dtype=bool)
        keep[at if kind == "missing_random" else slice(n - k, n)] = False
        return load, Out(*(c[keep] for c in out))
    if kind == "duplicates":
        return load, Out(*(np.concatenate([c, c[at]]) for c in out))
    groups, amount = out.group.copy(), out.amount.copy()
    if kind == "swapped_amounts":
        amount[at] = amount[np.roll(at, 1)]
    elif kind == "wrong_group":
        groups[at] = other_group(groups[at], int(group.max()) + 1, rng)
    elif kind == "scaled":
        amount[at] *= 1.1
    else:
        raise ValueError(kind)
    return load, Out(out.key, groups, amount)


def expected(
    load: Load, group: np.ndarray, condition: str, rng: np.random.Generator, burst: bool = False
) -> Out:
    """What the checker believes the output should be, from its own copy of source and mapping."""
    name, _, q = condition.partition(":")
    if name == "exact":
        return pipeline(load, group)
    if name == "unknown_rule":
        return pipeline(load._replace(keep=np.ones_like(load.keep)), group)
    rate = float(q) * rng.uniform(0.5, 1.5) * (10 if burst else 1)
    n = len(load.key)
    k = max(1, int(rng.binomial(n, min(rate, 1.0))))
    at = rng.choice(n, k, replace=False)
    if name == "late_arrivals":
        late = Load(-1 - np.arange(k), load.ref[at], load.amount[at], np.ones(k, dtype=bool))
        return pipeline(
            Load(*(np.concatenate([b, a]) for a, b in zip(load, late, strict=True))), group
        )
    if name in ("corrections", "burst"):
        amount = load.amount.copy()
        amount[at] *= rng.uniform(0.5, 1.5, k)
        return pipeline(load._replace(amount=amount), group)
    if name == "incomplete_copy":
        keep = load.keep.copy()
        keep[at] = False
        return pipeline(load._replace(keep=keep), group)
    if name == "outdated_mapping":
        refs = np.unique(load.ref)
        old = rng.choice(refs, max(1, int(rng.binomial(len(refs), min(rate, 1.0)))), replace=False)
        stale = group.copy()
        stale[old] = other_group(stale[old], int(group.max()) + 1, rng)
        return pipeline(load, stale)
    raise ValueError(condition)


def reconcile(out: Out, want: Out) -> tuple[float, float, float]:
    """Key, total and record reconciliation scores. ``want.key`` holds no key twice."""
    keys, first = np.unique(out.key, return_index=True)
    extra_copies = len(out.key) - len(keys)
    _, a, b = np.intersect1d(keys, want.key, assume_unique=True, return_indices=True)
    absent, surplus = len(want.key) - len(a), len(keys) - len(a)
    at = first[a]
    differs = (out.group[at] != want.group[b]) | (np.abs(out.amount[at] - want.amount[b]) > 0.005)
    size = int(max(out.group.max(initial=0), want.group.max(initial=0))) + 1
    gap = np.bincount(out.group, out.amount, size) - np.bincount(want.group, want.amount, size)
    n = max(len(want.key), 1)
    total = float(np.abs(gap).sum() / max(np.abs(want.amount).sum(), 1e-9))
    total = total if total > 1e-9 else 0.0  # sums taken in another order differ in the last bits
    return (
        (absent + surplus + extra_copies) / n,
        total,
        (absent + surplus + extra_copies + int(differs.sum())) / n,
    )


# --- monitors of the output --------------------------------------------------------------------


def profile(out: Out, top: np.ndarray) -> np.ndarray:
    logs = np.log1p(np.abs(out.amount))
    shares = np.bincount(out.group, minlength=int(top.max()) + 1)[top] / len(out.key)
    head = [len(out.key), out.amount.sum(), logs.mean(), logs.std()]
    return np.concatenate([head, shares])


class Watch:
    """Volume, profile, row and constraint scores, from the output and its history only."""

    def __init__(self, history: list[Out], groups: int, seed: int) -> None:
        rows = self.rows(Out(*(np.concatenate(c) for c in zip(*history, strict=True))))
        self.forest = IsolationForest(random_state=seed).fit(rows)
        self.cut = np.quantile(-self.forest.score_samples(rows), 0.99)
        counts = np.bincount(np.concatenate([o.group for o in history]), minlength=groups)
        self.known = counts > 0
        self.top = np.argsort(counts)[::-1][:10]

    @staticmethod
    def rows(out: Out) -> np.ndarray:
        return np.column_stack([out.amount, out.group])

    def __call__(self, out: Out, past: list[np.ndarray]) -> tuple[float, float, float, float]:
        now, before = profile(out, self.top), np.array(past)
        volume = abs(np.log(now[0] / np.median(before[:, 0])))
        middle = np.median(before, axis=0)
        spread = 1.4826 * np.median(np.abs(before - middle), axis=0)
        z = np.abs(now - middle) / (spread + 0.01 * np.abs(middle) + 1e-3)
        flagged = -self.forest.score_samples(self.rows(out)) > self.cut
        repeated = len(out.key) - len(np.unique(out.key))
        broken = (out.amount <= 0).sum() + (~self.known[out.group]).sum() + repeated
        return volume, float(z.max()), float(flagged.mean()), float(broken / len(out.key))


# --- scoring ----------------------------------------------------------------------------------


def cutoff(calibration: np.ndarray, level: float = LEVEL) -> float:
    """Split-conformal rank cutoff: alert above it. Infinite when the sample is too small."""
    k = int(np.ceil((len(calibration) + 1) * (1 - level)))
    return float(np.sort(calibration)[k - 1]) if k <= len(calibration) else float("inf")


def rates(hit: np.ndarray, false: np.ndarray) -> dict[str, float]:
    recall, far = float(np.mean(hit)), float(np.mean(false))
    flagged = PRIOR * recall + (1 - PRIOR) * far
    return {
        "recall": round(recall, 4),
        "false_alerts": round(far, 4),
        "precision_at_10pct": round(PRIOR * recall / flagged, 4) if flagged else None,
    }


def evaluate(loads: list[Load], group: np.ndarray, seed: int) -> tuple[dict, pd.DataFrame]:
    """Every method on every test load of one source and one injection seed."""
    n = len(loads)
    first, second = int(0.4 * n), int(0.7 * n)
    groups = int(group.max()) + 1
    clean = [pipeline(x, group) for x in loads]
    cases = [("none", 0.0)] + [(f, s) for f in FAULTS for s in SHARES]
    rows: list[tuple] = []
    worlds = [("", None)] + [(f"persistent_{k}:{s}", (k, s)) for k in PERSISTENT for s in SHARES]

    def rng(*key: int) -> np.random.Generator:
        return np.random.default_rng([seed, *key])

    for w, (world, persistent) in enumerate(worlds):
        stream = clean
        if persistent:
            stream = [faulted(x, group, *persistent, rng(1, w, i))[1] for i, x in enumerate(loads)]
        watch = Watch(stream[:first], groups, seed % (2**31))
        seen = [profile(o, watch.top) for o in stream]
        burst = set(rng(2).choice(np.arange(second, n), round(0.1 * (n - second)), replace=False))
        for i in range(first, n):
            split = "calibration" if i < second else "test"
            past = seen[i - PREVIOUS : i]
            if split == "calibration":
                variants = [("none", 0.0, loads[i], stream[i])]
            elif persistent:
                kind, share = persistent
                variants = [("none", 0.0, loads[i], clean[i]), (kind, share, loads[i], stream[i])]
            else:
                variants = [("none", 0.0, loads[i], clean[i])]
                variants += [
                    (k, s, *faulted(loads[i], group, k, s, rng(3, i, c)))
                    for c, (k, s) in enumerate(cases)
                    if c
                ]
            for kind, share, source, out in variants:
                tag = (world, split, i, kind, share)
                for name, score in zip(WATCHERS, watch(out, past), strict=True):
                    rows.append((*tag, "any", name, score, False))
                for c, condition in enumerate(CONDITIONS):
                    if persistent and condition != "exact":
                        continue
                    hot = condition.startswith("burst") and i in burst
                    want = expected(source, group, condition, rng(4, i, c), hot)
                    for name, score in zip(CHECKERS, reconcile(out, want), strict=True):
                        rows.append((*tag, condition, name, score, hot))
    columns = ["world", "split", "load", "fault", "share", "condition", "method", "score", "burst"]
    table = pd.DataFrame(rows, columns=columns)
    return summarise(table), table


def summarise(table: pd.DataFrame) -> dict:
    result: dict[str, dict] = {}
    for (world, condition, method), part in table.groupby(["world", "condition", "method"]):
        cal = part.loc[part["split"] == "calibration", "score"].to_numpy()
        test = part[part["split"] == "test"]
        points = {"calibrated": cutoff(cal)}
        if method in CHECKERS:
            points["zero_tolerance"] = 0.0
        clean = test[test["fault"] == "none"]
        for point, cut in points.items():
            key = f"{method}@{point}"
            for (fault, share), faults in test[test["fault"] != "none"].groupby(["fault", "share"]):
                if world and f"persistent_{fault}:{share}" != world:
                    continue
                name = world or f"{fault}:{share}"
                entry = rates(faults["score"] > cut, clean["score"] > cut)
                if condition.startswith("burst"):
                    hot = clean[clean["burst"]]["score"] > cut
                    entry["false_alerts_in_burst"] = round(float(hot.mean()), 4)
                result.setdefault(condition, {}).setdefault(name, {})[key] = entry
    return result


def mean_of(results: list[dict]) -> dict:
    head = results[0]
    if isinstance(head, dict):
        return {k: mean_of([r[k] for r in results]) for k in head}
    values = [r for r in results if r is not None]
    return round(float(np.mean(values)), 4) if values else None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--store", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    args.store.mkdir(parents=True, exist_ok=True)
    sources, runs = {}, []
    for name, read in SOURCES.items():
        loads, group = read(args.data)
        kept = sum(int(x.keep.sum()) for x in loads)
        sources[name] = {
            "loads": len(loads),
            "test_loads": len(loads) - int(0.7 * len(loads)),
            "records": sum(len(x.key) for x in loads),
            "excluded_by_rule": sum(len(x.key) for x in loads) - kept,
            "groups": int(group.max()) + 1,
            "median_records_per_load": float(np.median([x.keep.sum() for x in loads])),
        }
        per_seed = []
        for seed in SEEDS:
            summary, table = evaluate(loads, group, seed)
            table.to_parquet(args.store / f"{name}-{seed}.parquet", index=False)
            per_seed.append(summary)
            print(name, seed, "done", file=sys.stderr, flush=True)
        sources[name]["results"] = mean_of(per_seed)
        runs.append(sources[name]["results"])
    report = {"sources": sources, "mean": mean_of(runs)}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
