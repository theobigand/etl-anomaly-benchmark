"""Redesigned single-source pilot on the JHU CSSE correction log (issue #521).

Protocol: docs/roadmap/JHU_PILOT_PROTOCOL_2026-12-26.md. ``eligibility`` reads labels and history
only; ``evaluate`` refuses to run unless the stop rule passed.

    python -m tools.jhu_pilot eligibility --errata Errata.csv --cache DIR --out FILE
"""

from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any

from tools import jhu_errata_check as jh

MIN_INCIDENTS, MIN_CELLS, MAX_SHARE = 5, 30, 0.6


def column(day: dt.date) -> str:
    return f"{day.month}/{day.day}/{day:%y}"


def has_column(table: str, day: dt.date) -> bool:
    return column(day) in table.split("\n", 1)[0].strip().split(",")


def first_published(
    cache: Path, name: str, day: dt.date, commits: list[tuple[str, dt.date]]
) -> str | None:
    """The oldest version of the file that has the day, among commits listed newest first."""
    for sha, committed in reversed(commits):
        if committed >= day and has_column(jh.version(cache, sha, name), day):
            return sha
    return None


def shown_wrong(published: float | None, old: float | None, corrected: float | None) -> bool:
    """A stated old value must be what was published; without one, it must differ afterwards."""
    if published is None:
        return False
    if old is not None:
        return published == old
    return corrected is not None and published != corrected


def stop_rule(cells: list[dict[str, Any]]) -> dict[str, Any]:
    per = collections.Counter(c["incident"] for c in cells)
    total = sum(per.values())
    share = max(per.values()) / total if total else 1.0
    return {
        "incidents": len(per),
        "cells": total,
        "largest_share": share,
        "per_incident": dict(sorted(per.items())),
        "evaluable": len(per) >= MIN_INCIDENTS and total >= MIN_CELLS and share <= MAX_SHARE,
    }


def eligibility(errata: Path, cache: Path) -> dict[str, Any]:
    with errata.open(encoding="utf-8-sig", errors="replace") as handle:
        rows = [r for r in csv.DictReader(handle) if jh.stated_fault(r["Comments"] or "")]
    listed: dict[tuple[str, str], list] = {}
    cells: dict[tuple[str, str, str], dict[str, Any]] = {}
    examined = 0
    for row in rows:
        name = row["File"].strip().replace("_us.csv", "_US.csv")
        update = jh.parse_date(row["Update Date"])
        if not name.startswith("time_series") or update is None:
            continue
        key = (name, row["Update Date"])
        if key not in listed:
            listed[key] = jh.history(name, update)
        commits = listed[key]
        if not commits:
            continue
        corrected = jh.version(cache, commits[0][0], name)
        old = jh.number(row["Old"])
        for day in filter(None, map(jh.parse_date, row["Field Updated"].split(";"))):
            examined += 1
            sha = first_published(cache, name, day, commits)
            if sha is None:
                continue
            published = jh.cell(jh.version(cache, sha, name), row["Location"], day)
            if shown_wrong(published, old, jh.cell(corrected, row["Location"], day)):
                cells[name, row["Location"], day.isoformat()] = {
                    "file": name,
                    "location": row["Location"],
                    "day": day.isoformat(),
                    "commit": sha,
                    "incident": row["Comments"].strip(),
                }
        print(name, row["Location"], len(cells), flush=True)
    found = list(cells.values())
    return {"cells_examined": examined, "stop_rule": stop_rule(found), "marks": found}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("eligibility",))
    parser.add_argument("--errata", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    args.cache.mkdir(parents=True, exist_ok=True)
    report = eligibility(args.errata, args.cache)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report["stop_rule"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
