"""One documented COVIDcast processing fault: visibility and checks with a specificity test (#521).

Protocol: docs/roadmap/COVIDCAST_INCIDENT_PROTOCOL_2026-12-28.md.

    python -m tools.covidcast_incident_study --files DIR --out FILE
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

SIGNALS = ("smoothed_tested_14d", "smoothed_wtested_14d", "smoothed_cli")
TOLERANCE, MINIMUM_HISTORY = 1e-3, 10
CELL = ["geo_value", "time_value"]


def read(folder: Path, signal: str) -> pd.DataFrame:
    """Every issue of every cell: one row per (state, reference day, publication date)."""
    rows: list[dict] = []
    for path in sorted(folder.glob(f"{signal}-??.json")):
        rows += json.loads(path.read_text())["epidata"]
    table = pd.DataFrame(rows)[[*CELL, "issue", "value", "sample_size"]].dropna(subset=["value"])
    return table.sort_values([*CELL, "issue"], ignore_index=True)


def relative(new, old) -> np.ndarray:
    new, old = np.asarray(new, float), np.asarray(old, float)
    with np.errstate(invalid="ignore", divide="ignore"):
        out = np.abs(new - old) / np.abs(old)
    out[new == old] = 0.0
    return out


def median(values: np.ndarray) -> float:
    values = values[np.isfinite(values)]
    return float(np.median(values)) if len(values) else float("nan")


def prepared(table: pd.DataFrame) -> pd.DataFrame:
    """Add the correct value (last issue) and the previous issue's value and sample size."""
    grouped = table.groupby(CELL, sort=False)
    last = grouped[["value", "sample_size"]].transform("last")
    before = grouped[["value", "sample_size"]].shift()
    return table.assign(
        correct=last["value"],
        correct_n=last["sample_size"],
        previous=before["value"],
        previous_n=before["sample_size"],
        apart=relative(table["value"], last["value"]),
    )


def latest_days(table: pd.DataFrame, issue: int, column: str) -> float:
    """Median over states of the change between the two latest reference days known by ``issue``."""
    known = table[table["issue"] <= issue].drop_duplicates(CELL, keep="last")
    days = np.sort(known["time_value"].unique())[-2:]
    if len(days) < 2:
        return float("nan")
    wide = known[known["time_value"].isin(days)].pivot(
        index="geo_value", columns="time_value", values=column
    )
    return median(relative(wide[days[1]], wide[days[0]]))


def statistics(table: pd.DataFrame) -> pd.DataFrame:
    """Per issue, each check on the published values and on the correct values of the same cells."""
    out = []
    for issue, part in table.groupby("issue"):
        seen = part[part["previous"].notna()]
        row = {
            "issue": int(issue),
            "cells": len(part),
            "faulty_share": (part["apart"] > TOLERANCE).mean(),
        }
        row["apart"] = median(part["apart"].to_numpy())
        row["history"] = median(relative(seen["value"], seen["previous"]))
        row["history_correct"] = median(relative(seen["correct"], seen["previous"]))
        row["sample"] = median(relative(seen["sample_size"], seen["previous_n"]))
        row["sample_correct"] = median(relative(seen["correct_n"], seen["previous_n"]))
        row["within"] = latest_days(table, issue, "value")
        row["within_correct"] = latest_days(table, issue, "correct")
        out.append(row)
    return pd.DataFrame(out)


def readings(stats: pd.DataFrame) -> dict:
    faulty = stats["faulty_share"] > 0.5
    out: dict = {"issues": len(stats), "faulty_issues": stats.loc[faulty, "issue"].tolist()}
    if not faulty.any():
        return out | {"visible": False}
    bad, good = stats.loc[faulty, "apart"].median(), stats.loc[~faulty, "apart"].median()
    out |= {"apart_faulty": float(bad), "apart_other": float(good)}
    out["visible"] = bool(bad > 0 and bad >= 10 * good)
    first = int(stats.loc[faulty, "issue"].iloc[0])
    now = stats[stats["issue"] == first].iloc[0]
    earlier = stats[stats["issue"] < first]
    out |= {"first_faulty": first, "earlier_issues": len(earlier), "checks": {}}
    for check in ("history", "sample", "within"):
        past = earlier[check].dropna()
        value, fixed = float(now[check]), float(now[f"{check}_correct"])
        bar = float(past.max()) if len(past) else float("nan")
        entry = {"faulty": value, "correct": fixed, "earlier_max": bar}
        entry["rank"] = int((past >= value).sum()) + 1
        entry["earlier"] = len(past)
        if len(past) >= MINIMUM_HISTORY:
            entry["detects"] = bool(value > bar and not fixed > bar)
        out["checks"][check] = entry
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("files", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)
    stats = {s: statistics(prepared(read(args.files, s))) for s in SIGNALS}
    report = {s: readings(stats[s]) for s in SIGNALS}
    report["per_issue"] = {s: t.round(5).to_dict("records") for s, t in stats.items()}
    digest = hashlib.sha256()
    for path in sorted(args.files.glob("*.json")):
        digest.update(path.name.encode() + path.read_bytes())
    report["inputs_sha256"] = digest.hexdigest()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
