"""Sizes of value changes only, without missing or added records (#521).

Protocol: docs/roadmap/VALUE_SIZE_RECONCILIATION_PROTOCOL_2026-12-29.md.

    python -m tools.value_size_study --cache DIR --pudl DIR --store DIR --out FILE [--only SERIES]
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from tools import producer_replication_study as ps
from tools import size_aware_study as sa

CHANGED = float(np.log1p(sa.MATERIAL))
NAMES = ("unusual", "size_max", "size_median", "count")


def cell_size(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Per record, the largest log(1 + difference over the smaller value); no ceiling."""
    with np.errstate(invalid="ignore"):
        d = np.abs(a - b) / np.maximum(np.minimum(np.abs(a), np.abs(b)), 1.0)
    d[np.isnan(d)] = 0.0  # a number that appears or disappears is not a size
    return np.log1p(d.max(axis=1))


def sizes(m, present, a, copies, base):
    """Sizes of the changed records among those in both output and reference."""
    values = base[present & m.new]
    return values[values > CHANGED], 0


def scores(m, present, a, copies, base, summed, q99: float) -> dict:
    found, _ = sizes(m, present, a, copies, base)
    n = max(int(m.new.sum()), 1)
    return {
        "unusual": float((found > q99).sum()) / n,
        "size_max": float(found.max()) if len(found) else 0.0,
        "size_median": float(np.median(found)) if len(found) else 0.0,
        "count": len(found) / n,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("cache", "pudl", "store", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--only", help="one producer, so that several can run side by side")
    args = parser.parse_args(argv)
    args.store.mkdir(parents=True, exist_ok=True)
    measure = (cell_size, sizes, scores, NAMES)
    per_pair = []
    for name, producer, key, total, versions, load in ps.series(args.cache, args.pudl):
        if args.only and producer != args.only:
            continue
        path = args.store / f"{name}.parquet"
        if not path.exists():
            raw = sa.replay(sa.loads_of(load, versions, key, total), measure=measure)
            raw.to_parquet(path.with_suffix(".part"), index=False)
            path.with_suffix(".part").replace(path)
        unit = name if producer == "PUDL" else producer
        got = sa.summarise(pd.read_parquet(path), NAMES)
        per_pair.append(got.assign(unit=unit, series=name))
    if not args.only:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        sa.over_pairs(pd.concat(per_pair)).round(4).to_csv(args.out, index=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
