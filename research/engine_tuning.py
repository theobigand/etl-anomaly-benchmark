"""Engine-level hyperparameter selection for the classical detectors, without labels.

A tuned detector is a normal detector whose ``fit`` first chooses its own configuration on the
training rows alone. The rows are split (seeded) into a fit part and an inner validation part.
Synthetic faults of three fixed kinds (broken correlation, displaced cluster, heavy-tailed noise)
are injected into a copy of the inner validation part. Every configuration is fitted on the fit
part and scored by the area under the ROC curve on the corrupted validation part, and the best one
is refitted on all training rows. No test row, validation partition of the engine, label or ground
truth is read.

The first configuration is always the library default; the others are seeded random draws from the
registered space, so the budget (number of configurations, default included) is the same for every
detector and a budget of one is the default. A configuration that raises, or exceeds the optional
per-configuration time limit, stays in the trial list as failed, is never selected, and is reported
with the others. The limit is checked after the configuration returns, so it cannot stop a hung
one: the 900 second subprocess timeout of the campaign runner is the real bound. Ties in area go to
the earlier configuration, so the choice does not depend on timings. Time and peak memory of every
configuration are recorded, and the Pareto front over (area, seconds, memory) is reported next to
the choice. An optional JSONL checkpoint makes the selection resumable: a configuration already in
the file is read, not run again.
"""

from __future__ import annotations

import itertools
import json
import time
import tracemalloc
from pathlib import Path
from typing import Any, ClassVar

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from etl_benchmark.quality import ml

SEED = 20261220
BUDGET = 8
INNER_VALIDATION_SHARE = 0.3
FAULT_SHARE = 0.1
MIN_ROWS = 60
#: deliberately not the shift and scale operators of the evaluation arms, so that the selection
#: does not see the faults it is later scored on
FAULT_KINDS = ("correlation", "cluster", "heavy_tail")
#: detector -> (class, search space: argument -> candidate values)
SPACES: dict[str, tuple[type, dict[str, list[Any]]]] = {
    "iforest": (
        ml.IsolationForestDetector,
        {"n_estimators": [50, 100, 300, 600], "max_samples": [0.25, 0.5, 1.0]},
    ),
    "lof": (
        ml.LOFDetector,
        {"n_neighbors": [5, 10, 20, 40, 80], "metric": ["euclidean", "manhattan"]},
    ),
    "knn": (ml.KNNDetector, {"n_neighbors": [3, 5, 10, 20, 40], "method": ["largest", "mean"]}),
    "hbos": (ml.HBOSDetector, {"n_bins": [5, 10, 20, 40], "alpha": [0.05, 0.1, 0.3]}),
}


def configurations(name: str, budget: int, seed: int) -> list[dict[str, Any]]:
    """The default (empty) configuration first, then distinct seeded draws from the space."""
    space = SPACES[name][1]
    names = list(space)
    grid = [
        {name: values[i] for i, name in enumerate(names)}
        for values in itertools.product(*space.values())
    ]
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(grid))
    return [{}] + [grid[i] for i in order[: max(budget - 1, 0)]]


def inject(x: np.ndarray, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """A corrupted copy of ``x`` (standardised columns) and its 0/1 labels."""
    rng = np.random.default_rng(seed)
    rows, cols = x.shape
    out = x.copy()
    labels = np.zeros(rows, dtype=int)
    hit = rng.permutation(rows)[: max(int(rows * FAULT_SHARE), 1)]
    labels[hit] = 1
    spread = out.std(axis=0)
    spread[spread == 0] = 1.0
    width = max(cols // 3, 1)
    for n, row in enumerate(hit):
        kind = FAULT_KINDS[n % len(FAULT_KINDS)]
        chosen = rng.permutation(cols)[:width]
        if kind == "cluster":
            out[row] = rng.normal(size=cols) * 0.3 + 2.5 * spread
        elif kind == "heavy_tail":
            out[row, chosen] += (
                spread[chosen] * rng.standard_cauchy(len(chosen)).clip(-30, 30) * 2.0
            )
        else:
            out[row] = out[rng.integers(0, rows, cols), np.arange(cols)]
    return out, labels


def dominates(a: dict[str, Any], b: dict[str, Any]) -> bool:
    ge = (
        a["auc"] >= b["auc"] and a["seconds"] <= b["seconds"] and a["peak_bytes"] <= b["peak_bytes"]
    )
    gt = a["auc"] > b["auc"] or a["seconds"] < b["seconds"] or a["peak_bytes"] < b["peak_bytes"]
    return ge and gt


def pareto(trials: list[dict[str, Any]]) -> list[int]:
    valid = [t for t in trials if t["status"] == "ok"]
    return [t["index"] for t in valid if not any(dominates(o, t) for o in valid if o is not t)]


def run_trial(
    cls: type, params: dict[str, Any], fit_x: pd.DataFrame, val_x: pd.DataFrame, labels: np.ndarray
) -> dict[str, Any]:
    tracemalloc.start()
    started = time.perf_counter()
    try:
        scores = cls(**params).fit(fit_x).score(val_x).to_numpy(dtype=float)
        auc = float(roc_auc_score(labels, scores)) if np.isfinite(scores).all() else None
        status = "ok" if auc is not None else "non_finite_scores"
        error = None
    except Exception as exc:  # a failed configuration is reported, not hidden
        auc, status, error = None, "failed", f"{type(exc).__name__}: {exc}"[:200]
    seconds = time.perf_counter() - started
    peak_bytes = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return {
        "params": params,
        "status": status,
        "auc": auc,
        "seconds": seconds,
        "peak_bytes": peak_bytes,
        "error": error,
    }


def select(
    name: str,
    train: pd.DataFrame,
    *,
    budget: int = BUDGET,
    seed: int = SEED,
    time_limit: float | None = None,
    checkpoint: Path | None = None,
) -> dict[str, Any]:
    """Choose a configuration on ``train`` alone; returns the choice and every trial."""
    cls = SPACES[name][0]
    numeric = train.select_dtypes(include=np.number)
    if len(train) < MIN_ROWS or numeric.shape[1] < 1 or budget <= 1:
        why = "budget of one" if budget <= 1 else "too few rows or no numeric column"
        return {"chosen": {}, "reason": f"default: {why}", "trials": [], "pareto": []}
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(numeric))
    cut = int(len(numeric) * (1 - INNER_VALIDATION_SHARE))
    fit_x, val_x = numeric.iloc[order[:cut]], numeric.iloc[order[cut:]]
    mean, std = fit_x.mean(), fit_x.std(ddof=0).replace(0, 1.0)
    corrupted, labels = inject(((val_x - mean) / std).to_numpy(dtype=float), seed)
    val_corrupted = pd.DataFrame(
        corrupted * std.to_numpy() + mean.to_numpy(), columns=val_x.columns
    )
    done = {}
    if checkpoint is not None and checkpoint.exists():
        for line in checkpoint.read_text().splitlines():
            record = json.loads(line)
            done[record["index"]] = record
    trials = []
    for index, params in enumerate(configurations(name, budget, seed)):
        stored = done.get(index)
        resumed = stored is not None and stored["params"] == params
        trial = stored if resumed else run_trial(cls, params, fit_x, val_corrupted, labels)
        if trial["status"] == "ok" and time_limit is not None and trial["seconds"] > time_limit:
            trial = {**trial, "status": "over_time"}
        trial = {**trial, "index": index}
        if not resumed and checkpoint is not None:
            with checkpoint.open("a") as handle:
                handle.write(json.dumps(trial) + "\n")
        trials.append(trial)
    valid = [t for t in trials if t["status"] == "ok"]
    best = max(valid, key=lambda t: (t["auc"], -t["index"])) if valid else None
    return {
        "chosen": best["params"] if best else {},
        "reason": "best inner-validation area" if best else "default: no configuration succeeded",
        "trials": trials,
        "pareto": pareto(trials),
    }


class Tuned:
    """A detector that selects its own configuration in ``fit``; subclasses set ``base``."""

    base: ClassVar[str]

    def __init__(
        self, budget: int = BUDGET, seed: int = SEED, time_limit: float | None = None
    ) -> None:
        self.budget, self.seed, self.time_limit = budget, seed, time_limit
        self.selection: dict[str, Any] | None = None
        self._detector: Any = None

    def fit(self, df: pd.DataFrame) -> Tuned:
        self.selection = select(
            self.base, df, budget=self.budget, seed=self.seed, time_limit=self.time_limit
        )
        self._detector = SPACES[self.base][0](**self.selection["chosen"]).fit(df)
        return self

    def score(self, df: pd.DataFrame) -> pd.Series:
        if self._detector is None:
            raise RuntimeError("tuned detector not fitted. Call fit() first.")
        return self._detector.score(df)

    def settings(self) -> dict[str, Any]:
        return {
            "tuned": True,
            "base": self.base,
            "budget": self.budget,
            "seed": self.seed,
            "selection": self.selection,
        }


class TunedIforest(Tuned):
    base = "iforest"


class TunedLof(Tuned):
    base = "lof"


class TunedKnn(Tuned):
    base = "knn"


class TunedHbos(Tuned):
    base = "hbos"
