"""Event and state detection at thresholds set from past scores only.

Protocol: docs/roadmap/CAUSAL_OBJECTIVES_PROTOCOL_2026-12-30.md.

    PYTHONPATH=research:.:src python -m tools.causal_objectives --data DIR --store DIR --out FILE
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import kendalltau

from tools import detection_objectives as obj

TARGETS = (0.01, 0.05)
DETECTORS = ("zscore", "iqr", "pca", "knn", "iforest", "linear_forecast")
DRAWS = 1000


def past_alerts(stored, folds: list, label: np.ndarray, target: float) -> tuple:
    """(alert, label) over the evaluated rows, each block thresholded on its own past."""
    alerts, labels = [], []
    for name, _, cal_end, end in folds:
        cut = np.nanquantile(stored[f"cal_{name}"], 1 - target)
        alerts.append(stored[f"eval_{name}"] > cut)
        labels.append(label[cal_end:end].astype(bool))
    return np.concatenate(alerts), np.concatenate(labels)


def per_episode(series: list, rng) -> tuple[np.ndarray, np.ndarray]:
    """Event and state minus chance, one value per episode."""
    event, state = [], []
    for alert, label in series:
        spans = obj.episodes(label)
        if not spans:
            continue
        found, expected = obj.measure(alert, spans), obj.chance(alert, spans, rng)
        event += list(np.array(found["event"]) - expected["event"])
        state += list(np.array(found["state"]) - expected["state"])
    return np.array(event), np.array(state)


def compare(event: np.ndarray, state: np.ndarray, rng) -> dict:
    """event, state: detectors by episodes."""

    def tau(columns) -> float:
        found = kendalltau(event[:, columns].mean(1).round(6), state[:, columns].mean(1).round(6))
        return float(found.statistic)

    everything = np.arange(event.shape[1])
    draws = [tau(rng.integers(0, len(everything), len(everything))) for _ in range(DRAWS)]
    draws = [d for d in draws if not np.isnan(d)]
    return {
        "first_event": DETECTORS[int(event.mean(1).round(6).argmax())],
        "first_state": DETECTORS[int(state.mean(1).round(6).argmax())],
        "tau": tau(everything),
        "tau_interval": np.quantile(draws, [0.025, 0.975]).tolist() if draws else None,
        "episodes": int(event.shape[1]),
    }


def evaluate(store: Path, dataset: str, labels: dict) -> dict:
    out = {}
    for target in TARGETS:
        arms: dict[tuple, list] = defaultdict(list)
        for log in sorted((store / dataset).glob("*.jsonl")):
            for line in log.read_text().splitlines():
                entry = json.loads(line)
                if entry["representation"] != "raw" or entry["status"] != "completed":
                    continue
                stored = np.load(store / dataset / f"{entry['series']}--{entry['id']}.npz")
                arms[entry["detector"], entry["seed"]].append(
                    past_alerts(stored, entry["folds"], labels[entry["series"]], target)
                )
        rows: dict[str, list] = defaultdict(list)
        episodes_of: dict[str, list] = defaultdict(list)
        for (detector, _), series in arms.items():
            rows[detector].append(obj.run(series, np.random.default_rng(obj.SEED)))
            episodes_of[detector].append(per_episode(series, np.random.default_rng(obj.SEED)))
        detectors = {
            d: {k: float(np.mean([r[k] for r in rows[d] if k in r])) for k in rows[d][0]}
            for d in DETECTORS
        }
        stacked = [
            np.array([np.mean([e[i] for e in episodes_of[d]], axis=0) for d in DETECTORS])
            for i in (0, 1)
        ]
        rates = [detectors[d]["false_rows"] for d in DETECTORS]
        out[f"{target:g}"] = compare(*stacked, np.random.default_rng(obj.SEED)) | {
            "achieved_rates": [min(rates), max(rates)],
            "comparable": max(rates) <= 2 * min(rates),
            "detectors": detectors,
        }
    return out


def verdict(out: dict) -> str:
    for target in TARGETS:
        differ = sum(
            found[f"{target:g}"]["comparable"]
            and found[f"{target:g}"]["first_event"] != found[f"{target:g}"]["first_state"]
            and found[f"{target:g}"]["tau"] < 0.5
            for found in out.values()
        )
        if differ < 2:
            return "inconclusive"
    return "the order depends on the objective"


def main(argv: list[str] | None = None) -> int:
    import unit_natural as un

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    datasets = {}
    for dataset in obj.DATASETS:
        un.verify_files(args.data, dataset)
        labels = {s.name: s.y for s in un.LOADERS[dataset](args.data)}
        datasets[dataset] = evaluate(args.store, dataset, labels)
        for target, found in datasets[dataset].items():
            keys = ("first_event", "first_state", "tau", "comparable", "achieved_rates")
            print(dataset, target, {k: found[k] for k in keys}, flush=True)
    out = {"datasets": datasets, "verdict": verdict(datasets)}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=1) + "\n")
    print(out["verdict"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
