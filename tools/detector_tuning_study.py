"""Default versus tuned detectors on seeded synthetic anomaly families, with cost.

Rule fixed before the recorded run (nothing else is read; no benchmark dataset is opened):
- four anomaly families (mean shift, variance inflation, broken correlation, tight displaced
  cluster), eight correlated Gaussian columns, 1500 clean training rows, a validation part and
  a test part of 600 rows each with 5 percent anomalies, five seeds;
- each detector is run with its library default and with the best of a fixed number of random
  configurations drawn from the space below with a seed of its own. The best is chosen on the
  validation part by area under the ROC curve (the tuning uses labels, so it is a best-achievable
  bound, not a deployable procedure) and then scored once on the test part;
- reported per detector and family: default and tuned test area, the gain, fit and score time,
  peak memory; the gain is the effect of tuning, a ranking of detectors by default area against
  one by tuned area shows whether the ordering is due to design or to configuration.
It shows behaviour on these synthetic families only; it does not state the best achievable
performance of an algorithm on real data.

    python -m tools.detector_tuning_study --out <file>
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import tracemalloc
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from etl_benchmark.quality import ml  # noqa: E402

SEEDS = (11, 22, 33, 44, 55)
FAMILIES = ("shift", "scale", "correlation", "cluster")
CONFIGURATIONS = 8
COLUMNS = 8
#: detector -> (class, search space: argument -> list of values)
SPACES = {
    "isolation_forest": (
        ml.IsolationForestDetector,
        {"n_estimators": [50, 100, 300, 600], "max_samples": [0.25, 0.5, 1.0]},
    ),
    "lof": (
        ml.LOFDetector,
        {"n_neighbors": [5, 10, 20, 40, 80], "metric": ["euclidean", "manhattan"]},
    ),
    "knn": (ml.KNNDetector, {"n_neighbors": [3, 5, 10, 20, 40], "method": ["largest", "mean"]}),
    "ocsvm": (
        ml.OneClassSVMDetector,
        {"nu": [0.05, 0.1, 0.3, 0.5], "gamma": [0.01, 0.05, 0.125, 0.5]},
    ),
    "hbos": (ml.HBOSDetector, {"n_bins": [5, 10, 20, 40], "alpha": [0.05, 0.1, 0.3]}),
}


def _base(rng: np.random.Generator, rows: int, mixing: np.ndarray) -> np.ndarray:
    return rng.normal(size=(rows, COLUMNS)) @ mixing


def _anomalous(rng, rows: int, mixing, family: str) -> tuple[np.ndarray, np.ndarray]:
    x = _base(rng, rows, mixing)
    labels = np.zeros(rows, dtype=int)
    labels[rng.permutation(rows)[: rows // 20]] = 1
    hit = labels == 1
    if family == "shift":
        x[hit, :3] += 2.0
    elif family == "scale":
        x[hit, :3] *= 3.0
    elif family == "correlation":  # same marginals, correlation structure broken
        x[hit] = np.column_stack([rng.permutation(x[hit][:, j]) for j in range(COLUMNS)])
    elif family == "cluster":
        x[hit] = rng.normal(size=(hit.sum(), COLUMNS)) * 0.3 + 2.5
    else:
        raise ValueError(family)
    return x, labels


def data(seed: int, family: str):
    rng = np.random.default_rng(seed)
    mixing = rng.normal(size=(COLUMNS, COLUMNS)) / 3 + np.eye(COLUMNS)
    names = [f"c{i}" for i in range(COLUMNS)]
    train = pd.DataFrame(_base(rng, 1500, mixing), columns=names)
    val_x, val_y = _anomalous(rng, 600, mixing, family)
    test_x, test_y = _anomalous(rng, 600, mixing, family)
    return (
        train,
        pd.DataFrame(val_x, columns=names),
        val_y,
        pd.DataFrame(test_x, columns=names),
        test_y,
    )


def run(cls, params: dict, train, held) -> tuple[np.ndarray, float, float, float]:
    tracemalloc.start()
    t0 = time.perf_counter()
    detector = cls(**params).fit(train)
    t1 = time.perf_counter()
    scores = np.asarray(detector.score(held), dtype=float)
    t2 = time.perf_counter()
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return scores, t1 - t0, t2 - t1, peak / 2**20


def draw(space: dict, rng: np.random.Generator, count: int) -> list[dict]:
    return [{k: v[int(rng.integers(len(v)))] for k, v in space.items()} for _ in range(count)]


def one(name: str, family: str, seed: int) -> dict:
    cls, space = SPACES[name]
    train, val, val_y, test, test_y = data(seed, family)
    extra = {"random_state": seed} if cls.supports_random_state else {}
    default, fit_s, score_s, mem = run(cls, extra, train, test)
    candidates = draw(space, np.random.default_rng(seed + 1000), CONFIGURATIONS)
    trials = []
    for params in candidates:
        try:
            s, *_ = run(cls, {**extra, **params}, train, val)
            trials.append((float(roc_auc_score(val_y, s)), params))
        except Exception as exc:  # a failed configuration stays in the record
            trials.append((float("-inf"), {**params, "error": type(exc).__name__}))
    best_val, best = max(trials, key=lambda t: t[0])
    if best_val == float("-inf"):
        return {"failed": True, "trials": len(trials)}
    tuned, tfit, tscore, tmem = run(cls, {**extra, **best}, train, test)
    return {
        "auc_default": float(roc_auc_score(test_y, default)),
        "auc_tuned": float(roc_auc_score(test_y, tuned)),
        "validation_auc_best": best_val,
        "best_params": best,
        "failed_configurations": sum(t[0] == float("-inf") for t in trials),
        "fit_seconds_default": fit_s, "score_seconds_default": score_s, "peak_mb_default": mem,
        "fit_seconds_tuned": tfit, "score_seconds_tuned": tscore, "peak_mb_tuned": tmem,
    }  # fmt: skip


def summarise(cells: dict) -> dict:
    out: dict = {"by_family": {}, "overall": {}}
    for family in FAMILIES:
        rows = {}
        for name in SPACES:
            runs = [c for c in cells[name][family] if not c.get("failed")]
            d = np.array([c["auc_default"] for c in runs])
            t = np.array([c["auc_tuned"] for c in runs])
            rows[name] = {
                "mean_default": float(d.mean()), "mean_tuned": float(t.mean()),
                "mean_gain": float((t - d).mean()), "seeds_with_negative_gain": int((t < d).sum()),
                "seeds": len(runs), "failed_seeds": len(cells[name][family]) - len(runs),
            }  # fmt: skip
        out["by_family"][family] = rows
    names = list(SPACES)
    default = [np.mean([out["by_family"][f][n]["mean_default"] for f in FAMILIES]) for n in names]
    tuned = [np.mean([out["by_family"][f][n]["mean_tuned"] for f in FAMILIES]) for n in names]
    out["overall"] = {
        "mean_default": dict(zip(names, map(float, default), strict=True)),
        "mean_tuned": dict(zip(names, map(float, tuned), strict=True)),
        "rank_correlation_default_vs_tuned": float(stats.spearmanr(default, tuned).statistic),
    }
    return out


def study() -> dict:
    cells = {n: {f: [one(n, f, s) for s in SEEDS] for f in FAMILIES} for n in SPACES}
    return {"cells": cells, "summary": summarise(cells)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = study()
    args.out.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(json.dumps(result["summary"]["overall"], indent=1))


if __name__ == "__main__":
    main()
