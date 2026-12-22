"""Uncertainty and paired readings of the annotated-telemetry studies, from stored scores.

Single series (IBM, MetroPT-3): moving-block bootstrap over days. PreDist: bootstrap over
substations. Seeds are averaged before any resampling. Nothing is fitted.

    PYTHONPATH=research:. python tools/natural_analysis.py --store DIR --output JSON
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

SEED, RESAMPLES, DAY_ROWS = 20261223, 1000, 288
BUDGETS = (0.005, 0.01, 0.02)


def ranking(label: np.ndarray, score: np.ndarray) -> dict[str, float] | None:
    """Average precision, its ratio to the positive share (1 is chance) and ROC area."""
    keep = np.isfinite(score)
    label, score = label[keep], score[keep]
    if not label.any() or label.all():
        return None
    share = float(label.mean())
    precision = float(average_precision_score(label, score))
    return {
        "average_precision": precision,
        "lift": precision / share,
        "auroc": float(roc_auc_score(label, score)),
    }


def at_budget(label: np.ndarray, score: np.ndarray, budget: float) -> dict[str, float]:
    """Recall and precision when the top share of the evaluation rows is alerted."""
    k = max(1, int(np.ceil(budget * len(score))))
    top = np.argsort(-np.nan_to_num(score, nan=-np.inf), kind="stable")[:k]
    hit = int(label[top].sum())
    return {"recall": hit / max(int(label.sum()), 1), "precision": hit / k}


def block_interval(
    label: np.ndarray, scores: Sequence[np.ndarray], block: int = DAY_ROWS
) -> dict[str, Any]:
    """Mean over seeds, with a 95% moving-block bootstrap of the rows."""
    point = [ranking(label, s) for s in scores]
    if any(p is None for p in point):
        return {}
    rng = np.random.default_rng(SEED)
    n = len(label)
    block = min(block, n)
    draws: dict[str, list[float]] = {k: [] for k in point[0]}
    for _ in range(RESAMPLES):
        starts = rng.integers(0, n - block + 1, int(np.ceil(n / block)))
        rows = np.concatenate([np.arange(s, s + block) for s in starts])[:n]
        found = [ranking(label[rows], s[rows]) for s in scores]
        if any(f is None for f in found):
            continue  # a resample without positives has no ranking
        for key in draws:
            draws[key].append(float(np.mean([f[key] for f in found])))
    return {
        key: {
            "mean": float(np.mean([p[key] for p in point])),
            "lo95": float(np.quantile(values, 0.025)) if values else None,
            "hi95": float(np.quantile(values, 0.975)) if values else None,
        }
        for key, values in draws.items()
    }


def unit_interval(values: pd.Series) -> dict[str, Any]:
    """Mean over units with a 95% bootstrap over units."""
    array = values.dropna().to_numpy(dtype=float)
    out: dict[str, Any] = {"units": len(array), "mean": None, "lo95": None, "hi95": None}
    if len(array):
        out["mean"] = float(array.mean())
    if len(array) >= 3:
        rng = np.random.default_rng(SEED)
        means = array[rng.integers(0, len(array), (RESAMPLES, len(array)))].mean(axis=1)
        out["lo95"], out["hi95"] = (float(q) for q in np.quantile(means, [0.025, 0.975]))
    return out


def records(directory: Path) -> pd.DataFrame:
    """One row per logged arm of the multi-dataset study."""
    rows = []
    for log in sorted(directory.glob("*/*.jsonl")):
        for line in log.read_text().splitlines():
            entry = json.loads(line)
            metrics = entry.get("metrics", {})
            rows.append(
                {
                    "dataset": log.parent.name,
                    "series": entry["series"],
                    "unit": entry["unit"],
                    "id": entry["id"],
                    "status": entry["status"],
                    **entry["arm"],
                    **{
                        k: metrics.get(k)
                        for k in (
                            "recall",
                            "false_alert_rate",
                            "auroc",
                            "average_precision",
                            "events",
                            "events_detected",
                            "median_delay_rows",
                        )
                    },
                    "future_rows": entry.get("future_rows"),
                    "future_positives": entry.get("future_positives"),
                    "refits": entry.get("refits"),
                    "drift_alarms": entry.get("drift_alarms"),
                    "latency_ms_p50": entry.get("cost", {}).get("latency_ms_p50"),
                    "latency_ms_p99": entry.get("cost", {}).get("latency_ms_p99"),
                }
            )
    table = pd.DataFrame(rows)
    share = table["future_positives"] / table["future_rows"]
    table["lift"] = table["average_precision"] / share.where(share > 0)
    return table


def single_series(table: pd.DataFrame, directory: Path) -> list[dict[str, Any]]:
    """Intervals of the batch arms of a one-series dataset, seeds averaged."""
    out = []
    batch = table[(table["protocol"] == "batch") & (table["split"] != "random")]
    batch = batch[batch["dataset"] != "predist"]
    keys = ["dataset", "detector", "representation", "split"]
    for values, part in batch[batch["status"] == "completed"].groupby(keys):
        stored = [
            np.load(directory / values[0] / f"{s}--{i}.npz")
            for s, i in part[["series", "id"]].to_numpy()
        ]
        label = stored[0]["label"].astype(bool)
        scores = [f["score"] for f in stored]
        out.append(
            {
                **dict(zip(keys, values, strict=True)),
                "seeds": len(scores),
                "rows": len(label),
                "positives": int(label.sum()),
                "ranking": block_interval(label, scores),
                "budgets": {
                    str(b): {
                        k: float(np.mean([at_budget(label, s, b)[k] for s in scores]))
                        for k in ("recall", "precision")
                    }
                    for b in BUDGETS
                },
            }
        )
    return out


def by_unit(table: pd.DataFrame) -> list[dict[str, Any]]:
    """PreDist: seeds and series averaged within a substation, then over substations."""
    part = table[(table["dataset"] == "predist") & (table["status"] == "completed")]
    part = part.assign(kind=np.where(part["series"].str.contains("-fault"), "fault", "normal"))
    out = []
    for (detector, representation, kind), group in part.groupby(
        ["detector", "representation", "kind"]
    ):
        metrics = (
            ("recall", "false_alert_rate", "auroc", "lift")
            if kind == "fault"
            else ("false_alert_rate",)
        )
        unit = group.groupby("unit")[list(metrics)].mean()
        row = {"detector": detector, "representation": representation, "kind": kind}
        row |= {m: unit_interval(unit[m]) for m in metrics}
        if kind == "fault":
            events = group.groupby("series")["events_detected"].mean()
            row["events_detected_share"] = float((events > 0).mean())
        out.append(row)
    return out


def paired(table: pd.DataFrame, factor: str, a: str, b: str) -> list[dict[str, Any]]:
    """``a`` minus ``b`` of one factor, paired by series, detector and the other settings."""
    keys = [
        "dataset",
        "unit",
        "series",
        "detector",
        "seed",
        "split",
        "protocol",
        "adaptation",
        "representation",
    ]
    keys.remove(factor)
    done = table[table["status"] == "completed"]
    wide = done.pivot_table(index=keys, columns=factor, values=["auroc", "lift"])
    out = []
    for metric in ("auroc", "lift"):
        if (metric, a) not in wide or (metric, b) not in wide:
            continue
        diff = (wide[(metric, a)] - wide[(metric, b)]).dropna()
        for (dataset, detector), part in diff.groupby(level=["dataset", "detector"]):
            unit = part.groupby(level="unit").mean()
            out.append(
                {
                    "dataset": dataset,
                    "detector": detector,
                    "metric": metric,
                    "contrast": f"{a} minus {b}",
                    **unit_interval(unit),
                }
            )
    return out


def build(directory: Path) -> dict[str, Any]:
    table = records(directory)
    single = table[table["dataset"] != "predist"]
    primary = table[(table["protocol"] == "batch") & (table["split"] == "primary")]
    stream = single[single["protocol"] != "batch"]
    columns = [
        "dataset",
        "protocol",
        "detector",
        "adaptation",
        "status",
        "recall",
        "false_alert_rate",
        "auroc",
        "lift",
        "refits",
        "drift_alarms",
        "latency_ms_p50",
        "latency_ms_p99",
    ]
    return {
        "status": "exploratory; natural operations telemetry, never pooled across datasets",
        "arms": {
            d: {"planned": len(g), "completed": int((g["status"] == "completed").sum())}
            for d, g in table.groupby("dataset")
        },
        "single_series": single_series(table, directory),
        "predist": by_unit(primary),
        "temporal_minus_raw": paired(
            table[table["protocol"] == "batch"], "representation", "temporal", "raw"
        ),
        "chronological_minus_random": paired(
            table[(table["protocol"] == "batch") & table["split"].isin(["primary", "random"])],
            "split",
            "primary",
            "random",
        ),
        "streaming": json.loads(stream[columns].to_json(orient="records")),
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    report = build(args.store)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report["arms"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
