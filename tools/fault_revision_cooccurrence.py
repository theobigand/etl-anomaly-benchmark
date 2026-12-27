"""Other revisions on the records of known natural faults (#521).

Protocol: docs/roadmap/FAULT_REVISION_CO_OCCURRENCE_PROTOCOL_2026-12-27.md.

    python -m tools.fault_revision_cooccurrence --cache DIR --out FILE
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from tools import pudl_eligibility as pl
from tools.clustered_revision_study import disagrees

MATERIAL = 0.001


def shares(both: pd.DataFrame, named: list[str], others: list[str]) -> dict:
    """``both`` holds matched records with ``__a`` and ``__b`` versions of every column."""
    faulty = np.zeros(len(both), dtype=bool)
    for c in named:
        faulty |= pl.differs(both[f"{c}__a"], both[f"{c}__b"])
    out = {"records": len(both), "faulty": int(faulty.sum()), "other_columns": len(others)}
    if not others or not faulty.any():
        return out
    a, b = (
        both[[f"{c}__{s}" for c in others]].to_numpy(float, na_value=np.nan) for s in ("a", "b")
    )
    revised = disagrees(a, b, MATERIAL)
    for name, mask in (("faulty", faulty), ("rest", ~faulty)):
        out[f"revised_among_{name}"] = round(float(revised[mask].mean()), 4) if mask.any() else None
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("cache", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)
    report = {}
    for name, (old, new, tables) in pl.INCIDENTS.items():
        ((table, named),) = list(tables.items())[:1]
        paths = [args.cache / r / f"{table}.parquet" for r in (old, new)]
        if len(tables) != 1 or not all(p.exists() for p in paths):
            continue
        before, after = (pd.read_parquet(p) for p in paths)
        key = pl.primary_key(new, table, args.cache)
        marks = pl.compare(before, after, key, named)
        if sum(marks["marked_cells"].values()) < pl.MIN_CELLS:
            continue
        on = marks["key"]
        left, right = (t[~t.duplicated(on, keep=False)] for t in map(pl.settled, (before, after)))
        both = left.merge(right, on=on, suffixes=("__a", "__b"))
        columns = [c for c in left.columns if f"{c}__b" in both]
        floats = [c for c in columns if right[c].dtype.kind == "f"]
        wrong = floats if named == (pl.MEASURES,) else [c for c in named if c in columns]
        report[name] = shares(both, wrong, [c for c in floats if c not in wrong])
        print(name, json.dumps(report[name]), flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
