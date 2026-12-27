"""Clean history, false alerts and time order on retained per-load scores (issue #539).

Protocol: docs/roadmap/HISTORY_LENGTH_PROTOCOL_2026-12-27.md. No detector is refitted.

    PYTHONPATH=research:. python -m tools.history_length_study --store DIR --out FILE
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import betabinom

from tools.calibration_study import ALPHA, DETECTORS, SEED, interval, rank_cutoff, rank_index

ARM = "short"
LENGTHS = (20, 40, 80, 140)
DRAWS = 500
LIMIT = 2 * ALPHA
MEASURES = ("false_alert_rate", "within_limit", "recall")


def theory(n: int, test: int) -> float:
    """Share of exchangeable histories whose rate on ``test`` loads is at most the limit."""
    k = rank_index(n)
    if k is None:
        return 1.0
    return float(betabinom.cdf(int(LIMIT * test + 1e-9), test, n + 1 - k, k))


def measure(cut: float, plain: np.ndarray, faulted: list[np.ndarray]) -> tuple[float, ...]:
    rate = float((plain > cut).mean())
    recall = float(np.mean([(f > cut).mean() for f in faulted]))
    return rate, float(rate <= LIMIT + 1e-9), recall


def exchangeable(
    pooled: np.ndarray, n: int, test: int, faulted: list[np.ndarray], rng: np.random.Generator
) -> np.ndarray:
    rows = []
    for _ in range(DRAWS):
        drawn = rng.permutation(pooled)
        rows.append(measure(rank_cutoff(drawn[:n]), drawn[n : n + test], faulted))
    return np.mean(rows, axis=0)


def cluster_rows(part: dict[str, Any]) -> dict[str, dict[str, dict[str, float]]]:
    """Per detector and ``condition|n``: the three measures, averaged over seeds."""
    rng = np.random.default_rng(SEED)
    test = part["batches"]["test"]
    out: dict[str, dict[str, dict[str, float]]] = {}
    for detector in DETECTORS:
        found: dict[str, list] = {}
        for seed, held in part["per_seed"].items():
            validation = np.asarray(held["validation"][detector], dtype=float)
            plain = np.asarray(held["clean_test"][detector], dtype=float)
            faulted = []
            for cell in (c for c in part["cells"] if str(c["seed"]) == seed):
                if cell["effective"]:
                    faulted.append(
                        np.asarray(cell["scores"][detector], dtype=float)[cell["effective"]]
                    )
            pooled = np.concatenate([validation, plain])
            for n in (n for n in LENGTHS if n <= len(validation)):
                found.setdefault(f"recent|{n}", []).append(
                    measure(rank_cutoff(validation[-n:]), plain, faulted)
                )
                found.setdefault(f"oldest|{n}", []).append(
                    measure(rank_cutoff(validation[:n]), plain, faulted)
                )
                found.setdefault(f"exchangeable|{n}", []).append(
                    exchangeable(pooled, n, test, faulted, rng)
                )
        out[detector] = {
            key: dict(zip(MEASURES, np.mean(rows, axis=0).tolist(), strict=True))
            | {"theory_within_limit": theory(int(key.split("|")[1]), test)}
            for key, rows in found.items()
        }
    return out


def summarise(clusters: dict[str, dict]) -> list[dict[str, Any]]:
    rows = []
    for detector in DETECTORS:
        keys = set.intersection(*(set(c[detector]) for c in clusters.values()))
        for key in sorted(keys, key=lambda k: (k.split("|")[0], int(k.split("|")[1]))):
            condition, n = key.split("|")
            names = sorted(clusters)
            per = [clusters[c][detector][key] for c in names]
            row: dict[str, Any] = {"detector": detector, "condition": condition, "n": int(n)}
            for metric in per[0]:
                row[metric] = interval([p[metric] for p in per], names)
            if condition != "exchangeable":
                base = [clusters[c][detector][f"exchangeable|{n}"] for c in names]
                for metric in MEASURES:
                    row[f"{metric}_minus_exchangeable"] = interval(
                        [p[metric] - b[metric] for p, b in zip(per, base, strict=True)], names
                    )
            rows.append(row)
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    clusters, failed = {}, {}
    for path in sorted((args.store / ARM).glob("*.json")):
        part = json.loads(path.read_text())
        if "error" in part:
            failed[path.stem] = part["error"]
            continue
        clusters[path.stem] = cluster_rows(part)
        print(path.stem, flush=True)
    report = {"failed": failed, "clusters": clusters, "summary": summarise(clusters)}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
