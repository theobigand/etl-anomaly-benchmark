"""Run and summarise the temporal score-quality study (TEMPORAL_QUALITY_HYBRID_PROTOCOL_2026-12-23).

    PYTHONPATH=research:. python tools/temporal_quality_study.py run --store DIR --dataset NAME
    PYTHONPATH=research:. python tools/temporal_quality_study.py report --store DIR --output JSON

A rerun skips the arms already in the log. Labels enter only in ``report``.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import calibration as cal
import numpy as np
import pandas as pd
import protocol_engine as pe
import temporal_quality as tq
import unit_natural as un
import unit_telemetry as tm
import unit_temporal as ut
from sklearn.metrics import average_precision_score

from tools import natural_analysis as na

EVIDENCE = Path("verification/evidence/temporal-quality-2026-12-23")
DETECTORS = ("zscore", "iqr", "pca", "knn", "iforest", "linear_forecast")
REPRESENTATIONS = ("raw", "temporal", "residual")
IBM_ONLY = ("signals", "signals_residual")
SMOOTH_ROWS = {"ibm": 12, "metropt3": 12, "predist": 24}
PRIMARY = {"ibm": "signals", "metropt3": "residual", "predist": "residual"}


def ibm_signals(data: Path, cache: Path) -> pd.DataFrame:
    """Service signals over every column of the panel, computed once and cached in the store."""
    if cache.exists():
        return pd.read_parquet(cache)
    import pyarrow.parquet as pq

    path = data / "ibm_cloud_console" / "pivoted_data_all.parquet"
    names = pq.ParquetFile(path).schema_arrow.names
    stems = sorted({n.rsplit("_", 1)[0] for n in names if n.endswith("_count")})
    present = set(names)

    def chunks():
        for at in range(0, len(stems), 1500):
            wanted = [f"{s}_{k}" for s in stems[at : at + 1500] for k in ("count", "avg", "max")]
            yield pq.read_table(path, columns=[n for n in wanted if n in present]).to_pandas()

    out = tq.service_signals(chunks()).astype("float64")
    out.to_parquet(cache)
    return out


def series_of(data: Path, dataset: str, store: Path) -> list[tuple[Any, dict, list]]:
    """Each series with its raw representations and its (name, fit end, threshold end, end)."""
    out = []
    for s in un.LOADERS[dataset](data):
        if dataset == "predist":
            fit_end, cal_end = s.bounds["primary"]
            folds = [("producer", fit_end, cal_end, len(s.x))]
        else:
            folds = tq.calendar_folds(s.times, s.rows_per_hour)
        x = {"raw": s.x}
        if dataset == "ibm":
            path = data / "ibm_cloud_console" / "pivoted_data_all.parquet"
            # columns are chosen on rows before the first threshold month only
            columns = tm.select_columns(path, folds[0][1], un.IBM_COLUMNS)
            x["raw"] = pd.read_parquet(path, columns=columns).astype("float64")
            x["signals"] = ibm_signals(data, store / "ibm_signals.parquet")
        out.append((s, x, folds))
    return out


def represent(x: dict, name: str, s: Any) -> pd.DataFrame:
    if name == "temporal":
        return un.temporal_features(x["raw"], s.times, s.rows_per_hour)
    if name == "residual":
        return tq.residual(x["raw"], s.rows_per_hour)
    if name == "signals_residual":
        return tq.residual(x["signals"], s.rows_per_hour)
    return x[name]


def make_for(detector: str, seed: int):
    if detector == "linear_forecast":
        return tq.LinearForecast
    return un.make_for(detector, seed)


def score_arm(frame: pd.DataFrame, folds: list, detector: str, seed: int) -> dict[str, Any]:
    """Scores of the threshold rows and of the evaluated rows of every fold."""
    arrays: dict[str, np.ndarray] = {}
    fit_seconds = score_seconds = 0.0
    for name, fit_end, cal_end, end in folds:
        clock = time.perf_counter()
        transform = ut.PastTransform().fit(frame.iloc[:fit_end])
        model = make_for(detector, seed)().fit(transform.transform(frame.iloc[:fit_end]))
        fit_seconds += time.perf_counter() - clock
        clock = time.perf_counter()
        scores = np.asarray(model.score(transform.transform(frame.iloc[fit_end:end])), dtype=float)
        score_seconds += time.perf_counter() - clock
        arrays[f"cal_{name}"] = scores[: cal_end - fit_end]
        arrays[f"eval_{name}"] = scores[cal_end - fit_end :]
    return {"arrays": arrays, "fit_seconds": fit_seconds, "score_seconds": score_seconds}


def run(data: Path, store: Path, dataset: str, shard: str) -> int:
    pe.check_unit_authorization(
        EVIDENCE / "authorization.json", "P-TS", [un.GROUPS[dataset]], purpose=un.PURPOSE
    )
    un.verify_files(data, dataset)
    index, count = (int(part) for part in shard.split("/"))
    out = store / dataset
    out.mkdir(parents=True, exist_ok=True)
    names = (*REPRESENTATIONS, *(IBM_ONLY if dataset == "ibm" else ()))
    for s, x, folds in series_of(data, dataset, store)[index::count]:
        log = out / f"{s.name}.jsonl"
        done = set()
        if log.exists():
            done = {json.loads(line)["id"] for line in log.read_text().splitlines()}
        for representation in names:
            frame = None
            for detector in DETECTORS:
                for seed in un.SEEDS if detector == "iforest" else un.SEEDS[:1]:
                    arm = f"{representation}-{detector}-{seed}"
                    if arm in done:
                        continue
                    record = {"id": arm, "series": s.name, "unit": s.unit, "rows": len(s.x)}
                    record |= {"representation": representation, "detector": detector}
                    record |= {"seed": seed, "folds": folds}
                    try:
                        frame = represent(x, representation, s) if frame is None else frame
                        found = score_arm(frame, folds, detector, seed)
                        np.savez_compressed(out / f"{s.name}--{arm}.npz", **found.pop("arrays"))
                        record |= found | {"status": "completed", "columns": frame.shape[1]}
                    except Exception as error:  # stays in the denominator
                        record |= {"status": "failed", "error": f"{type(error).__name__}: {error}"}
                    with log.open("a") as handle:
                        handle.write(json.dumps(record, sort_keys=True) + "\n")
        print(s.name, flush=True)
    return 0


def judge(stored: Any, folds: list, label: np.ndarray, rows: int, day: int) -> dict[str, Any]:
    """Metrics of one arm at one smoothing: ranking per month and both operating rules."""
    ranked, months = [], []
    alerts: dict[str, list[np.ndarray]] = {"fixed": [], "rolling7": []}
    scored = []
    for name, _, cal_end, end in folds:
        before = tq.smooth(stored[f"cal_{name}"], rows)
        after = tq.smooth(np.r_[stored[f"cal_{name}"], stored[f"eval_{name}"]], rows)
        after = after[len(before) :]
        y = label[cal_end:end]
        fixed = after > np.nanquantile(before, cal.QUANTILE)
        both = np.r_[before, after]
        stored_alerts = both > np.nanquantile(before, cal.QUANTILE)
        rolled = cal.calibrate(both, stored_alerts, day, "rolling7")["alerts"][len(before) :]
        ranked.append((after, y))
        alerts["fixed"].append(fixed)
        alerts["rolling7"].append(rolled)
        scored.append((after, y))
        both_classes = 0 < y.sum() < len(y)
        months.append(
            {
                "month": name,
                "rows": len(y),
                "positive_rows": int(y.sum()),
                "auroc": tq.monthly_auroc([(after, y)]),
                "average_precision": float(average_precision_score(y, after))
                if both_classes
                else None,
            }
        )
    y = np.concatenate([part[1] for part in scored])
    weights = [m["positive_rows"] for m in months if m["average_precision"] is not None]
    values = [m["average_precision"] for m in months if m["average_precision"] is not None]
    out: dict[str, Any] = {
        "auroc": tq.monthly_auroc(ranked),
        "average_precision": float(np.average(values, weights=weights)) if weights else None,
        "positive_share": float(y.mean()),
        "months": months,
        "ranked": ranked,
    }
    for rule, parts in alerts.items():
        found = ut.evaluate(
            {
                "complete": True,
                "future_start": 0,
                "alerts": np.concatenate(parts),
                "scores": np.zeros(len(y)),
                "drift_alarms": [],
            },
            y,
        )
        out[rule] = {
            k: found[k]
            for k in (
                "recall",
                "false_alert_rate",
                "events",
                "events_detected",
                "median_delay_rows",
            )
        }
    return out


def mean_of(values: Sequence[Any]) -> float | None:
    kept = [v for v in values if v is not None]
    return float(np.mean(kept)) if kept else None


def cells(found: list[dict[str, Any]]) -> dict[str, Any]:
    """Average over seeds of one detector, representation and smoothing."""
    out = {k: mean_of([f[k] for f in found]) for k in ("auroc", "average_precision")}
    out["positive_share"] = found[0]["positive_share"]
    for rule in ("fixed", "rolling7"):
        out[rule] = {k: mean_of([f[rule][k] for f in found]) for k in found[0][rule]}
    return out


def report(data: Path, store: Path) -> dict[str, Any]:
    out: dict[str, Any] = {"status": "exploratory, outcome-exposed data", "datasets": {}}
    for dataset in ("ibm", "metropt3", "predist"):
        day = 24 * (1 if dataset == "predist" else 12)
        labels = {s.name: s.y for s in un.LOADERS[dataset](data)}
        judged: dict[tuple, list] = {}
        status = {"completed": 0, "failed": 0}
        cost: dict[tuple, list] = {}
        folds_of = {}
        for log in sorted((store / dataset).glob("*.jsonl")):
            for line in log.read_text().splitlines():
                entry = json.loads(line)
                status[entry["status"]] += 1
                if entry["status"] != "completed":
                    continue
                key = (entry["representation"], entry["detector"])
                cost.setdefault(key, []).append((entry["fit_seconds"], entry["score_seconds"]))
                folds_of[entry["series"]] = entry["folds"]
                stored = np.load(log.parent / f"{entry['series']}--{entry['id']}.npz")
                for smoothing, rows in (("none", 1), ("mean", SMOOTH_ROWS[dataset])):
                    found = judge(stored, entry["folds"], labels[entry["series"]], rows, day)
                    where = (*key, smoothing, entry["series"], entry["unit"])
                    judged.setdefault(where, []).append(found)
        summary: dict[str, Any] = {"arms": status, "cells": [], "primary": []}
        for key in sorted({k[:3] for k in judged}):
            series = {k[3:]: v for k, v in judged.items() if k[:3] == key}
            row = dict(zip(("representation", "detector", "smoothing"), key, strict=True))
            per = {name: cells(found) for name, found in series.items()}
            if dataset == "predist":
                table = pd.DataFrame(
                    [
                        {"unit": name[1], "auroc": v["auroc"]}
                        | {f"{r}_{m}": v[r][m] for r in ("fixed", "rolling7") for m in v[r]}
                        | {"average_precision": v["average_precision"]}
                        for name, v in per.items()
                    ]
                )
                row |= table.groupby("unit").mean().mean().to_dict()
                row["series"] = len(table)
            else:
                ((name, value),) = per.items()
                row |= value
                row["months"] = series[name][0]["months"]
            seconds = np.array(cost[key[:2]])
            row["fit_seconds"], row["score_seconds"] = seconds.mean(axis=0).tolist()
            summary["cells"].append(row)
        primary = PRIMARY[dataset]
        for detector in DETECTORS:
            new = {k[3:]: v for k, v in judged.items() if k[:3] == (primary, detector, "none")}
            old = {k[3:]: v for k, v in judged.items() if k[:3] == ("raw", detector, "none")}
            common = sorted(set(new) & set(old))
            row = {"representation": primary, "against": "raw", "detector": detector}
            if dataset == "predist":
                gaps = pd.Series(
                    {
                        name: mean_of([f["auroc"] for f in new[name]])
                        - mean_of([f["auroc"] for f in old[name]])
                        for name in common
                        if mean_of([f["auroc"] for f in new[name]]) is not None
                    }
                )
                gaps.index = pd.Index([name[1] for name in gaps.index])
                row |= na.unit_interval(gaps.groupby(level=0).mean())
            else:
                for name in common:
                    found = [
                        tq.auroc_difference(a["ranked"], b["ranked"], day)
                        for a, b in zip(new[name], old[name], strict=True)
                    ]
                    found = [f for f in found if f]
                    row |= {k: mean_of([f[k] for f in found]) for k in found[0]} if found else {}
            summary["primary"].append(row)
        summary["folds"] = next(iter(folds_of.values()), []) if dataset != "predist" else "producer"
        out["datasets"][dataset] = summary
    return out


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("run", "report"))
    parser.add_argument("--data", type=Path, default=Path("data/temporal"))
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--dataset", choices=sorted(un.GROUPS))
    parser.add_argument("--shard", default="0/1")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    if args.command == "run":
        return run(args.data, args.store, args.dataset, args.shard)
    text = json.dumps(report(args.data, args.store), indent=1, default=float)
    args.output.write_text(text.replace("NaN", "null") + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
