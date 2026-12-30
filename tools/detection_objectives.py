"""The same fault episodes under event, onset, state, recovery and healthy-period measures.

Protocol: docs/roadmap/DETECTION_OBJECTIVES_PROTOCOL_2026-12-30.md.

    python -m tools.detection_objectives --scores DIR --out FILE
"""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau

SEED = 20261230
SHIFTS = 1000
DATASETS = ("metropt3", "ibm", "predist")
ARM = re.compile(r"--(batch|micro_batch|stream)-(.+?)-(\d{8})-(raw|temporal)-(primary)-(\w+)$")
CHANCE = ("event", "onset", "state")


def episodes(label: np.ndarray) -> list[tuple[int, int]]:
    edges = np.flatnonzero(np.diff(np.r_[0, label.astype(int), 0]))
    return list(zip(edges[::2].tolist(), edges[1::2].tolist(), strict=True))


def tenth(start: int, end: int) -> int:
    return max(1, (end - start) // 10)


def measure(alert: np.ndarray, spans: list[tuple[int, int]]) -> dict[str, list[float]]:
    """One value per episode for each objective (delay and recovery only where defined)."""
    out: dict[str, list[float]] = defaultdict(list)
    for start, end in spans:
        inside, lead = alert[start:end], tenth(start, end)
        out["event"].append(float(inside.any()))
        out["onset"].append(float(inside[:lead].any()))
        out["state"].append(float(inside.mean()))
        out["late_state"].append(float(inside[(end - start) // 2 :].mean()))
        if inside.any():
            out["delay"].append(float(np.argmax(inside)) / len(inside))
        after = alert[end : end + lead]
        if inside[-lead:].any() and len(after):
            out["recovery"].append(float(not after.all()))
    return out


def chance(alert: np.ndarray, spans: list[tuple[int, int]], rng) -> dict[str, np.ndarray]:
    """Per episode, the expected event, onset and state over circular shifts of the alerts."""
    total = {name: np.zeros(len(spans)) for name in CHANCE}
    for shift in rng.integers(0, len(alert), SHIFTS):
        moved = measure(np.roll(alert, shift), spans)
        for name in CHANCE:
            total[name] += moved[name]
    return {name: values / SHIFTS for name, values in total.items()}


def run(series: list[tuple[np.ndarray, np.ndarray]], rng) -> dict:
    """series: (alert, label) pairs of one arm."""
    found: dict[str, list[float]] = defaultdict(list)
    expected: dict[str, list[float]] = defaultdict(list)
    healthy = alerted = alarms = 0
    for alert, label in series:
        spans = episodes(label)
        clear = alert & ~label
        healthy += int((~label).sum())
        alerted += int(clear.sum())
        alarms += len(episodes(clear))
        if not spans:
            continue
        for name, values in measure(alert, spans).items():
            found[name] += values
        for name, values in chance(alert, spans, rng).items():
            expected[name] += values.tolist()
    out = {name: float(np.mean(values)) for name, values in found.items() if values}
    out |= {f"{name}_chance": float(np.mean(expected[name])) for name in CHANCE}
    out |= {f"{name}_above": out[name] - out[f"{name}_chance"] for name in CHANCE}
    out |= {
        "episodes": len(found["event"]),
        "detected": len(found["delay"]),
        "false_rows": alerted / healthy,
        "alarms_per_1000": 1000 * alarms / healthy,
    }
    return out


def arms(folder: Path) -> dict[tuple, list]:
    """(unit, input, mode, detector, seed) to the score files' arrays."""
    out: dict[tuple, list] = defaultdict(list)
    for path in sorted(folder.glob("*.npz")):
        match = ARM.search(path.stem)
        if match:
            unit, detector, seed, inputs, _, mode = match.groups()
            out[unit, inputs, mode, detector, seed].append(dict(np.load(path)))
    return out


def evaluate(folder: Path, rate: float | None) -> list[dict]:
    rows = []
    for (unit, inputs, mode, detector, seed), files in arms(folder).items():
        series = []
        for f in files:
            label = f["label"].astype(bool)
            alert = f["alert"].astype(bool)
            if rate is not None:
                alert = f["score"] > np.quantile(f["score"][~label], 1 - rate)
            series.append((alert, label))
        rng = np.random.default_rng(SEED)
        rows.append(
            {"unit": unit, "input": inputs, "mode": mode, "detector": detector, "seed": seed}
            | run(series, rng)
        )
    return rows


def orders(rows: list[dict]) -> dict:
    """Primary arms: first detector per objective and agreement between orders."""
    frame = pd.DataFrame(rows)
    frame = frame[(frame.unit == "batch") & (frame.input == "raw") & (frame["mode"] == "frozen")]
    means = frame.groupby("detector")[[f"{n}_above" for n in CHANCE]].mean().round(6)
    out: dict = {"first": {n: means[f"{n}_above"].idxmax() for n in CHANCE}}
    for a, b in (("event", "state"), ("event", "onset"), ("onset", "state")):
        out[f"tau_{a}_{b}"] = float(kendalltau(means[f"{a}_above"], means[f"{b}_above"]).statistic)
    out["detectors"] = means.to_dict("index")
    return out


def verdict(summary: dict[str, dict]) -> str:
    differ = sum(
        d["first"]["event"] != d["first"]["state"] and d["tau_event_state"] < 0.5
        for d in summary.values()
    )
    return "supported" if differ >= 2 else "inconclusive"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--scores", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    out: dict = {}
    for name in DATASETS:
        points = {"stored": None}
        if name != "predist":
            points |= {"matched 1%": 0.01, "matched 5%": 0.05}
        out[name] = {}
        for point, rate in points.items():
            rows = evaluate(args.scores / name, rate)
            out[name][point] = {"arms": rows, "orders": orders(rows)}
            print(name, point, out[name][point]["orders"]["first"], flush=True)
    out["verdict"] = verdict({n: out[n]["stored"]["orders"] for n in DATASETS})
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=1) + "\n")
    print(out["verdict"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
