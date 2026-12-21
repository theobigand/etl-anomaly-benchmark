"""Engine-level hyperparameter selection for classical and neural detectors, without labels.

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

The neural detectors use the same procedure with three differences, all recorded: their training
seed is the library default (the one of the untuned detector, so a selected default configuration
reproduces it exactly) while the selection seed varies with the run; the per-configuration memory
is not traced (``tracemalloc`` does not see PyTorch tensors, and tracing slows the fit), so only the
run-level peak of the executor is a memory measure and the trial memory is reported as zero; and
the total selection time is limited to 300 seconds, so the number of configurations actually
evaluated can be smaller than the budget and is part of the record. The checkpoint directory of the
environment variable ``ETL_TUNING_CHECKPOINT_DIR`` makes a selection resumable across runs.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import os
import random
import time
import tracemalloc
import warnings
from pathlib import Path
from typing import Any, ClassVar, Self

import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import roc_auc_score
from sklearn.neural_network import MLPRegressor

from etl_benchmark.quality import autoencoder, deep, ml

SEED = 20261220
BUDGET = 8
EXTENDED_BUDGET = 32
#: seconds after which no further configuration is started (the default is always run): half of
#: the 900 second subprocess timeout of the campaign runner, so the refit and the scoring still fit
TOTAL_TIME_LIMIT = 450.0
#: the neural detectors fit slowly: stop starting configurations after 300 seconds
NEURAL_TIME_LIMIT = 300.0
LEAN_BUDGET = 4
CHECKPOINT_ENV = "ETL_TUNING_CHECKPOINT_DIR"
INNER_VALIDATION_SHARE = 0.3
FAULT_SHARE = 0.1
MIN_ROWS = 60
#: deliberately not the shift and scale operators of the evaluation arms, so that the selection
#: does not see the faults it is later scored on
FAULT_KINDS = ("correlation", "cluster", "heavy_tail")
#: detector -> (class, search space: argument -> candidate values)


class TunableReconstruction(autoencoder.ReconstructionModel):
    """The reconstruction network with a learning rate and a bottleneck width as options.

    Kept here, outside the scientific fingerprint, so that the library detector and every archived
    run stay byte-for-byte what they were: at the defaults (0.001 and 0.5) the network, its seed and
    its scores are those of ``ReconstructionModel`` (checked by a test).
    """

    def __init__(
        self,
        contamination: float,
        random_state: int,
        max_iter: int,
        learning_rate_init: float = 0.001,
        bottleneck: float = 0.5,
    ) -> None:
        super().__init__(contamination, random_state, max_iter)
        self.learning_rate_init = learning_rate_init
        self.bottleneck = bottleneck

    def fit(self, x: np.ndarray) -> TunableReconstruction:
        width = x.shape[1]
        network = MLPRegressor(
            hidden_layer_sizes=(max(width, 2), max(int(width * self.bottleneck), 1), max(width, 2)),
            max_iter=self.max_iter,
            learning_rate_init=self.learning_rate_init,
            random_state=self.random_state,
        )
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            network.fit(x, x.ravel() if width == 1 else x)
        self.network_ = network
        self.threshold_ = float(np.quantile(self.decision_function(x), 1.0 - self.contamination))
        return self


class TunableAutoencoder(autoencoder.AutoencoderDetector):
    """``AutoencoderDetector`` whose learning rate and bottleneck width can be set."""

    def __init__(
        self,
        columns: list[str] | None = None,
        max_iter: int = 300,
        learning_rate_init: float = 0.001,
        bottleneck: float = 0.5,
        **kwargs: Any,
    ) -> None:
        super().__init__(columns=columns, max_iter=max_iter, **kwargs)
        self.learning_rate_init = learning_rate_init
        self.bottleneck = bottleneck

    def _build_estimator(self) -> TunableReconstruction:
        return TunableReconstruction(
            self.contamination,
            self.random_state,
            self.max_iter,
            self.learning_rate_init,
            self.bottleneck,
        )

    def settings(self) -> dict[str, object]:
        return {
            **super().settings(),
            "learning_rate_init": self.learning_rate_init,
            "bottleneck": self.bottleneck,
        }


class SeededDeepSVDD(deep.DeepSVDDDetector):
    """``DeepSVDDDetector`` that also seeds the Python and numpy global generators before fitting.

    The library detector seeds torch only; identical refits of it differ at the 1e-6 to 1e-2 level
    (the neural reliability probes of 2026-12-21: every pair differs, and seeding the two global
    generators makes every pair identical, with or without thread pinning). This is a separate
    class so that no earlier result or default changes."""

    name = "deep_svdd_seeded"

    def fit(self, df: pd.DataFrame) -> Self:
        random.seed(self.random_state)
        np.random.seed(self.random_state)
        return super().fit(df)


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
    "autoencoder": (
        TunableAutoencoder,
        {
            "max_iter": [100, 300, 600],
            "learning_rate_init": [0.0003, 0.001, 0.003],
            "bottleneck": [0.25, 0.5, 0.75],
        },
    ),
    "vae": (
        deep.VAEDetector,
        {"epoch_num": [15, 30, 60, 100], "lr": [0.0003, 0.001, 0.003], "latent_dim": [2, 4, 8]},
    ),
    "deep_svdd": (
        deep.DeepSVDDDetector,
        {
            "epochs": [50, 100, 200, 400],
            "learning_rate": [0.0001, 0.0003, 0.001, 0.003],
            "hidden_neurons": [[32, 16], [64, 32], [128, 64]],
        },
    ),
    "lunar": (
        deep.LUNARDetector,
        {"n_neighbours": [3, 5, 10, 20], "n_epochs": [100, 200, 400], "lr": [0.0003, 0.001, 0.003]},
    ),
}
#: the detectors whose trials are neither memory-traced nor seeded by the selection
NEURAL = ("autoencoder", "vae", "deep_svdd", "lunar")
#: the grid point equal to the library default of a neural detector; the default configuration is
#: always run first, so the draws skip that point and no budget is spent on it twice
DEFAULT_POINTS: dict[str, dict[str, Any]] = {
    "autoencoder": {"max_iter": 300, "learning_rate_init": 0.001, "bottleneck": 0.5},
    "vae": {"epoch_num": 30, "lr": 0.001, "latent_dim": 2},
    "deep_svdd": {"epochs": 100, "learning_rate": 0.0001, "hidden_neurons": [64, 32]},
    "lunar": {"n_neighbours": 5, "n_epochs": 200, "lr": 0.001},
}


def configurations(name: str, budget: int, seed: int) -> list[dict[str, Any]]:
    """The default (empty) configuration first, then distinct seeded draws from the space."""
    space = SPACES[name][1]
    names = list(space)
    grid = [
        {name: values[i] for i, name in enumerate(names)}
        for values in itertools.product(*space.values())
    ]
    grid = [point for point in grid if point != DEFAULT_POINTS.get(name)]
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
    cls: type,
    params: dict[str, Any],
    fit_x: pd.DataFrame,
    val_x: pd.DataFrame,
    labels: np.ndarray,
    trace_memory: bool = True,
) -> dict[str, Any]:
    if trace_memory:
        tracemalloc.start()
    started = time.perf_counter()
    converged = None
    try:
        detector = cls(**params).fit(fit_x)
        scores = detector.score(val_x).to_numpy(dtype=float)
        auc = float(roc_auc_score(labels, scores)) if np.isfinite(scores).all() else None
        status = "ok" if auc is not None else "non_finite_scores"
        error = None
        if not trace_memory and hasattr(detector, "settings"):
            converged = detector.settings().get("converged")
    except Exception as exc:  # a failed configuration is reported, not hidden
        auc, status, error = None, "failed", f"{type(exc).__name__}: {exc}"[:200]
    seconds = time.perf_counter() - started
    peak_bytes = 0
    if trace_memory:
        peak_bytes = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
    trial = {
        "params": params,
        "status": status,
        "auc": auc,
        "seconds": seconds,
        "peak_bytes": peak_bytes,
        "error": error,
    }
    if not trace_memory:  # neural: memory is not traced; the convergence flag, when there is one
        trial |= {"memory_traced": False, "converged": converged}
    return trial


def select(
    name: str,
    train: pd.DataFrame,
    *,
    budget: int = BUDGET,
    seed: int = SEED,
    time_limit: float | None = None,
    checkpoint: Path | None = None,
    tolerance: float = 0.0,
    total_time_limit: float | None = None,
) -> dict[str, Any]:
    """Choose a configuration on ``train`` alone; returns the choice and every trial.

    With ``tolerance`` 0 the choice is the best inner-validation area. With a positive tolerance
    it is the cheapest configuration (time and peak memory, each relative to the largest valid
    trial) whose area is within ``tolerance`` of the best, so it then depends on the measured cost.
    """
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
    started = time.perf_counter()
    for index, params in enumerate(configurations(name, budget, seed)):
        stored = done.get(index)
        resumed = stored is not None and stored["params"] == params
        late = total_time_limit is not None and time.perf_counter() - started > total_time_limit
        if index > 0 and late and not resumed:  # reported and counted, not selected, not stored
            trials.append(
                {
                    "params": params,
                    "status": "not_run",
                    "auc": None,
                    "seconds": 0.0,
                    "peak_bytes": 0,
                    "error": "total time limit reached",
                    "index": index,
                }
            )
            continue
        trial = (
            stored
            if resumed
            else run_trial(cls, params, fit_x, val_corrupted, labels, name not in NEURAL)
        )
        if trial["status"] == "ok" and time_limit is not None and trial["seconds"] > time_limit:
            trial = {**trial, "status": "over_time"}
        trial = {**trial, "index": index}
        if not resumed and checkpoint is not None:
            with checkpoint.open("a") as handle:
                handle.write(json.dumps(trial) + "\n")
        trials.append(trial)
    valid = [t for t in trials if t["status"] == "ok"]
    best = max(valid, key=lambda t: (t["auc"], -t["index"])) if valid else None
    if best and tolerance > 0:
        top_seconds = max(t["seconds"] for t in valid) or 1.0
        top_bytes = max(t["peak_bytes"] for t in valid) or 1
        near = [t for t in valid if t["auc"] >= best["auc"] - tolerance]
        best = min(
            near,
            key=lambda t: (t["seconds"] / top_seconds + t["peak_bytes"] / top_bytes, t["index"]),
        )
    reason = "best inner-validation area" if tolerance <= 0 else "cheapest within the tolerance"
    return {
        "chosen": best["params"] if best else {},
        "reason": reason if best else "default: no configuration succeeded",
        "trials": trials,
        "pareto": pareto(trials),
    }


class Tuned:
    """A detector that selects its own configuration in ``fit``; subclasses set ``base``."""

    base: ClassVar[str]
    default_budget: ClassVar[int] = BUDGET
    default_total_time_limit: ClassVar[float | None] = TOTAL_TIME_LIMIT
    #: the unit executor passes the seed of the run, so the selection varies with it
    takes_run_seed: ClassVar[bool] = True

    def __init__(
        self,
        budget: int | None = None,
        seed: int = SEED,
        time_limit: float | None = None,
        tolerance: float = 0.0,
        checkpoint: Path | None = None,
        total_time_limit: float | None | str = "default",
    ) -> None:
        self.total_time_limit = (
            self.default_total_time_limit if total_time_limit == "default" else total_time_limit
        )
        self.budget = self.default_budget if budget is None else budget
        self.seed, self.time_limit = seed, time_limit
        self.tolerance, self.checkpoint = tolerance, checkpoint
        self.selection: dict[str, Any] | None = None
        self._detector: Any = None

    def _checkpoint_path(self, df: pd.DataFrame) -> Path | None:
        """The given checkpoint, else one keyed by detector, budget, seed and the data itself."""
        folder = os.environ.get(CHECKPOINT_ENV)
        if self.checkpoint is not None or not folder:
            return self.checkpoint
        digest = hashlib.sha256(pd.util.hash_pandas_object(df, index=False).to_numpy().tobytes())
        key = f"{self.base}-{self.budget}-{self.seed}-{df.shape[0]}x{df.shape[1]}"
        return Path(folder) / f"{key}-{digest.hexdigest()[:16]}.jsonl"

    def fit(self, df: pd.DataFrame) -> Tuned:
        self.selection = select(
            self.base,
            df,
            budget=self.budget,
            seed=self.seed,
            time_limit=self.time_limit,
            checkpoint=self._checkpoint_path(df),
            tolerance=self.tolerance,
            total_time_limit=self.total_time_limit,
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
            "tolerance": self.tolerance,
            "total_time_limit": self.total_time_limit,
            "space": SPACES[self.base][1],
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


class TunedIforestExtended(TunedIforest):
    default_budget = EXTENDED_BUDGET


class TunedLofExtended(TunedLof):
    default_budget = EXTENDED_BUDGET


class TunedKnnExtended(TunedKnn):
    default_budget = EXTENDED_BUDGET


class TunedHbosExtended(TunedHbos):
    default_budget = EXTENDED_BUDGET


class _Neural(Tuned):
    default_total_time_limit = NEURAL_TIME_LIMIT


class TunedAutoencoder(_Neural):
    base = "autoencoder"


class TunedVae(_Neural):
    base = "vae"


class TunedDeepSvdd(_Neural):
    base = "deep_svdd"


class TunedLunar(_Neural):
    base = "lunar"


class TunedAutoencoderLean(TunedAutoencoder):
    default_budget = LEAN_BUDGET


class TunedVaeLean(TunedVae):
    default_budget = LEAN_BUDGET


class TunedDeepSvddLean(TunedDeepSvdd):
    default_budget = LEAN_BUDGET


class TunedLunarLean(TunedLunar):
    default_budget = LEAN_BUDGET
