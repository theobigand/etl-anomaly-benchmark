"""Which faults a publication reveals by itself, and which need more (#521).

Protocol: docs/roadmap/DELPHI_INCIDENTS_PROTOCOL_2026-12-29.md.

    python -m tools.delphi_fault_study --files DIR --out FILE
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from tools import covidcast_incident_study as cc

TOLERANCE, CEILING = cc.TOLERANCE, 100_000.0
CHECKS = ("history", "within")


def as_of(table: pd.DataFrame, issue: int) -> pd.DataFrame:
    """What the publication state holds at ``issue``: the newest row of every cell."""
    return table[table["issue"] <= issue].drop_duplicates(cc.CELL, keep="last")


def decreases(known: pd.DataFrame, column: str) -> bool:
    """A cumulative value lower than on the previous reference day of the same region."""
    ordered = known.sort_values(cc.CELL)
    before = ordered.groupby("geo_value")[column].shift()
    return bool((ordered[column] < before * (1 - TOLERANCE)).any())


def above_ceiling(known: pd.DataFrame, column: str) -> bool:
    return bool((known[column] > CEILING).any())


def outside_parts(nation: pd.DataFrame, states: pd.DataFrame, column: str) -> bool:
    """A national rate outside the range of the state rates of the same reference day."""
    bounds = states.groupby("time_value")[column].agg(["min", "max"])
    both = nation.join(bounds, on="time_value", how="inner")
    low, high = both["min"] * (1 - TOLERANCE), both["max"] * (1 + TOLERANCE)
    return bool(((both[column] < low) | (both[column] > high)).any())


def ratio_moved(rate: pd.DataFrame, count: pd.DataFrame, issue: int, column: str) -> bool:
    """Rate over count of a cell differs from what the previous publication state gave."""

    def ratio(at: int, which: str) -> pd.Series:
        r = as_of(rate, at).set_index(cc.CELL)[which]
        c = as_of(count, at).set_index(cc.CELL)[which]
        return (r / c.where(c > 0)).dropna()

    earlier = sorted(i for i in set(rate["issue"]) | set(count["issue"]) if i < issue)
    if not earlier:
        return False
    now, then = ratio(issue, column).align(ratio(earlier[-1], "value"), join="inner")
    return bool(((now - then).abs() > TOLERANCE * then.abs()).any())


def tally(fired: dict[int, tuple[bool, bool]], faulty: set[int]) -> dict:
    """Over issues: (fires as published, fires with corrected values)."""
    bad = [v for i, v in fired.items() if i in faulty]
    other = [v for i, v in fired.items() if i not in faulty]
    return {
        "faulty_issues": len(bad),
        "fires_on_faulty": sum(a for a, _ in bad),
        "fires_on_corrected": sum(b for _, b in bad),
        "other_issues": len(other),
        "fires_on_other": sum(a for a, _ in other),
    }


def constraints(signals: dict[str, pd.DataFrame], checks: dict) -> dict:
    """``checks`` maps a name to a function of (issue, column) returning whether it fires."""
    main = next(iter(signals.values()))
    faulty = set(main.loc[main["apart"] > TOLERANCE, "issue"].astype(int))
    issues = sorted(int(i) for i in main["issue"].unique())
    return {
        name: tally({i: (fires(i, "value"), fires(i, "correct")) for i in issues}, faulty)
        for name, fires in checks.items()
    }


def calibrated(table: pd.DataFrame) -> dict:
    """The earlier statistics, with a faulty issue as one with any differing value."""
    stats = cc.statistics(table)
    any_apart = table.assign(bad=table["apart"] > TOLERANCE).groupby("issue")["bad"].any()
    stats["faulty_share"] = any_apart.reindex(stats["issue"]).to_numpy().astype(float)
    got = cc.readings(stats)
    got.get("checks", {}).pop("sample", None)
    return got


def regions_down(known: pd.DataFrame, column: str) -> int:
    """How many regions have a cumulative value below the previous reference day's."""
    return sum(decreases(part, column) for _, part in known.groupby("geo_value"))


def large_errors(table: pd.DataFrame, checks: dict) -> dict:
    """Added after the registered tallies: issues with a value more than 25% wrong."""
    large = set(table.loc[table["apart"] > 0.25, "issue"].astype(int))
    issues = sorted(int(i) for i in table["issue"].unique())
    out: dict = {"issues": sorted(large), "checks": {}}
    for name, fires in checks.items():
        got = {i: (fires(i, "value"), fires(i, "correct")) for i in issues}
        out["checks"][name] = {
            "fired": [i for i in issues if i in large and got[i][0]],
            "fired_corrected": sum(got[i][1] for i in large),
            "other_issues": len(issues) - len(large),
            "fired_other": sum(got[i][0] for i in issues if i not in large),
        }
    return out


def study(folder: Path) -> dict:
    load = {
        n: cc.prepared(cc.read(folder, n))
        for n in (
            "cumul_prop",
            "cumul_num",
            "nation_prop",
            "nation_num",
            "nation_states",
            "weights",
        )
    }
    prop, num = load["cumul_prop"], load["cumul_num"]
    nation, count, states = load["nation_prop"], load["nation_num"], load["nation_states"]
    out = {"cumulative": {}, "national": {}, "weights": {}}
    out["cumulative"]["calibrated"] = calibrated(prop)
    cumulative = {
        "never_decreases": lambda i, c: decreases(as_of(prop, i), c),
        "rate_ceiling": lambda i, c: above_ceiling(as_of(prop, i), c),
        "rate_over_count": lambda i, c: ratio_moved(prop, num, i, c),
    }
    out["cumulative"]["constraints"] = constraints({"prop": prop}, cumulative)
    out["cumulative"]["large_errors"] = large_errors(prop, cumulative)
    out["cumulative"]["regions_decreasing"] = {
        int(i): [regions_down(as_of(prop, i), "value"), regions_down(as_of(prop, i), "correct")]
        for i in sorted(prop["issue"].unique())
    }
    out["national"]["calibrated"] = calibrated(nation)
    national = {
        "rate_ceiling": lambda i, c: above_ceiling(as_of(nation, i), c),
        "within_states": lambda i, c: outside_parts(as_of(nation, i), as_of(states, i), c),
        "rate_over_count": lambda i, c: ratio_moved(nation, count, i, c),
    }
    out["national"]["constraints"] = constraints({"prop": nation}, national)
    out["national"]["large_errors"] = large_errors(nation, national)
    out["weights"]["calibrated"] = calibrated(load["weights"])
    for name, table in load.items():
        bad = table["apart"] > TOLERANCE
        out.setdefault("cells", {})[name] = {
            "rows": len(table),
            "faulty_cells": int(table.loc[bad, cc.CELL].drop_duplicates().shape[0]),
            "median_apart": float(table.loc[bad, "apart"].median()) if bad.any() else 0.0,
            "faulty_issues": sorted(int(i) for i in table.loc[bad, "issue"].unique()),
        }
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("files", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)
    report = study(args.files)
    digest = hashlib.sha256()
    for path in sorted(args.files.glob("*.json")):
        digest.update(path.name.encode() + path.read_bytes())
    report["inputs_sha256"] = digest.hexdigest()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1, default=lambda v: np.asarray(v).item()) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
