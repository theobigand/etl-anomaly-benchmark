"""Recalibrate the stored scores of the multi-dataset study (CALIBRATION_PROTOCOL_2026-12-24).

    PYTHONPATH=research:. python tools/calibration_study.py --store DIR \
        --output JSON --data DIR

No detector is refitted. Labels stored beside the scores are used to evaluate, never to set a
deployable threshold.
"""

from __future__ import annotations

import argparse
import json
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import calibration as cal
import numpy as np
import pandas as pd
import unit_natural as un
import unit_temporal as ut

from tools import natural_analysis as na

ROWS_PER_HOUR = {"ibm": 12, "metropt3": 12, "predist": 1}
TARGET = 1.0 - cal.QUANTILE
BAND = (0.005, 0.02)
METHODS = (*cal.METHODS, "oracle")
ADAPTIVE = tuple(m for m in METHODS if m != "fixed")


def weekly(alerts: np.ndarray, label: np.ndarray, week: int) -> list[float]:
    """False-alert share of normal rows in each week that has normal rows."""
    out = []
    for lo in range(0, len(alerts), week):
        normal = ~label[lo : lo + week]
        if normal.any():
            out.append(float(alerts[lo : lo + week][normal].mean()))
    return out


def weeks_to_return(shares: list[float], limit: float = BAND[1]) -> list[int | None]:
    """Length of every run of weeks above the limit; ``None`` for a run still open at the end."""
    out: list[int | None] = []
    run = 0
    for share in shares:
        if share > limit:
            run += 1
        elif run:
            out.append(run)
            run = 0
    return [*out, None] if run else out


def measure(alerts: np.ndarray, score: np.ndarray, label: np.ndarray, rph: int) -> dict[str, Any]:
    result = {
        "complete": True,
        "future_start": 0,
        "alerts": alerts,
        "scores": score,
        "drift_alarms": [],
    }
    found = ut.evaluate(result, label)
    shares = weekly(alerts, label, 24 * 7 * rph)
    returns = weeks_to_return(shares)
    closed = [r for r in returns if r is not None]
    return {
        "false_alert_rate": found["false_alert_rate"],
        "recall": found["recall"],
        "events": found["events"],
        "events_detected": found["events_detected"],
        "median_delay_rows": found["median_delay_rows"],
        "weeks_in_band": float(np.mean([BAND[0] <= s <= BAND[1] for s in shares]))
        if shares
        else None,
        "median_weeks_to_return": float(np.median(closed)) if closed else None,
        "never_returned": sum(r is None for r in returns),
    }


def block_difference(
    a: np.ndarray, b: np.ndarray, within: np.ndarray, block: int
) -> dict[str, Any]:
    """Mean of a - b over the rows of ``within``, with a 95% moving-block bootstrap of all rows."""
    if not within.any():
        return {}
    gap = a.astype(float) - b.astype(float)
    n, block = len(gap), min(block, len(gap))
    rng = np.random.default_rng(na.SEED)
    means = []
    for _ in range(na.RESAMPLES):
        starts = rng.integers(0, n - block + 1, int(np.ceil(n / block)))
        rows = (starts[:, None] + np.arange(block)).ravel()[:n]
        if within[rows].any():
            means.append(float(gap[rows][within[rows]].mean()))
    lo, hi = np.quantile(means, [0.025, 0.975])
    return {"mean": float(gap[within].mean()), "lo95": float(lo), "hi95": float(hi)}


def diagnose(score: np.ndarray, alerts: np.ndarray, label: np.ndarray) -> dict[str, Any]:
    """What the fixed threshold did, against the normal scores it was applied to."""
    quiet = score[~alerts & np.isfinite(score)]
    normal = score[~label & np.isfinite(score)]
    hit = alerts.astype(float)
    return {
        "threshold_floor": float(quiet.max()) if len(quiet) else None,
        "normal_q99": float(np.quantile(normal, cal.QUANTILE)) if len(normal) else None,
        "alert_lag1": float(np.corrcoef(hit[:-1], hit[1:])[0, 1])
        if 0 < hit.sum() < len(hit)
        else None,
        "rows": len(score),
        "positive_share": float(label.mean()),
    }


def calibration_blocks(series: Sequence[Any]) -> list[dict[str, Any]]:
    """Size and labelled share of each block the stored thresholds were calibrated on."""
    return [
        {
            "dataset": s.dataset,
            "series": s.name,
            "split": split,
            "rows": cal_end - fit_end,
            "positive_share": float(np.mean(s.y[fit_end:cal_end])) if cal_end > fit_end else None,
        }
        for s in series
        for split, (fit_end, cal_end) in s.bounds.items()
    ]


def arm(path: Path, entry: dict[str, Any], dataset: str) -> list[dict[str, Any]]:
    stored = np.load(path)
    score, fixed = stored["score"].astype(float), stored["alert"].astype(bool)
    label = stored["label"].astype(bool)
    rph = ROWS_PER_HOUR[dataset]
    day = 24 * rph
    key = {"dataset": dataset, "series": entry["series"], "unit": entry["unit"], **entry["arm"]}
    out = []
    for method in METHODS:
        clock = time.perf_counter()
        alerts = (
            cal.oracle(score, label, day)
            if method == "oracle"
            else cal.calibrate(score, fixed, day, method)["alerts"]
        )
        seconds = time.perf_counter() - clock
        row = key | {"method": method, "seconds_per_row": seconds / len(score)}
        row |= measure(alerts, score, label, rph)
        if method == "fixed":
            row |= diagnose(score, alerts, label)
        elif dataset != "predist":
            row["far_minus_fixed"] = block_difference(alerts, fixed, ~label, day)
            row["recall_minus_fixed"] = block_difference(alerts, fixed, label, day)
        out.append(row)
    return out


def collect(store: Path) -> pd.DataFrame:
    """Every frozen batch arm and every stored periodic-refit arm, recalibrated."""
    rows: list[dict[str, Any]] = []
    for log in sorted(store.glob("*/*.jsonl")):
        for line in log.read_text().splitlines():
            entry = json.loads(line)
            chosen = entry["arm"]
            frozen = chosen["protocol"] == "batch" and chosen["split"] != "random"
            refit = chosen["protocol"] == "micro_batch" and chosen["adaptation"] == "periodic"
            if entry["status"] != "completed" or not (frozen or refit):
                continue
            path = log.parent / f"{entry['series']}--{entry['id']}.npz"
            found = arm(path, entry, log.parent.name)
            rows += found if frozen else [r for r in found if r["method"] == "fixed"]
    return pd.DataFrame(rows)


def summarise(table: pd.DataFrame) -> dict[str, Any]:
    """Per dataset, detector, representation, split and method; seeds averaged, never pooled."""
    keys = ["dataset", "detector", "representation", "split", "method"]
    numbers = [
        "false_alert_rate",
        "recall",
        "weeks_in_band",
        "median_weeks_to_return",
        "never_returned",
        "events",
        "events_detected",
        "median_delay_rows",
        "seconds_per_row",
    ]
    frozen = table[table["adaptation"] == "frozen"]
    single = []
    for found, part in frozen[frozen["dataset"] != "predist"].groupby(keys):
        row = dict(zip(keys, found, strict=True)) | part[numbers].mean().to_dict()
        for name in ("far_minus_fixed", "recall_minus_fixed"):
            values = [v for v in part.get(name, []) if isinstance(v, dict) and v]
            if values:
                row[name] = {k: float(np.mean([v[k] for v in values])) for k in values[0]}
        single.append(row)
    predist = []
    part = frozen[frozen["dataset"] == "predist"].assign(
        kind=lambda t: np.where(t["series"].str.contains("-fault"), "fault", "normal")
    )
    unit = part.groupby(["detector", "representation", "kind", "method", "unit"])[
        ["false_alert_rate", "recall"]
    ].mean()
    for found, group in unit.groupby(level=[0, 1, 2, 3]):
        row = dict(zip(["detector", "representation", "kind", "method"], found, strict=True))
        for name in ("false_alert_rate", "recall"):
            row[name] = na.unit_interval(group[name])
            base = unit.loc[(*found[:3], "fixed"), name]
            values = group[name].droplevel([0, 1, 2, 3])
            row[f"{name}_minus_fixed"] = na.unit_interval(values - base)
        predist.append(row)
    refit = table[table["adaptation"] == "periodic"]
    return {
        "status": "exploratory, outcome-exposed data; protocol of 2026-12-23",
        "target_false_alert_rate": TARGET,
        "single_series": single,
        "predist": predist,
        "periodic_refit": refit.groupby(["dataset", "detector"])[numbers]
        .mean()
        .reset_index()
        .to_dict("records"),
        "diagnosis": frozen[frozen["method"] == "fixed"]
        .groupby(["dataset", "detector", "representation", "split"])[
            [
                "false_alert_rate",
                "threshold_floor",
                "normal_q99",
                "alert_lag1",
                "rows",
                "positive_share",
            ]
        ]
        .agg(["mean", "std"])
        .pipe(lambda t: t.set_axis(["_".join(c) for c in t.columns], axis=1))
        .reset_index()
        .to_dict("records"),
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--data", type=Path, help="data/temporal, for the calibration blocks")
    args = parser.parse_args(argv)
    table = collect(args.store)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    summary = summarise(table)
    if args.data:
        summary["calibration_blocks"] = [
            row for load in un.LOADERS.values() for row in calibration_blocks(load(args.data))
        ]
    text = json.dumps(summary, indent=1, default=float)
    args.output.write_text(text.replace("NaN", "null") + "\n")
    print(json.dumps({"rows": len(table)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
