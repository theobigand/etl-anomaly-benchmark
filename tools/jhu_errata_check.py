"""Check JHU CSSE errata rows against the published history (issue #521).

For each row with a stated processing fault, find a committed version of the file that shows the old
value and a later one that shows the new value. Reads a public repository; runs no detector.

    python -m tools.jhu_errata_check --errata Errata.csv --cache DIR --out FILE
"""

from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import io
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Any

REPO = "CSSEGISandData/COVID-19"
FOLDER = "csse_covid_19_data/csse_covid_19_time_series"
FAULT = r"error|bug|typo|duplicat|scrap|pars|mistake|wrong|incorrect|glitch|shift(ed)? column"
BARE = r"^correct .* data$"
BEFORE, AFTER = dt.timedelta(days=45), dt.timedelta(days=7)
STATES = {"AZ": "Arizona", "NM": "New Mexico", "NV": "Nevada", "UT": "Utah"}


def stated_fault(comment: str) -> bool:
    text = comment.strip().lower()
    return bool(re.search(FAULT, text)) and not re.search(BARE, text)


def parse_date(text: str) -> dt.date | None:
    for pattern in ("%m/%d/%Y", "%m/%d/%y"):
        try:
            return dt.datetime.strptime(text.strip(), pattern).date()
        except ValueError:
            continue
    return None


def number(text: str) -> float | None:
    try:
        return float(text.replace(",", "").strip())
    except ValueError:
        return None


def cell(table: str, location: str, day: dt.date) -> float | None:
    """The value of one location and day in a time-series file, or None if not uniquely found."""
    rows = csv.DictReader(io.StringIO(table))
    column = f"{day.month}/{day.day}/{day:%y}"
    head, _, tail = location.strip().rpartition(", ")
    state = STATES.get(tail)
    wanted = (f"{head}, {state}" if state and head else STATES.get(tail, location.strip())).lower()
    found = []
    for row in rows:
        province = (row.get("Province/State") or "").strip()
        country = (row.get("Country/Region") or "").strip()
        names = {
            f"{province}, {country}",
            province or country,
            (row.get("Combined_Key") or "").strip(),
            f"{row.get('Admin2') or ''}, {row.get('Province_State') or ''}".strip(", "),
        }
        if wanted in {n.lower() for n in names if n}:
            found.append(row)
    if len(found) != 1 or column not in found[0]:
        return None
    return number(found[0][column])


def history(name: str, update: dt.date) -> list[tuple[str, dt.date]]:
    """Commits of the file around the update date with their day, newest first."""
    path = f"repos/{REPO}/commits?path={FOLDER}/{name}&per_page=100"
    window = f"&since={update - BEFORE}T00:00:00Z&until={update + AFTER}T00:00:00Z"
    out = subprocess.run(
        ["gh", "api", path + window, "--jq", '.[] | .sha + " " + .commit.committer.date'],
        check=True,
        capture_output=True,
        text=True,
    )
    pairs = (line.split() for line in out.stdout.splitlines())
    return [(sha, dt.date.fromisoformat(stamp[:10])) for sha, stamp in pairs]


def version(cache: Path, sha: str, name: str) -> str:
    target = cache / f"{sha}_{name}"
    if not target.exists():
        url = f"https://raw.githubusercontent.com/{REPO}/{sha}/{FOLDER}/{name}"
        with urllib.request.urlopen(url, timeout=60) as response:  # noqa: S310 - fixed https host
            target.write_bytes(response.read())
    return target.read_text(encoding="utf-8-sig", errors="replace")


def judge(values: list[float | None], old: float, new: float) -> str:
    """Verdict from the values of one cell, newest commit first."""
    seen = [v for v in values if v is not None]
    if not seen:
        return "cell not found"
    if old == new:
        return "old equals new"
    if old not in seen:
        return "old value not seen"
    before = values.index(old)
    return "reconstructed" if new in values[:before] else "new value not seen after old"


def listed_cells(
    row: dict[str, str], commits: list[tuple[str, dt.date]], cache: Path
) -> dict[str, Any]:
    """Rows without values: does each listed cell differ before and after the update day?"""
    update = parse_date(row["Update Date"])
    days = [d for d in map(parse_date, row["Field Updated"].split(";")) if d]
    earlier = [sha for sha, day in commits if day < update]
    if not days or not earlier or commits[0][1] < update:
        return {"verdict": "no dates or no version on both sides"}
    name = row["File"].strip()
    after = version(cache, commits[0][0], name)
    before = [version(cache, sha, name) for sha in earlier[:7]]  # the fix may land a day early
    found = changed = 0
    for day in days:
        new = cell(after, row["Location"], day)
        old = {cell(text, row["Location"], day) for text in before} - {None}
        found += new is not None and bool(old)
        changed += new is not None and bool(old - {new})
    return {
        "verdict": "values not stated",
        "cells_listed": len(days),
        "cells_found": found,
        "cells_changed": changed,
    }


def check(row: dict[str, str], commits: list[tuple[str, dt.date]], cache: Path) -> dict[str, Any]:
    day, old, new = parse_date(row["Field Updated"]), number(row["Old"]), number(row["New"])
    out: dict[str, Any] = {k: row[k] for k in ("Update Date", "File", "Location", "Field Updated")}
    out |= {"old": row["Old"], "new": row["New"], "reason": row["Comments"].strip()}
    if day is None or old is None or new is None:
        return out | listed_cells(row, commits, cache)
    values: list[float | None] = []
    for sha, _ in commits:
        values.append(cell(version(cache, sha, row["File"].strip()), row["Location"], day))
        if values[-1] == old and new in values:
            out["old_commit"] = sha
            break
    return out | {"verdict": judge(values, old, new), "versions_read": len(values)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--errata", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    args.cache.mkdir(parents=True, exist_ok=True)
    with args.errata.open(encoding="utf-8-sig", errors="replace") as handle:
        rows = list(csv.DictReader(handle))
    stated = [r for r in rows if stated_fault(r["Comments"] or "")]
    commits: dict[tuple[str, str], list[str]] = {}
    results = []
    for row in stated:
        name, update = row["File"].strip(), parse_date(row["Update Date"])
        row["File"] = name = name.replace("_us.csv", "_US.csv")  # raw paths are case-sensitive
        if not name.startswith("time_series") or update is None:
            results.append({"File": name, "verdict": "file or update date not usable"})
            continue
        key = (name, row["Update Date"])
        if key not in commits:
            commits[key] = history(name, update)
        results.append(check(row, commits[key], args.cache))
        print(len(results), results[-1]["verdict"], flush=True)
    report = {
        "rows_in_errata": len(rows),
        "rows_with_stated_fault": len(stated),
        "verdicts": dict(collections.Counter(r["verdict"] for r in results)),
        "listed_cells": {
            k: sum(r.get(k, 0) for r in results)
            for k in ("cells_listed", "cells_found", "cells_changed")
        },
        "results": results,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n")
    print(report["verdicts"], report["listed_cells"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
