"""Summarise an isolated cost campaign: medians, spread, instability flags, failures, ratios.

python tools/isolated_cost_analysis.py --run DIR --spec SPEC.json --output report.json
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import median
from typing import Any

STAGES = ("preprocessing", "fit", "score", "end_to_end")


def quartiles(values: list[float]) -> tuple[float, float, float]:
    """Median and the quartiles by linear interpolation."""
    ordered = sorted(values)

    def at(p: float) -> float:
        position = p * (len(ordered) - 1)
        low = int(position)
        high = min(low + 1, len(ordered) - 1)
        return ordered[low] + (ordered[high] - ordered[low]) * (position - low)

    return at(0.5), at(0.25), at(0.75)


def unstable(record: dict, spec: dict) -> bool:
    limits = spec["instability"]
    before, after = record["probe_before"], record["probe_after"]
    drift = abs(after / before - 1.0) if before else 1.0
    load = record["load1_after"] > spec["limits"]["load5_per_core"] * spec.get("cores", 10)
    return drift > limits["probe_drift"] or load


def spread(values: list[float]) -> dict[str, Any]:
    mid, q1, q3 = quartiles(values)
    return {
        "median": round(mid, 4),
        "q1": round(q1, 4),
        "q3": round(q3, 4),
        "relative_iqr": round((q3 - q1) / mid, 4) if mid else None,
    }


def cell_summary(runs: list[dict], spec: dict) -> dict[str, Any]:
    measured = [r for r in runs if not r["warmup"]]
    ok = [r for r in measured if r["status"] == "ok"]
    out: dict[str, Any] = {
        "planned": len(measured),
        "ok": len(ok),
        "timeouts": sum(r["status"] == "timeout" for r in measured),
        "failures": sum(r["status"] == "failed" for r in measured),
        "warmup_failures": sum(r["warmup"] and r["status"] != "ok" for r in runs),
        "unstable_runs": sum(unstable(r, spec) for r in ok),
    }
    if not ok:
        return out
    m = [r["measurement"] for r in ok]
    if "rss_mb" not in m[0]:  # an overhead cell: its own timings, no detector stages
        key = "median_ms_per_load" if "median_ms_per_load" in m[0] else "seconds"
        out["overhead_unit"] = "ms per load" if key == "median_ms_per_load" else "seconds"
        out["overhead"] = {name: spread([x[key][name] for x in m]) for name in m[0][key]}
        return out
    for stage in STAGES:
        out[stage] = spread([x["seconds"][stage] for x in m])
    out["score_ms_per_1000_units"] = spread([x["score_ms_per_1000_units"] for x in m])
    out["peak_rss_mb"] = spread([x["rss_mb"]["peak"] for x in m])
    out["rss_increase_mb"] = spread([x["rss_mb"]["peak"] - x["rss_mb"]["after_load"] for x in m])
    if "footprint_mib" in m[0]:
        base = [x["footprint_mib"] for x in m]
        memory = {
            "baseline": spread([x["baseline"] for x in base]),
            "end_to_end_peak": spread([x["end_to_end_peak"] for x in base]),
            "end_to_end_above_baseline": spread(
                [x["end_to_end_peak"] - x["baseline"] for x in base]
            ),
        }
        for phase in base[0]["phases"]:
            for key in ("peak", "end", "peak_above_start"):
                memory[f"{phase}_{key}"] = spread([x["phases"][phase][key] for x in base])
        out["footprint_mib"] = memory
    if "serving" in m[0]:
        out["serving"] = {
            size: {
                key: spread([x["serving"]["batches"][size][key] for x in m])
                for key in ("median_ms", "p95_ms", "rows_per_second")
            }
            for size in m[0]["serving"]["batches"]
        }
    out["train_rows"], out["fit_rows"] = m[0]["train_rows"], m[0]["fit_rows"]
    out["features"] = m[0].get("features")
    if "tuning" in m[0]:
        out["configurations"] = m[0]["tuning"]["configurations"]
        out["tuning_trial_seconds"] = spread([x["tuning"]["trial_seconds"] for x in m])
    iterations = [x["iterations"] for x in m if x.get("iterations") is not None]
    if iterations:
        out["iterations"] = spread([float(i) for i in iterations])
    flags = [x["converged"] for x in m if x.get("converged") is not None]
    if flags:
        out["converged_share"] = round(sum(bool(f) for f in flags) / len(flags), 3)
    out["recall_at_k"] = spread([x["recall_at_k"] for x in m])
    out["flag"] = (
        "unstable"
        if out["end_to_end"]["relative_iqr"] is not None
        and out["end_to_end"]["relative_iqr"] > spec["instability"]["relative_iqr"]
        else "ok"
    )
    return out


def ratios(cells: dict[str, dict[str, dict]], numerator: str, denominator: str, stage: str) -> dict:
    """Median of a stage for ``numerator`` over ``denominator`` on each table where both exist."""
    per_table = {}
    for table, row in cells.items():
        a, b = row.get(numerator), row.get(denominator)
        if a and b and stage in a and stage in b and b[stage]["median"]:
            per_table[table] = round(a[stage]["median"] / b[stage]["median"], 3)
    if not per_table:
        return {"tables": 0}
    values = list(per_table.values())
    return {
        "tables": len(values),
        "median": round(median(values), 3),
        "min": min(values),
        "max": max(values),
        "per_table": per_table,
    }


COMPARISONS = {
    "capped_over_uncapped": [
        (f"{d}_cap5000", d) for d in ("iforest", "knn", "autoencoder", "vae", "deep_svdd", "lunar")
    ],
    "tuned_over_default": [
        ("iforest_tuned", "iforest"),
        ("knn_tuned", "knn"),
        ("autoencoder_lean", "autoencoder"),
    ],
    "family": [
        ("iforest", "zscore"),
        ("knn", "zscore"),
        ("autoencoder", "zscore"),
        ("vae", "zscore"),
        ("deep_svdd", "zscore"),
        ("lunar", "zscore"),
        ("autoencoder", "iforest"),
        ("lunar", "knn"),
    ],
}


def analyse(records: list[dict], spec: dict) -> dict[str, Any]:
    spec = {**spec, "cores": spec.get("cores", 10)}
    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for record in records:
        grouped[(record["table"], record["cell"])].append(record)
    cells: dict[str, dict[str, dict]] = defaultdict(dict)
    for (table, cell), runs in grouped.items():
        cells[table][cell] = cell_summary(runs, spec)
    comparisons = {
        name: {
            f"{a} / {b}": {stage: ratios(cells, a, b, stage) for stage in ("fit", "end_to_end")}
            for a, b in pairs
        }
        for name, pairs in COMPARISONS.items()
    }
    runs_total = len(records)
    return {
        "study": spec["study"],
        "runs_recorded": runs_total,
        "runs_ok": sum(r["status"] == "ok" for r in records),
        "runs_timeout": sum(r["status"] == "timeout" for r in records),
        "runs_failed": sum(r["status"] == "failed" for r in records),
        "runs_flagged_unstable": sum(unstable(r, spec) for r in records if r["status"] == "ok"),
        "cells": cells,
        "comparisons": comparisons,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    records = [json.loads(x) for x in (args.run / "runs.jsonl").read_text().splitlines()]
    report = analyse(records, json.loads(args.spec.read_text()))
    manifest = json.loads((args.run / "manifest.json").read_text())
    report["machine"] = {k: manifest[k] for k in ("cpu", "cores", "memory_gb", "os", "python")}
    report["libraries"] = manifest["libraries"]
    report["spec_sha256"] = manifest["spec_sha256"]
    args.output.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k.startswith("runs_")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
