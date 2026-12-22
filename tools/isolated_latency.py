"""Isolated latency of single-row and micro-batch scoring on the annotated telemetry series.

Protocol: ``docs/roadmap/ISOLATED_LATENCY_PROTOCOL_2026-12-23.md``. Same quiet-machine gate,
calibration probe and seeded order as ``tools/isolated_cost.py``; one fresh process per run.

    python tools/isolated_latency.py --data data/temporal --output DIR
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "research"), str(ROOT / "src")]

from tools import isolated_cost as ic  # noqa: E402

LIMITS = {"load5_per_core": 0.5, "min_free_memory_gb": 2.0, "min_free_disk_gb": 20.0}
EVALUATED_ROWS = 2016  # seven days of five-minute rows, the same for every run
DATASETS = ("ibm", "metropt3")


def plan() -> list[dict]:
    """Every run in the seeded order of the cost campaign; first of each cell is the warm-up."""
    import unit_natural as un

    spec = {
        "tables": [{"group": d, "category": "natural", "train_rows": 0} for d in DATASETS],
        "cells": [
            {"id": f"{protocol}:{detector}"}
            for protocol in ("micro_batch", "stream")
            for detector in un.STREAM_DETECTORS
        ],
        "repetitions": 3,
        "order_seed": 20261223,
    }
    return ic.tasks(spec)


def one(data: Path, dataset: str, cell: str) -> dict:
    import torch
    import unit_natural as un

    torch.set_num_threads(1)
    protocol, detector = cell.split(":")
    un.verify_files(data, dataset)
    series = un.LOADERS[dataset](data)[0]
    end = series.bounds["primary"][1] + EVALUATED_ROWS
    series = replace(series, x=series.x.iloc[:end], y=series.y[:end], times=series.times[:end])
    arm = {
        "detector": detector,
        "seed": un.SEEDS[0],
        "representation": "raw",
        "protocol": protocol,
        "adaptation": "frozen",
        "split": "primary",
    }
    found = un.run_arm(series, arm, un.make_for(detector, arm["seed"]))
    return {"future_rows": found["future_rows"], "failed_blocks": found["failed_blocks"]} | found[
        "cost"
    ]


def summarise(records: list[dict]) -> list[dict]:
    keys = ("initial_fit_seconds", "latency_ms_p50", "latency_ms_p99", "rows_per_second")
    out = []
    for dataset, cell in sorted({(r["table"], r["cell"]) for r in records}):
        runs = [r for r in records if (r["table"], r["cell"]) == (dataset, cell)]
        used = [r for r in runs if not r["warmup"] and r["status"] == "ok"]
        row = {
            "dataset": dataset,
            "cell": cell,
            "repetitions": len(used),
            "failed": sum(r["status"] != "ok" for r in runs),
            "unstable": sum(r["unstable"] for r in used),
        }
        for key in (*keys, "peak_memory_mb"):
            values = [r["measurement"][key] for r in used]
            row[key] = statistics.median(values) if values else None
            row[f"{key}_range"] = [min(values), max(values)] if values else None
        out.append(row)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--one", nargs=2, metavar=("DATASET", "CELL"))
    parser.add_argument("--wait-minutes", type=float, default=30)
    args = parser.parse_args(argv)
    if args.one:
        print(json.dumps(one(args.data, *args.one)))
        return 0
    import protocol_engine as pe
    import unit_natural as un

    pe.check_unit_authorization(
        ROOT / "verification/evidence/natural-temporal-2026-12-23/authorization.json",
        "P-TS",
        [un.GROUPS[d] for d in DATASETS],
        purpose=un.PURPOSE,
    )
    args.output.mkdir(parents=True, exist_ok=True)
    cores = os.cpu_count() or 1
    log = args.output / "runs.jsonl"
    records = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    done = {r["id"] for r in records}
    if not (args.output / "manifest.json").exists():
        manifest = ic.provenance({}, "")
        (args.output / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    env = os.environ | ic.THREADS | {"OBJC_DISABLE_INITIALIZE_FORK_SAFETY": "YES"}
    for task in plan():
        if task["id"] in done:
            continue
        state = ic.wait_until_quiet(LIMITS, cores, args.wait_minutes, args.output)
        before, started = ic.probe(), time.perf_counter()
        command = [sys.executable, __file__, "--data", str(args.data), "--one"]
        run = subprocess.run(
            [*command, task["table"], task["cell"]],
            capture_output=True,
            text=True,
            env=env,
            timeout=1800,
            check=False,
        )
        wall = time.perf_counter() - started
        after, load = ic.probe(), os.getloadavg()[0]
        record = task | {
            "status": "ok" if run.returncode == 0 else "failed",
            "wall_seconds": round(wall, 3),
            "probe_before": round(before, 4),
            "probe_after": round(after, 4),
            "state_before": state,
            "load1_after": load,
            "unstable": abs(after - before) > 0.15 * before
            or load > LIMITS["load5_per_core"] * cores,
        }
        if run.returncode == 0:
            record["measurement"] = json.loads(run.stdout.strip().splitlines()[-1])
        else:
            record["error"] = run.stderr.strip()[-300:]
        records.append(record)
        with log.open("a") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
    (args.output / "summary.json").write_text(json.dumps(summarise(records), indent=1) + "\n")
    print(json.dumps({"recorded": len(records)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
