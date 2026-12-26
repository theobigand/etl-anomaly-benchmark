"""Calibration methods on retained per-load scores (issue #523).

Protocol: docs/roadmap/CALIBRATION_STUDY_PROTOCOL_2026-12-26.md. No detector is refitted.

    PYTHONPATH=research:. python -m tools.calibration_study --store DIR --out FILE
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

import batch_statistics as bs
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from scipy.stats import ks_2samp

ARMS = ("short", "original", "replay")
DETECTORS = ("constraint_rules", "distribution_distance", "knn", "isolation_forest")
LENGTHS = (16, 17, 18, 19, 20, 21, 40, 80, 160)
ONLINE = (19, 20, 21, 40, 160)
ALPHA, GAMMA, SEED = 0.05, 0.01, 42


def rank_index(n: int, alpha: float = ALPHA) -> int | None:
    """The 1-based order statistic of the split-conformal cutoff, or None if there is none."""
    k = math.ceil((1 - alpha) * (n + 1) - 1e-9)
    return k if 1 <= k <= n else None


def rank_cutoff(values: np.ndarray, alpha: float = ALPHA) -> float:
    k = rank_index(len(values), alpha)
    return math.inf if k is None else float(np.partition(values, k - 1)[k - 1])


def rolling(history: np.ndarray, start: int, n: int, kind: str) -> np.ndarray:
    """Cutoff of each position from ``start`` on, from the ``n`` scores before it."""
    windows = sliding_window_view(history, n)[start - n : len(history) - n]
    if kind == "linear":
        return np.quantile(windows, 1 - ALPHA, axis=1)
    k = rank_index(n)
    if k is None:
        return np.full(len(windows), math.inf)
    return np.partition(windows, k - 1, axis=1)[:, k - 1]


def censored(history: np.ndarray, start: int, n: int) -> np.ndarray:
    """Rolling rank cutoff over past scores, leaving out scored loads that raised an alert."""
    kept = list(history[:start])
    out = np.empty(len(history) - start)
    for t, score in enumerate(history[start:]):
        out[t] = rank_cutoff(np.asarray(kept[-n:]))
        if not score > out[t]:
            kept.append(score)
    return out


def weighted(history: np.ndarray, start: int, half_life: int) -> np.ndarray:
    """Weighted conformal quantile of all past scores; the new load holds weight 1."""
    order = np.argsort(history, kind="stable")
    positions = np.arange(start, len(history))[:, None]
    age = positions - order[None, :]  # 1 for the load just before the scored one
    weight = np.where(age >= 1, 0.5 ** ((age - 1) / half_life), 0.0)
    cumulative = np.cumsum(weight, axis=1)
    need = (1 - ALPHA) * (cumulative[:, -1] + 1.0)
    reached = cumulative >= need[:, None] - 1e-12
    first = reached.argmax(axis=1)
    return np.where(reached.any(axis=1), history[order][first], math.inf)


def adaptive(
    validation: np.ndarray, scores: np.ndarray, clean: np.ndarray | None = None
) -> np.ndarray:
    """Level moved by the alert indicator; with ``clean``, updated on confirmed clean loads only."""
    ordered = np.sort(validation)
    n, level = len(ordered), ALPHA
    out = np.empty(len(scores))
    for t, score in enumerate(scores):
        k = math.ceil((1 - level) * (n + 1) - 1e-9)
        out[t] = math.inf if k > n else ordered[max(k, 1) - 1]
        if clean is None or clean[t]:
            level = min(1.0, max(0.0, level + GAMMA * (ALPHA - float(score > out[t]))))
    return out


def matched(scores: np.ndarray, clean: np.ndarray) -> float:
    values = np.sort(scores[clean])[::-1]
    allowed = math.floor(ALPHA * len(values) + 1e-9)
    return float(values[allowed]) if allowed < len(values) else -math.inf


def cutoffs(validation: np.ndarray, scores: np.ndarray, clean: np.ndarray) -> dict[str, np.ndarray]:
    """Cutoff per test position of every method, keyed ``method|n``."""
    size, history = len(validation), np.concatenate([validation, scores])
    flat = lambda value: np.full(len(scores), value)  # noqa: E731
    out = {"matched|0": flat(matched(scores, clean))}
    for n in (n for n in LENGTHS if n <= size):
        last = validation[-n:]
        out[f"frozen_linear|{n}"] = flat(float(np.quantile(last, 1 - ALPHA)))
        out[f"frozen_rank|{n}"] = flat(rank_cutoff(last))
        if n not in ONLINE:
            continue
        out[f"rolling_linear|{n}"] = rolling(history, size, n, "linear")
        out[f"rolling_rank|{n}"] = rolling(history, size, n, "rank")
        out[f"rolling_censored|{n}"] = censored(history, size, n)
        out[f"weighted|{n}"] = weighted(history, size, n)
        out[f"adaptive|{n}"] = adaptive(last, scores)
        out[f"adaptive_adjudicated|{n}"] = adaptive(last, scores, clean)
    return out


def measure(cut: np.ndarray, scores: np.ndarray, faulty: np.ndarray) -> list[float]:
    """Recall (NaN without faults), false-alert rate on unchanged loads, abstention share."""
    flags = scores > cut
    recall = float(flags[faulty].mean()) if faulty.any() else math.nan
    return [recall, float(flags[~faulty].mean()), float(np.isposinf(cut).mean())]


def drifting(first: np.ndarray, second: np.ndarray) -> bool:
    return bool(ks_2samp(first, second).pvalue < 0.01)


def cluster_rows(part: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Per detector: mean measures of each method over streams, and the drift labels."""
    out = {}
    size = part["batches"]["test"]
    for detector in DETECTORS:
        faulted: dict[str, list] = {}
        untouched: dict[str, list] = {}
        for seed, held in part["per_seed"].items():
            validation = np.asarray(held["validation"][detector], dtype=float)
            plain = np.asarray(held["clean_test"][detector], dtype=float)
            none = np.zeros(len(plain), dtype=bool)
            for key, cut in cutoffs(validation, plain, ~none).items():
                untouched.setdefault(key, []).append(measure(cut, plain, none))
            for cell in (c for c in part["cells"] if str(c["seed"]) == seed):
                scores = np.asarray(cell["scores"][detector], dtype=float)
                faulty = np.zeros(size, dtype=bool)
                faulty[cell["effective"]] = True
                if not faulty.any() or faulty.all():
                    continue
                for key, cut in cutoffs(validation, scores, ~faulty).items():
                    faulted.setdefault(key, []).append(measure(cut, scores, faulty))
        first = part["per_seed"][sorted(part["per_seed"])[0]]
        validation = np.asarray(first["validation"][detector], dtype=float)
        half = len(validation) // 2
        out[detector] = {
            "drift_calibration": drifting(validation[:half], validation[half:]),
            "drift_test_diagnostic": drifting(
                validation, np.asarray(first["clean_test"][detector])
            ),
            "methods": {
                key: dict(
                    zip(
                        ("recall", "false_alert_rate", "abstention"),
                        np.mean(rows, axis=0).tolist(),
                        strict=True,
                    )
                )
                | {"untouched_false_alert_rate": float(np.mean([r[1] for r in untouched[key]]))}
                for key, rows in faulted.items()
            },
        }
    return out


def interval(values: list[float], names: list[str]) -> dict[str, float]:
    found = bs.cluster_bootstrap(np.asarray(values), names, SEED)
    return {k: found[k] for k in ("mean", "low", "high", "clusters")}


def summarise(clusters: dict[str, dict]) -> list[dict[str, Any]]:
    """Per detector, regime, method and length: means and paired differences across clusters."""
    rows = []
    for detector in DETECTORS:
        for regime in ("all", "stable", "drifting"):
            names = sorted(
                c
                for c, v in clusters.items()
                if regime == "all" or v[detector]["drift_calibration"] == (regime == "drifting")
            )
            if len(names) < 2:
                continue
            keys = set.intersection(*(set(clusters[c][detector]["methods"]) for c in names))
            for key in sorted(keys):
                method, n = key.split("|")
                per = [clusters[c][detector]["methods"][key] for c in names]
                row: dict[str, Any] = {
                    "detector": detector,
                    "regime": regime,
                    "method": method,
                    "n": int(n),
                }
                for metric in per[0]:
                    row[metric] = interval([p[metric] for p in per], names)
                base = f"frozen_rank|{n}"
                if base not in keys or all(
                    clusters[c][detector]["methods"][base]["abstention"] == 1 for c in names
                ):
                    base = f"frozen_linear|{n}"
                if base in keys and base != key:
                    row["against"] = base.split("|")[0]
                    for metric in ("recall", "false_alert_rate"):
                        row[f"difference_{metric}"] = interval(
                            [
                                p[metric] - clusters[c][detector]["methods"][base][metric]
                                for p, c in zip(per, names, strict=True)
                            ],
                            names,
                        )
                rows.append(row)
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    report: dict[str, Any] = {}
    for arm in ARMS:
        clusters, failed = {}, {}
        for path in sorted((args.store / arm).glob("*.json")):
            part = json.loads(path.read_text())
            if "error" in part:
                failed[path.stem] = part["error"]
                continue
            clusters[path.stem] = cluster_rows(part)
            print(arm, path.stem, flush=True)
        report[arm] = {"failed": failed, "clusters": clusters, "summary": summarise(clusters)}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
