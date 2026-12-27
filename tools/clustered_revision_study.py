"""Reconciliation when the reference has been revised as a real source revises (#521).

Protocol: docs/roadmap/CLUSTERED_REVISIONS_PROTOCOL_2026-12-27.md.

    python -m tools.clustered_revision_study --cache DIR --store DIR --out FILE
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd

from tools import pudl_eligibility as pl
from tools import pudl_revisions as rv
from tools import staged_reconciliation_study as st

TOTALS = {
    "core_eia923__monthly_generation_fuel": "net_generation_mwh",
    "core_eia923__monthly_boiler_fuel": "fuel_consumed_units",
}
TAUS = (0.0, 1e-6, 1e-4, 1e-3, 1e-2)
FAULTS = ("missing_random", "missing_tail", "duplicates", "swapped", "scaled")
PERSISTENT = ("missing_random", "scaled")
LOST = 0.1
CONSISTENT, CANNOT_TELL, FAULT = 0, 1, 2
INDEX = ["world", "pair", "month", "fault", "share", "tau", "method"]


class Month(NamedTuple):
    """One report month over the union of keys of two releases."""

    old: np.ndarray  # record in the output (earlier release)
    new: np.ndarray  # record in the reference (later release)
    a: np.ndarray  # output measures, rows by columns
    b: np.ndarray  # reference measures
    group: np.ndarray
    total: int  # column of a and b that faults and aggregates use


def months(before: pd.DataFrame, after: pd.DataFrame, key: list[str], total: str):
    """(report month, Month) for every month present in both releases."""
    measures = [
        c for c in before.columns if c in after and c not in key and before[c].dtype.kind == "f"
    ]
    before, after = (t[~t.duplicated(key)] for t in (before, after))
    both = before.merge(after, on=key, how="outer", suffixes=("__a", "__b"), indicator=True)
    both = both.sort_values(key, kind="stable", ignore_index=True)
    side = both["_merge"].to_numpy()
    old, new = side != "right_only", side != "left_only"
    a, b = (
        both[[f"{c}__{s}" for c in measures]].to_numpy(float, na_value=np.nan) for s in ("a", "b")
    )
    group = pd.factorize(both["energy_source_code"].astype(str))[0]
    for month, rows in both.groupby("report_date").indices.items():
        if old[rows].sum() >= st.MINIMUM and new[rows].sum() >= st.MINIMUM:
            column = measures.index(total)
            yield month, Month(old[rows], new[rows], a[rows], b[rows], group[rows], column)


def faulted(m: Month, kind: str, share: float, rng: np.random.Generator):
    """The output of a month with one fault: records present, their values, copies written."""
    present, a = m.old.copy(), m.a
    rows = np.flatnonzero(m.old)
    k = max(2, round(share * len(rows)))
    at = rows[-k:] if kind == "missing_tail" else rng.choice(rows, k, replace=False)
    copies = np.zeros(len(present), dtype=int)
    if kind.startswith("missing"):
        present[at] = False
    elif kind == "duplicates":
        copies[at] = 1
    else:
        a = a.copy()
        if kind == "swapped":
            a[at, m.total] = a[np.roll(at, 1), m.total]
        else:
            a[at, m.total] *= 1.1
    return present, a, copies


def apartness(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Per row, the largest relative difference; infinite when a value is absent on one side."""
    with np.errstate(invalid="ignore", divide="ignore"):
        relative = np.abs(a - b) / np.abs(a)
    relative[(a == b) | (np.isnan(a) & np.isnan(b))] = 0.0
    relative[np.isnan(a) != np.isnan(b)] = np.inf
    return relative.max(axis=1)


def disagrees(a: np.ndarray, b: np.ndarray, tau: float) -> np.ndarray:
    return apartness(a, b) > tau


def score(m: Month, present, a, copies, logs: dict[str, np.ndarray]) -> list[tuple]:
    """(tau, method, score) of one output against the month's reference."""
    n = max(int(m.new.sum()), 1)
    surplus, absent = present & ~m.new, m.new & ~present
    repeated = int(copies.sum())
    keys = (surplus.sum() + absent.sum() + repeated) / n
    size = int(m.group.max()) + 1
    out = np.bincount(m.group, np.nan_to_num(a[:, m.total]) * (present + copies), size)
    want = np.bincount(m.group, np.nan_to_num(m.b[:, m.total]) * m.new, size)
    total = float(np.abs(out - want).sum() / max(np.abs(want).sum(), 1e-9))
    total = total if total > 1e-12 else 0.0
    found = [(tau, "key", float(keys)) for tau in TAUS]
    relative = apartness(a, m.b)
    for tau in TAUS:
        differs = present & m.new & (relative > tau)
        found.append((tau, "record", float(keys + differs.sum() / n)))
        found.append((tau, "aggregate", total))
        apart = surplus | absent | differs
        for name, logged in logs.items():
            fault = repeated > 0 or bool((apart & ~logged).any())
            state = FAULT if fault else CANNOT_TELL if apart.any() else CONSISTENT
            found.append((tau, name, float(state)))
    return found


def logs_of(m: Month, rng: np.random.Generator) -> dict[str, np.ndarray]:
    """Keys the reference changed, added or removed; and the same with entries lost."""
    complete = (m.old ^ m.new) | (m.old & m.new & disagrees(m.a, m.b, 0.0))
    return {"log": complete, "lossy_log": complete & (rng.random(len(complete)) >= LOST)}


def scores(pairs: dict[str, list], seed: int) -> pd.DataFrame:
    """Every load, fault and method of one table. ``pairs`` maps a pair to its months, in order."""
    cases = [(f, s) for f in FAULTS for s in st.SHARES]
    worlds = [("", None)] + [(f"persistent_{k}:{s}", (k, s)) for k in PERSISTENT for s in st.SHARES]
    rows: list[tuple] = []
    for p, (pair, loads) in enumerate(pairs.items()):
        for i, (month, m) in enumerate(loads):
            logs = logs_of(m, np.random.default_rng([seed, p, i]))
            clean = (m.old, m.a, np.zeros(len(m.old), dtype=int))
            for c, (kind, share) in enumerate([("none", 0.0), *cases]):
                out = clean
                if c:
                    out = faulted(m, kind, share, np.random.default_rng([seed, p, i, c]))
                rows += [("", pair, month, kind, share, *r) for r in score(m, *out, logs)]
            for world, persistent in worlds[1:]:
                rng = np.random.default_rng([seed, p, i, 1 + cases.index(persistent)])
                out = faulted(m, *persistent, rng)
                rows += [(world, pair, month, *persistent, *r) for r in score(m, *out, logs)]
                rows += [(world, pair, month, "none", 0.0, *r) for r in score(m, *clean, logs)]
    return pd.DataFrame(rows, columns=[*INDEX, "score"])


def summarise(table: pd.DataFrame) -> pd.DataFrame:
    """Recall and false alerts per evaluation pair, method, operating point and fault."""
    pairs = list(dict.fromkeys(table["pair"]))
    out: list[dict] = []
    states = table["method"].isin(["log", "lossy_log"])
    for (world, tau, method), part in table[~states].groupby(["world", "tau", "method"]):
        by_pair = {p: g for p, g in part.groupby("pair", sort=False)}
        for e, pair in enumerate(pairs[1:], start=1):
            now = by_pair[pair]
            clean = now[now["fault"] == "none"].set_index("month")["score"]
            points = {"strict": tau if method == "aggregate" else 0.0}
            for name, earlier in (("all_earlier", pairs[:e]), ("previous", pairs[e - 1 : e])):
                cal = pd.concat(by_pair[q] for q in earlier)
                seen = cal["fault"] != "none" if world else cal["fault"] == "none"
                points[name] = st.cutoff(cal.loc[seen, "score"].to_numpy())
            # a load is revised when its clean comparison disagrees at all
            revised = clean > (tau if method == "aggregate" else 0.0)
            for point, cut in points.items():
                false = clean > cut
                for (fault, share), faults in now[now["fault"] != "none"].groupby(
                    ["fault", "share"]
                ):
                    hit = faults.set_index("month")["score"] > cut
                    row = dict(world=world, tau=tau, method=method, point=point, pair=pair)
                    row |= dict(fault=fault, share=share, recall=hit.mean(), far=false.mean())
                    for name, mask in (("revised", revised), ("unrevised", ~revised)):
                        months_ = mask.index[mask]
                        row[f"recall_{name}"] = hit.reindex(months_).mean()
                        row[f"far_{name}"] = false.reindex(months_).mean()
                    out.append(row)
    for (world, tau, method), part in table[states].groupby(["world", "tau", "method"]):
        for pair, now in part[part["pair"] != pairs[0]].groupby("pair", sort=False):
            clean = now.loc[now["fault"] == "none", "score"]
            for (fault, share), faults in now[now["fault"] != "none"].groupby(["fault", "share"]):
                s = faults["score"]
                row = dict(world=world, tau=tau, method=method, point="three_state", pair=pair)
                row |= dict(fault=fault, share=share, recall=(s == FAULT).mean())
                row |= dict(far=(clean == FAULT).mean(), missed=(s == CONSISTENT).mean())
                row |= dict(abstain_clean=(clean == CANNOT_TELL).mean())
                row |= dict(abstain_faulty=(s == CANNOT_TELL).mean())
                out.append(row)
    return pd.DataFrame(out)


def over_pairs(per_pair: pd.DataFrame) -> pd.DataFrame:
    keys = ["table", "world", "tau", "method", "point", "fault", "share"]
    mean = per_pair.groupby([*keys, "pair"]).mean(numeric_only=True).reset_index()
    grouped = mean.groupby(keys)
    out = grouped.mean(numeric_only=True)
    for name in ("recall", "far"):
        out[f"{name}_low"], out[f"{name}_high"] = grouped[name].min(), grouped[name].max()
    out["pairs_recall_half"] = grouped["recall"].agg(lambda s: int((s >= 0.5).sum()))
    out["pairs_far_tenth"] = grouped["far"].agg(lambda s: int((s <= 0.10).sum()))
    for prior in (0.01, 0.1):
        flagged = prior * out["recall"] + (1 - prior) * out["far"]
        out[f"precision_at_{round(100 * prior)}pct"] = prior * out["recall"] / flagged
    return out.reset_index()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("cache", "store", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)
    args.store.mkdir(parents=True, exist_ok=True)
    per_pair, loads = [], {}
    for table, total in TOTALS.items():
        pairs = {}
        for old, new in zip(rv.RELEASES, rv.RELEASES[1:], strict=False):
            before, after = (
                pd.read_parquet(pl.fetch(r, f"{table}.parquet", args.cache)) for r in (old, new)
            )
            key = pl.primary_key(new, table, args.cache)
            pairs[f"{old}..{new}"] = list(months(before, after, key, total))
        loads[table] = {p: len(x) for p, x in pairs.items()}
        for seed in st.SEEDS:
            raw = scores(pairs, seed)
            raw.to_parquet(args.store / f"{table}-{seed}.parquet", index=False)
            per_pair.append(summarise(raw).assign(table=table, seed=seed))
            print(table, seed, len(raw), flush=True)
    full = pd.concat(per_pair, ignore_index=True)
    full.to_parquet(args.store / "per_pair.parquet", index=False)
    args.out.mkdir(parents=True, exist_ok=True)
    over_pairs(full).round(4).to_csv(args.out / "over_pairs.csv", index=False)
    shown = full[(full["tau"].isin([0.0, 1e-3])) & (full["method"] != "lossy_log")]
    shown = shown.groupby(
        ["table", "world", "tau", "method", "point", "pair", "fault", "share"], as_index=False
    )[["recall", "far"]].mean()
    shown.round(4).to_csv(args.out / "per_pair.csv.gz", index=False)
    (args.out / "loads.json").write_text(json.dumps(loads, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
