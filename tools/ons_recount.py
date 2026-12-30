"""Recount the wrong-cell figures of the statistics-office incidents from the raw files (#521).

A second implementation of the labelling rules: it shares only the registered case list and the
reading of the notice pages with ``tools.ons_incident_study``. Post hoc: the other cut-offs were
chosen after the results.

    python -m tools.ons_recount --files DIR --out FILE
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import io
import json
import re
from pathlib import Path

import pandas as pd

from tools.ons_incident_study import CASES, notices

PERIOD = re.compile(r"\d{4}($| Q[1-4]$| [A-Z]{3}$)")
CUTS = (0.0, 0.001, 0.01, 0.05)  # 0.001 is the registered one


def read(path: Path) -> pd.Series | None:
    """Values by (period, series identifier); the first parseable value of a repeated column."""
    if not path.exists() or not path.stat().st_size:
        return None
    rows = list(csv.reader(io.StringIO(path.read_text(errors="replace"))))
    header = next((r for r in rows if r and r[0] == "CDID"), None)
    if header is None:
        return None
    cells: dict[tuple[str, str], float] = {}
    for row in rows:
        if row and PERIOD.match(row[0]):
            for name, value in zip(header[1:], row[1:], strict=False):
                with contextlib.suppress(ValueError):
                    cells.setdefault((row[0], name), float(value))
    return pd.Series(cells, dtype=float)


def moved(new: pd.Series, old: pd.Series, cut: float) -> pd.Series:
    """Cells held by both that differ by over ``cut`` of the old value, which must not be zero."""
    old = old.reindex(new.index)
    return (old.notna() & (old != 0)) & ((new - old).abs() / old.abs() > cut)


def count(files: list[tuple], cut: float) -> dict:
    total = {
        "notices": 0,
        "wrong_cells": 0,
        "present_before": 0,
        "repeated_before": 0,
        "mostly_repeated": 0,
    }
    for first, last, text, faulty, right, previous in files:
        period = faulty.index.get_level_values(0).str[:4].astype(int)
        series = faulty.index.get_level_values(1)
        differs = moved(faulty, right, cut)
        if first is not None:
            differs &= (period >= first) & (period <= last)
        changed = set(series[differs.to_numpy()])
        named = {s for s in changed if re.search(rf"\b{re.escape(s)}\b", text)}
        wrong = faulty[differs.to_numpy() & series.isin(named or changed)]
        if wrong.empty:
            continue
        before = previous.reindex(wrong.index)
        held = int(before.notna().sum())
        same = int(((wrong == before) & (before != 0)).sum())
        total["notices"] += 1
        total["wrong_cells"] += len(wrong)
        total["present_before"] += held
        total["repeated_before"] += same
        total["mostly_repeated"] += bool(held and same / held > 0.5)
    return total


def fixed_scope(files: list[tuple], cuts: tuple = CUTS, registered: float = 0.001) -> dict:
    """The same notices, series and periods at every cut-off: only the cut-off varies."""
    frozen = []
    for first, last, text, faulty, right, previous in files:
        period = faulty.index.get_level_values(0).str[:4].astype(int)
        series = faulty.index.get_level_values(1)
        inside = pd.Series(True, index=faulty.index)
        if first is not None:
            inside &= (period >= first) & (period <= last)
        differs = moved(faulty, right, registered) & inside
        changed = set(series[differs.to_numpy()])
        named = {s for s in changed if re.search(rf"\b{re.escape(s)}\b", text)}
        scope = named or changed
        if not scope:
            continue
        old = right.reindex(faulty.index)
        inside &= series.isin(scope) & old.notna() & (old != 0)
        cells = faulty[inside]
        frozen.append((cells, right, previous.reindex(cells.index)))
    out = {}
    for cut in cuts:
        total = dict.fromkeys(
            ("eligible_cells", "wrong_cells", "present_before", "repeated_before"), 0
        )
        total |= {"notices": len(frozen), "notices_with_wrong_cells": 0, "mostly_repeated": 0}
        for cells, right, before in frozen:
            wrong = moved(cells, right, cut)
            held = int((wrong & before.notna()).sum())
            same = int((wrong & (cells == before) & (before != 0)).sum())
            total["eligible_cells"] += len(cells)
            total["wrong_cells"] += int(wrong.sum())
            total["notices_with_wrong_cells"] += bool(wrong.any())
            total["present_before"] += held
            total["repeated_before"] += same
            total["mostly_repeated"] += bool(held and same / held > 0.5)
        out[str(cut)] = total
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--files", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    found, raw = notices(args.files / "pages"), args.files / "raw"
    files = []
    for case in CASES:
        dataset, version = case["dataset"], case["version"]

        def load(v: int, dataset: str = dataset) -> pd.Series | None:
            return read(raw / f"{dataset}_v{v}.csv")

        faulty, right = load(version), load(version + 1)
        previous = next(
            (s for v in range(version - 1, version - 6, -1) if (s := load(v)) is not None), None
        )
        if faulty is not None and right is not None and previous is not None:
            files.append(
                (case["first"], case["last"], found[dataset, version][1], faulty, right, previous)
            )
    out = {str(cut): count(files, cut) for cut in CUTS}
    out["fixed_scope"] = fixed_scope(files)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
