"""Known and unseen entities, and what corrected fitting values add (#521).

Protocol: docs/roadmap/ENTITY_INFORMATION_PROTOCOL_2026-12-28.md.

    python -m tools.entity_information_study --cache DIR --store DIR --out FILE
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from tools import conditional_ablation_study as ab
from tools import conditional_failure_study as cf
from tools import pudl_detector_study as ds
from tools import pudl_eligibility as pl
from tools import value_swap_study as vs

# both halves of the protocol; the contrast of part B is cash flow
CORRECTED = ("metering_column_map", "swapped_balances", "cash_flow_metadata_override")


def years(table: pd.DataFrame, key: list[str]) -> np.ndarray | None:
    """The year of each record, from the first key column that holds a date or a year."""
    for column in key:
        if column in ("report_date", "report_year"):
            values = table[column]
            if values.dtype.kind in "iu":
                return values.to_numpy(int)
            return pd.to_datetime(values).dt.year.to_numpy(int)
    return None


def temporal(groups, year, faulty, seed: int):
    """(evaluation rows, known fitting pool, unseen fitting pool): fitting strictly earlier."""
    cut = int(np.quantile(year[faulty], 0.5, method="lower"))
    first, second = ab.split(groups, seed)
    early = first[year[first] < cut]
    late = first[year[first] >= cut]
    late = late[np.isin(groups[late], groups[early])]
    return late, early, second[year[second] < cut], cut


def evaluate_arms(data, encoded, faulty, evaluate, fits: dict, seed: int) -> dict:
    targets = cf.targets_of(data.iloc[evaluate], encoded.iloc[evaluate])
    return {k: ab.auc(data, encoded, targets, faulty, evaluate, v, seed) for k, v in fits.items()}


def part_a(data, encoded, faulty, groups, year, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    late, known, unseen, cut = temporal(groups, year, faulty, seed)
    evaluate = np.sort(rng.choice(late, min(ds.REFERENCE, len(late)), replace=False))
    pools = {"known": known, "unseen": unseen}
    size = min(ds.REFERENCE, *(len(p) for p in pools.values()))
    clean_size = min(ds.REFERENCE, *(int((~faulty[p]).sum()) for p in pools.values()))
    fits = {}
    for name, pool in pools.items():
        fits[name] = ab.arm(pool, faulty, None, size, np.random.default_rng([seed, size]))
        if clean_size >= 2:  # a fault can cover every earlier record: no correct arm then
            fits[f"{name}_correct"] = ab.arm(
                pool, faulty, 0.0, clean_size, np.random.default_rng([seed, clean_size])
            )
    row = {"cut": cut, "N": size, "N_correct": clean_size, "evaluation_rows": len(evaluate)}
    row |= {"evaluation_faulty": int(faulty[evaluate].sum())}
    row |= {f"{k}_fit_faulty_share": float(faulty[v].mean()) for k, v in fits.items()}
    return row | evaluate_arms(data, encoded, faulty, evaluate, fits, seed)


def part_b(data, corrected, faulty, groups, seed: int) -> dict:
    """Correct records against a draw in which faulty records carry their corrected values."""
    rng = np.random.default_rng(seed)
    first, second = ab.split(groups, seed)
    evaluate = np.sort(rng.choice(first, min(ds.REFERENCE, len(first)), replace=False))
    size = int(min(ds.REFERENCE, (~faulty[second]).sum()))
    # the corrected copies are appended after the data, so one encoder reads both
    n = len(data)
    joined = pd.concat([data, corrected], ignore_index=True)
    encoded = vs.Encoder(joined)(joined).astype("float64").replace([np.inf, -np.inf], np.nan)
    truth = np.concatenate([faulty, np.zeros(n, dtype=bool)])
    drawn = rng.choice(second, size, replace=False)
    fits = {
        "correct": ab.arm(second, faulty, 0.0, size, np.random.default_rng([seed, size])),
        "corrected": np.where(faulty[drawn], drawn + n, drawn),
    }
    row = {
        "N": size,
        "evaluation_rows": len(evaluate),
        "evaluation_faulty": int(faulty[evaluate].sum()),
    }
    row["corrected_share"] = float(faulty[drawn].mean())
    targets = cf.targets_of(data.iloc[evaluate], encoded.iloc[evaluate])
    for name, fit in fits.items():
        row[name] = ab.auc(joined, encoded, targets, truth, evaluate, fit, seed)
    seen = data.iloc[evaluate]
    for label, mask in (("faulty", faulty[evaluate]), ("sound", ~faulty[evaluate])):
        part = seen[mask]
        row[f"missing_{label}"] = {c: float(part[c].isna().mean()) for c in part.columns}
        row[f"zero_{label}"] = {
            c: float((part[c].astype("float64") == 0).mean())
            for c in part.columns
            if part[c].dtype.kind in "iuf"
        }
    return row


def incidents(cache: Path):
    """(name, faulty table, corrected rows aligned with it, faulty flags, entity, year)."""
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
        yield name, data, corrected, faulty, ab.entities(data, on), years(data, on)


def run(cache: Path, log: Path) -> None:
    done = set()
    if log.exists():
        rows = map(json.loads, log.read_text().splitlines())
        done = {(r["incident"], r["part"], r["seed"]) for r in rows}
    for name, data, corrected, faulty, groups, year in incidents(cache):
        encoded = vs.Encoder(data)(data).astype("float64").replace([np.inf, -np.inf], np.nan)
        for seed in ds.SEEDS:
            applicable = {"a": year is not None, "b": name in CORRECTED}
            for part, wanted in applicable.items():
                if not wanted or (name, part, seed) in done:
                    continue
                if part == "a":
                    got = part_a(data, encoded, faulty, groups, year, seed)
                else:
                    got = part_b(data, corrected, faulty, groups, seed)
                row = {"incident": name, "part": part, "seed": seed} | got
                with log.open("a") as handle:
                    handle.write(json.dumps(row) + "\n")
                shown = {k: round(v, 3) for k, v in row.items() if isinstance(v, float)}
                print(name, part, seed, shown, flush=True)


def summarise(rows: list[dict]) -> dict:
    out: dict = {}
    for part in ("a", "b"):
        for name in dict.fromkeys(r["incident"] for r in rows if r["part"] == part):
            mine = [r for r in rows if r["part"] == part and r["incident"] == name]
            entry: dict = {"seeds": len(mine)}
            for k, v in mine[0].items():
                if k in ("incident", "part", "seed"):
                    continue
                if isinstance(v, dict):
                    entry[k] = {c: round(float(np.mean([r[k][c] for r in mine])), 4) for c in v}
                    continue
                values = [r[k] for r in mine if k in r]
                entry[k] = {"mean": round(float(np.mean(values)), 4)}
                entry[k] |= {
                    "low": round(float(min(values)), 4),
                    "high": round(float(max(values)), 4),
                }
            out.setdefault(part, {})[name] = entry
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("cache", "store", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)
    args.store.mkdir(parents=True, exist_ok=True)
    log = args.store / "arms.jsonl"
    run(args.cache, log)
    report = summarise([json.loads(line) for line in log.read_text().splitlines()])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
