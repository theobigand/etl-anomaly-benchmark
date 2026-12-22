"""Ordered evaluation on several naturally annotated telemetry datasets.

Protocols: ``docs/roadmap/NATURAL_BATCH_PROTOCOL_2026-12-23.md`` and its micro-batch and streaming
companions. Three independent producers: IBM cloud console, Porto metro compressor (MetroPT-3) and
enercity district heating substations (PreDist). All are operations telemetry, not ETL data.
Every feature at a row uses that row and earlier rows only; labels are read after the alerts exist.

    python research/unit_natural.py --data DIR --evidence DIR --output DIR --dataset NAME
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Any

import numpy as np
import pandas as pd
import protocol_engine as pe
import unit_temporal as ut

PURPOSE, STUDY = "descriptive", "natural-temporal-2026-12-23"
GROUPS = {
    "ibm": "ibm_cloud_console_v1.0",
    "metropt3": "uci_metropt3",
    "predist": "predist_enercity_v1",
}
PINNED = {
    "metropt3/metropt3.zip": "aab991a970e58210de853bb8078ce0e63abb4d9412fdc5c79792dae3d8e1721a",
    "predist/predist_dataset.zip": (
        "0bfb60e2c3fc93885d38638a26c186d0835927a59b30bbb4c761369e819db209"
    ),
}
#: air-leak intervals of the producer's failure report table (UCI record 791)
METRO_FAILURES = (
    ("2020-04-18 00:00", "2020-04-18 23:59"),
    ("2020-05-29 23:30", "2020-05-30 06:00"),
    ("2020-06-05 10:00", "2020-06-07 14:30"),
    ("2020-07-15 14:30", "2020-07-15 19:00"),
)
IBM_COLUMNS = 100
#: chronological (fit end, threshold end) shares of the single-series datasets. MetroPT-3 has no
#: reported failure after its first 80 percent, so its evaluation blocks start earlier.
SPLITS = {
    "ibm": {"primary": (0.6, 0.8), "second": (0.3, 0.5)},
    "metropt3": {"primary": (0.3, 0.5), "second": (0.2, 0.4)},
}
MIN_TRAINING_HOURS = 1000
MIN_POSITIVE_ROWS = 5
FIT_SHARE_OF_TRAINING = 0.75
DETECTORS = ("zscore", "iqr", "iforest", "knn", "autoencoder", "deep_svdd_seeded")
SEEDED = ("iforest", "autoencoder", "deep_svdd_seeded")
SEEDS = (20261229, 20261230, 20261231)
STREAM_DETECTORS = ("zscore", "iforest", "knn", "autoencoder", "running_zscore")


@dataclass
class Series:
    dataset: str
    name: str
    unit: str  # the independent unit inside the dataset
    x: pd.DataFrame
    times: pd.Series
    y: np.ndarray
    bounds: dict[str, tuple[int, int]]  # split name -> (fit end, threshold end) in rows
    rows_per_hour: int


def temporal_features(x: pd.DataFrame, times: pd.Series, rows_per_hour: int) -> pd.DataFrame:
    """Each signal with its last change, past-hour and past-day level and spread, and the hour.

    Every window ends at the current row, so nothing uses a later observation.
    """
    hour, day = rows_per_hour, rows_per_hour * 24
    past_hour = x.rolling(max(hour, 2), min_periods=1)
    past_day = x.rolling(day, min_periods=1)
    day_mean = past_day.mean()
    angle = 2 * np.pi * (times.dt.hour + times.dt.minute / 60).to_numpy() / 24
    parts = {
        "value": x,
        "change": x.diff(),
        "hour_mean": past_hour.mean(),
        "hour_std": past_hour.std(),
        "day_mean": day_mean,
        "from_day_mean": x - day_mean,
    }
    out = pd.concat([part.add_suffix(f"__{name}") for name, part in parts.items()], axis=1)
    out["hour_sin"], out["hour_cos"] = np.sin(angle), np.cos(angle)
    return out


def labels_of(times: pd.Series, windows: Sequence[tuple[str, str]], width: pd.Timedelta):
    """Positive where the interval ``[t, t + width)`` overlaps a producer window."""
    y = np.zeros(len(times), dtype=bool)
    for start, end in windows:
        lo, hi = pd.Timestamp(start), pd.Timestamp(end)
        y |= ((times + width > lo) & (times <= hi)).to_numpy()
    return y


def resample(frame: pd.DataFrame, rule: str) -> tuple[pd.DataFrame, pd.Series]:
    """Interval means of the numeric columns, labelled by interval start; empty intervals drop."""
    means = frame.resample(rule).mean().dropna(how="all")
    return means.reset_index(drop=True).astype("float64"), pd.Series(means.index)


def _shares(dataset: str, rows: int) -> dict[str, tuple[int, int]]:
    return {name: (round(rows * a), round(rows * b)) for name, (a, b) in SPLITS[dataset].items()}


def load_metropt(data: Path) -> list[Series]:
    path = data / "metropt3" / "metropt3.zip"
    with zipfile.ZipFile(path) as archive, archive.open("MetroPT3(AirCompressor).csv") as handle:
        frame = pd.read_csv(handle)
    frame = frame.drop(columns=["Unnamed: 0"]).set_index("timestamp")
    frame.index = pd.to_datetime(frame.index)
    x, times = resample(frame, "5min")
    y = labels_of(times, METRO_FAILURES, pd.Timedelta("5min"))
    return [
        Series("metropt3", "compressor", "compressor", x, times, y, _shares("metropt3", len(x)), 12)
    ]


def load_ibm(data: Path) -> list[Series]:
    import unit_telemetry as tm

    x, times, y = tm.load(data / "ibm_cloud_console", count=IBM_COLUMNS)
    naive = times.dt.tz_localize(None)
    return [Series("ibm", "console", "console", x, naive, y, _shares("ibm", len(x)), 12)]


def numeric_hourly(handle: IO[bytes]) -> tuple[pd.DataFrame, pd.Series]:
    """Hourly means of the numeric columns of one substation file."""
    frame = pd.read_csv(handle, sep=";", low_memory=False).set_index("timestamp")
    frame.index = pd.to_datetime(frame.index)
    numeric = frame.apply(pd.to_numeric, errors="coerce").dropna(axis=1, how="all")
    return resample(numeric.sort_index(), "1h")


def predist_events(faults: pd.DataFrame, normals: pd.DataFrame) -> list[dict[str, Any]]:
    """Fault reports with a marked window after the recommended training period, and normals."""
    out = []
    for _, row in faults.iterrows():
        needed = ["Possible anomaly start", "Possible anomaly end", "Training start"]
        if row[[*needed, "Training end"]].isna().any():
            continue
        if pd.Timestamp(row["Possible anomaly start"]) < pd.Timestamp(row["Training end"]):
            continue
        out.append(
            {
                "kind": "fault",
                "id": int(row["Event ID"]),
                "substation": int(row["substation ID"]),
                "train": (row["Training start"], row["Training end"]),
                "end": row["Possible anomaly end"],
                "windows": [(row["Possible anomaly start"], row["Possible anomaly end"])],
            }
        )
    for _, row in normals.iterrows():
        out.append(
            {
                "kind": "normal",
                "id": int(row["Event ID"]),
                "substation": int(row["substation ID"]),
                "train": (row["Training start"], row["Training end"]),
                "end": row["Event end"],
                "windows": [],
            }
        )
    return out


def predist_series(event: dict[str, Any], x: pd.DataFrame, times: pd.Series, unit: str):
    """The rows of one event, or None when training, evaluation or positives are too few."""
    start, train_end = (pd.Timestamp(t) for t in event["train"])
    keep = ((times >= start) & (times <= pd.Timestamp(event["end"]))).to_numpy()
    x, times = x[keep].reset_index(drop=True), times[keep].reset_index(drop=True)
    x = x.loc[:, x.notna().any()]
    cal_end = int((times < train_end).sum())
    y = labels_of(times, event["windows"], pd.Timedelta("1h"))
    if cal_end < MIN_TRAINING_HOURS or len(x) - cal_end < ut.MIN_BLOCK:
        return None
    if event["kind"] == "fault" and y[cal_end:].sum() < MIN_POSITIVE_ROWS:
        return None
    bounds = {"primary": (round(cal_end * FIT_SHARE_OF_TRAINING), cal_end)}
    name = f"{unit}-{event['kind']}{event['id']}"
    return Series("predist", name, unit, x, times, y, bounds, 1)


def load_predist(data: Path) -> list[Series]:
    out = []
    with zipfile.ZipFile(data / "predist" / "predist_dataset.zip") as archive:
        makers = sorted({name.split("/")[0] for name in archive.namelist()})
        for maker in makers:
            tables = []
            for name in ("faults.csv", "normal_events.csv"):
                with archive.open(f"{maker}/{name}") as handle:
                    tables.append(pd.read_csv(handle, sep=";"))
            cache: dict[int, tuple[pd.DataFrame, pd.Series]] = {}
            for event in predist_events(*tables):
                station = event["substation"]
                if station not in cache:
                    member = f"{maker}/operational_data/substation_{station}.csv"
                    with archive.open(member) as handle:
                        cache[station] = numeric_hourly(handle)
                unit = f"{maker.replace(' ', '')}-s{station}"
                found = predist_series(event, *cache[station], unit)
                if found is not None:
                    out.append(found)
    return out


LOADERS = {"ibm": load_ibm, "metropt3": load_metropt, "predist": load_predist}


def arms(dataset: str) -> list[dict[str, Any]]:
    """Every registered run of one series of the dataset."""
    out: list[dict[str, Any]] = []
    single = dataset != "predist"
    for detector in DETECTORS:
        for seed in SEEDS if detector in SEEDED else SEEDS[:1]:
            for representation in ("raw", "temporal"):
                base = {"detector": detector, "seed": seed, "representation": representation}
                batch = {**base, "protocol": "batch", "adaptation": "frozen"}
                out += [
                    {**batch, "split": s} for s in (SPLITS[dataset] if single else ("primary",))
                ]
                if single:
                    out.append({**batch, "split": "random"})
    if single:
        for protocol in ("micro_batch", "stream"):
            for detector in STREAM_DETECTORS:
                adaptations = ["frozen", "periodic"]
                if detector == "running_zscore":
                    adaptations = ["frozen", "incremental"]
                out += [
                    {
                        "detector": detector,
                        "seed": SEEDS[0],
                        "representation": "raw",
                        "protocol": protocol,
                        "adaptation": adaptation,
                        "split": "primary",
                    }
                    for adaptation in adaptations
                ]
    return out


def arm_id(arm: dict[str, Any]) -> str:
    keys = ("protocol", "detector", "seed", "representation", "split", "adaptation")
    return "-".join(str(arm[k]) for k in keys)


def make_for(name: str, seed: int):
    """A constructor that really uses the seed for the detectors that draw random numbers."""
    if name == "running_zscore":
        return ut.RunningZScore
    if name == "deep_svdd_seeded":
        import engine_tuning

        return lambda: engine_tuning.SeededDeepSVDD(random_state=seed)
    import unit_executor as ue

    cls = ue.make_detector(name)
    return (lambda: cls(random_state=seed)) if name in SEEDED else cls


def run_arm(series: Series, arm: dict[str, Any], make) -> dict[str, Any]:
    """One run: metrics on the evaluation block; the random split is the non-ordered reference."""
    x = series.x
    if arm["representation"] == "temporal":
        x = temporal_features(x, series.times, series.rows_per_hour)
    rows = len(x)
    fit_end, cal_end = series.bounds["primary" if arm["split"] == "random" else arm["split"]]
    fractions = (fit_end / rows, (cal_end - fit_end) / rows, (rows - cal_end) / rows)
    if arm["split"] == "random":
        metrics = ut.random_baseline(x, series.y, make, seed=arm["seed"], fractions=fractions)
        return {"metrics": metrics}
    day = 24 * series.rows_per_hour
    result = ut.run(
        x,
        series.times,
        make,
        mode={"batch": "batch", "micro_batch": "micro_batch", "stream": "stream"}[arm["protocol"]],
        adaptation=arm["adaptation"],
        batch_size=day,
        retrain_every=7 * day,
        drift_window=max(day, ut.MIN_BLOCK),
        fractions=fractions,
        seed=arm["seed"],
    )
    positives = int(series.y[result["future_start"] :].sum())
    return {
        "metrics": ut.evaluate(result, series.y),
        "future_rows": len(result["scores"]),
        "future_positives": positives,
        "refits": result["refits"],
        "failed_blocks": result["failed_blocks"],
        "drift_alarms": len(result["drift_alarms"]),
        "cost": result["cost"],
        "scores": result["scores"],
        "alerts": result["alerts"],
    }


def verify_files(data: Path, dataset: str) -> None:
    for name, expected in PINNED.items():
        if name.startswith(dataset):
            with (data / name).open("rb") as handle:
                if hashlib.file_digest(handle, "sha256").hexdigest() != expected:
                    raise ValueError(f"{name} does not match its pinned digest")


def run_series(series: Series, output: Path) -> int:
    """Run the missing arms of one series; one JSON line per arm, so a rerun resumes."""
    output.mkdir(parents=True, exist_ok=True)
    log = output / f"{series.name}.jsonl"
    done = set()
    if log.exists():
        done = {json.loads(line)["id"] for line in log.read_text().splitlines()}
    made = 0
    for arm in arms(series.dataset):
        name = arm_id(arm)
        if name in done:
            continue
        record: dict[str, Any] = {"id": name, "arm": arm, "series": series.name}
        record["unit"] = series.unit
        try:
            found = run_arm(series, arm, make_for(arm["detector"], arm["seed"]))
            scores = found.pop("scores", None)
            if scores is not None:
                np.savez_compressed(
                    output / f"{series.name}--{name}.npz",
                    score=scores,
                    alert=found.pop("alerts"),
                    label=series.y[-len(scores) :],
                )
            record |= found | {"status": "completed"}
        except Exception as error:  # a failed arm is recorded and stays in the denominator
            record |= {"status": "failed", "error": f"{type(error).__name__}: {error}"}
        with log.open("a") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
        made += 1
    return made


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--dataset", choices=sorted(GROUPS), required=True)
    parser.add_argument("--shard", default="0/1")
    args = parser.parse_args(argv)
    group = GROUPS[args.dataset]
    pe.check_unit_authorization(
        args.evidence / "authorization.json", "P-TS", [group], purpose=PURPOSE
    )
    verify_files(args.data, args.dataset)
    index, count = (int(part) for part in args.shard.split("/"))
    for series in LOADERS[args.dataset](args.data)[index::count]:
        made = run_series(series, args.output / args.dataset)
        print(series.name, made, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
