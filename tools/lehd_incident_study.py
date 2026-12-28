"""One documented QWI processing fault, Michigan 2020 (#521).

Protocol: docs/roadmap/LEHD_INCIDENT_PROTOCOL_2026-12-28.md.

    python -m tools.lehd_incident_study --files DIR --out FILE
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from tools import clustered_revision_study as cr

KEY = ["geography", "sex", "agegrp", "year", "quarter"]
# measure -> (quarter the notice names, sign of corrected minus faulty)
TARGETS = {"Sep": ("2020Q1", 1), "Emp": ("2020Q2", -1)}
RELEASES = {"previous": "R2024Q3", "faulty": "R2024Q4", "corrected": "R2025Q1"}
TOLERANCE, TOP = 1e-3, 0.05


def read(path: Path) -> pd.DataFrame:
    text = {c: str for c in ("geography", "sex", "agegrp")}
    table = pd.read_csv(path, usecols=[*KEY, *TARGETS], dtype=text).set_index(KEY)
    table = table[~table.index.duplicated()]
    return table.astype("float64")


def by_quarter(before: pd.Series, after: pd.Series) -> pd.DataFrame:
    """Per quarter, over cells present in both: share apart and median signed relative change."""
    a, b = before.align(after, join="inner")
    both = pd.DataFrame({"a": a, "b": b}).dropna()
    both["period"] = [f"{y}Q{q}" for y, q in zip(*(both.index.get_level_values(c) for c in
                       ("year", "quarter")), strict=True)]  # fmt: skip
    change = (both["b"] - both["a"]) / both["a"].abs().replace(0, np.nan)
    apart = cr.apartness(both[["a"]].to_numpy(), both[["b"]].to_numpy()) > TOLERANCE
    out = pd.DataFrame({"period": both["period"], "apart": apart, "change": change})
    return out.groupby("period").agg(
        cells=("apart", "size"), apart=("apart", "mean"), change=("change", "median")
    )


def yearly_change(column: pd.Series) -> pd.Series:
    """Per quarter, the median absolute change of a cell from the same quarter a year earlier."""
    earlier = column.copy()
    earlier.index = earlier.index.set_levels(earlier.index.levels[3] + 1, level="year")
    now, then = column.align(earlier, join="inner")
    change = ((now - then).abs() / then.abs().replace(0, np.nan)).dropna()
    quarter = [f"{y}Q{q}" for y, q in zip(*(change.index.get_level_values(c) for c in
               ("year", "quarter")), strict=True)]  # fmt: skip
    return change.groupby(quarter).median()


def place(values: pd.Series, quarter: str) -> dict:
    """Rank of a quarter among all quarters, largest first, and whether it is in the top 5%."""
    rank = int((values > values[quarter]).sum()) + 1
    return {
        "value": float(values[quarter]),
        "rank": rank,
        "quarters": int(len(values)),
        "found": bool(rank <= max(1, int(np.ceil(TOP * len(values))))),
    }


def study(tables: dict[str, pd.DataFrame]) -> dict:
    out: dict = {}
    for measure, (quarter, sign) in TARGETS.items():
        previous, faulty, corrected = (tables[k][measure] for k in RELEASES)
        fixed = by_quarter(faulty, corrected)
        history = by_quarter(previous, faulty)
        others = fixed.drop(index=quarter)
        target = fixed.loc[quarter]
        out[measure] = {
            "quarter": quarter,
            "cells": int(target["cells"]),
            "share_changed_by_correction": float(target["apart"]),
            "median_change": float(target["change"]),
            "other_quarters_share_95th": float(others["apart"].quantile(0.95)),
            "other_quarters_change_95th": float(others["change"].abs().quantile(0.95)),
            "visible": bool(
                sign * target["change"] > others["change"].abs().quantile(0.95)
                and target["apart"] > others["apart"].quantile(0.95)
            ),
            "against_previous_release": place(history["apart"], quarter),
            "previous_to_corrected_share": float(
                by_quarter(previous, corrected).loc[quarter, "apart"]
            ),
            "within_release_yearly_change": place(yearly_change(faulty), quarter),
            "corrected_yearly_change": place(yearly_change(corrected), quarter),
        }
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("files", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)
    paths = {k: args.files / f"{r}.csv.gz" for k, r in RELEASES.items()}
    report = study({k: read(p) for k, p in paths.items()})
    report["files"] = {
        RELEASES[k]: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in paths.items()
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
