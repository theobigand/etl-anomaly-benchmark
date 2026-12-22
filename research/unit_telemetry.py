"""Ordered evaluation of the IBM Cloud Console telemetry (Zenodo record 14062900, v1.0).

Protocol: ``docs/roadmap/NATURAL_TELEMETRY_PROTOCOL_2026-12-22.md``. Labels are the producer's
anomaly windows; they are read after every alert exists. This is naturally annotated operations
telemetry, not ETL data. A run needs the panel, exposure ledger and authorization record of
``--evidence`` and the freeze lifted for the purpose by the scope registry.

    python research/unit_telemetry.py --data DIR --evidence DIR --output DIR
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import protocol_engine as pe
import unit_temporal as ut

GROUP, PURPOSE, STUDY = "ibm_cloud_console_v1.0", "descriptive", "ibm-telemetry-2026-12-22"
PINNED = {
    "anomaly_windows.csv": "d87f9add1d127c66dbe6158ae56c2a64",
    "pivoted_data_all.parquet": "d2b515002dadd0a339f682f4b53c6ba1",
}
TIME = "interval_start"
INTERVAL_SECONDS, FEATURES, COLUMNS_PER_READ = 300, 500, 4000
DETECTORS = ("zscore", "iqr", "iforest", "knn", "autoencoder")
SEEDED = ("iforest", "autoencoder")
SEEDS = (20261229, 20261230, 20261231)
DAY, WEEK = 288, 2016
FRACTIONS = {"registered": (0.6, 0.2, 0.2), "early": (0.5, 0.2, 0.3), "late": (0.7, 0.15, 0.15)}


def verify_files(data: Path) -> None:
    for name, expected in PINNED.items():
        with (data / name).open("rb") as handle:
            found = hashlib.file_digest(handle, "md5").hexdigest()
        if found != expected:
            raise ValueError(f"{name} does not match the pinned digest of the record")


def labels_of(times: np.ndarray, windows: pd.DataFrame, width: int = INTERVAL_SECONDS):
    """1 for an interval ``[t, t + width)`` that overlaps a producer window."""
    starts = pd.to_datetime(windows["anomaly_start"], utc=True)
    ends = pd.to_datetime(windows["anomaly_end"], utc=True)
    y = np.zeros(len(times), dtype=bool)
    for start, end in zip(starts, ends, strict=True):
        y |= (times + width > start.timestamp()) & (times <= end.timestamp())
    return y


def select_columns(path: Path, fit_rows: int, count: int = FEATURES) -> list[str]:
    """The ``count`` non-constant columns seen most often in the fit rows; ties by name."""
    import pyarrow.parquet as pq

    file = pq.ParquetFile(path)
    names = [n for n in file.schema_arrow.names if n != TIME]
    found: list[tuple[int, str]] = []
    for at in range(0, len(names), COLUMNS_PER_READ):
        part = file.read(columns=names[at : at + COLUMNS_PER_READ]).slice(0, fit_rows).to_pandas()
        part = part.drop(columns=TIME, errors="ignore")
        seen = part.notna().sum()
        varies = part.max() > part.min()
        found += [(-int(seen[c]), c) for c in part.columns if varies[c]]
    return [name for _, name in sorted(found)[:count]]


def load(data: Path, count: int = FEATURES) -> tuple[pd.DataFrame, pd.Series, np.ndarray]:
    """Features in time order, their times and the labels."""
    import pyarrow.parquet as pq

    path = data / "pivoted_data_all.parquet"
    stamps = pq.read_table(path, columns=[TIME]).column(TIME).to_numpy().astype(np.int64)
    if np.any(np.diff(stamps) <= 0):
        raise ValueError("the intervals are not strictly increasing")
    times = pd.Series(pd.to_datetime(stamps, unit="s", utc=True))
    # the first half lies inside the fit block of every registered split
    columns = select_columns(path, len(stamps) // 2, count)
    x = pq.read_table(path, columns=columns).to_pandas().reset_index(drop=True)
    y = labels_of(stamps, pd.read_csv(data / "anomaly_windows.csv"))
    return x.astype("float64"), times, y


def arms() -> list[dict[str, Any]]:
    """Every registered run; one owner seed list for the seeded detectors."""
    out: list[dict[str, Any]] = []
    for detector in DETECTORS:
        for seed in SEEDS if detector in SEEDED else SEEDS[:1]:
            base = {"detector": detector, "seed": seed}
            for split in FRACTIONS:
                out.append({**base, "split": split, "mode": "batch", "adaptation": "frozen"})
            out.append({**base, "split": "random", "mode": "batch", "adaptation": "frozen"})
            for adaptation in ("frozen", "periodic", "drift"):
                out.append(
                    {**base, "split": "registered", "mode": "micro_batch", "adaptation": adaptation}
                )
    for adaptation in ("frozen", "incremental"):
        out.append(
            {
                "detector": "running_zscore",
                "seed": SEEDS[0],
                "split": "registered",
                "mode": "micro_batch",
                "adaptation": adaptation,
            }
        )
    return out


def arm_id(arm: dict[str, Any]) -> str:
    return "-".join(str(arm[k]) for k in ("detector", "seed", "split", "mode", "adaptation"))


def run_arm(x, times, y, arm: dict[str, Any], make, checkpoint: Path | None = None) -> dict:
    """One registered run and its metrics; the labels enter after the alerts exist."""
    if arm["split"] == "random":
        metrics = ut.random_baseline(x, y, make, seed=arm["seed"])
        return {"arm": arm, "metrics": metrics}
    result = ut.run(
        x,
        times,
        make,
        mode=arm["mode"],
        adaptation=arm["adaptation"],
        batch_size=DAY,
        retrain_every=WEEK,
        drift_window=DAY,
        fractions=FRACTIONS[arm["split"]],
        seed=arm["seed"],
        checkpoint=checkpoint,
    )
    return {
        "arm": arm,
        "metrics": ut.evaluate(result, y),
        "cost": result["cost"],
        "blocks": result["blocks"],
        "failed_blocks": result["failed_blocks"],
        "refits": result["refits"],
        "drift_alarms": len(result["drift_alarms"]),
        "future_rows": len(result["scores"]),
        "future_positives": int(y[result["future_start"] :].sum()),
        "scores": result["scores"],
        "alerts": result["alerts"],
    }


def make_for(name: str, seed: int):
    if name == "running_zscore":
        return ut.RunningZScore
    import unit_executor as ue

    return ue.make_detector(name, seed)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    pe.check_unit_authorization(
        args.evidence / "authorization.json", "P-TS", [GROUP], purpose=PURPOSE
    )
    verify_files(args.data)
    x, times, y = load(args.data)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "columns.json").write_text(json.dumps(list(x.columns)) + "\n")
    for arm in arms():
        name = arm_id(arm)
        target = args.output / f"{name}.json"
        if target.exists():
            continue  # finished arms are kept: resume by running again
        try:
            found = run_arm(x, times, y, arm, make_for(arm["detector"], arm["seed"]))
            scores = found.pop("scores", None)
            if scores is not None:
                pd.DataFrame({"score": scores, "alert": found.pop("alerts")}).to_csv(
                    args.output / f"{name}.scores.csv", index=False
                )
            found["status"] = "completed"
        except Exception as error:  # a failed arm is recorded and stays in the denominator
            found = {"arm": arm, "status": "failed", "error": f"{type(error).__name__}: {error}"}
        target.write_text(json.dumps(found, indent=1, sort_keys=True) + "\n")
        print(name, found["status"], flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
