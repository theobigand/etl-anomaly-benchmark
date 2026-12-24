"""Applicability and reliability checks of every registered detector on seeded synthetic fixtures.

    PYTHONPATH=research:.:src python tools/detector_checks.py --output JSON

One check set per detector, adapted to what the method is: completion, finite scores, score
direction, same-seed reruns, independence of a row's score from the other scored rows, seed
sensitivity, a constant column, a missing value, and the internal convergence diagnostic where an
iterative optimiser exposes one. Synthetic fixtures show that a detector behaves as declared; they
say nothing about its quality on real data.
"""

from __future__ import annotations

import argparse
import importlib
import inspect
import json
import sys
import warnings
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import detector_registry as dr
import numpy as np
import pandas as pd
import unit_runner as ur
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

SEEDS = (20261224, 20261225)
TRAIN, TEST, PLANTED, COLUMNS = 1500, 500, 25, 6
#: how a fit is optimised; a detector with no iterative optimiser has nothing to converge
OPTIMISER = {
    "zscore": "none: closed form",
    "iqr": "none: closed form",
    "great_expectations": "none: fitted value ranges",
    "isolation_forest": "none: random trees",
    "lof": "none: neighbour distances",
    "knn": "none: neighbour distances",
    "ecod": "none: empirical distributions",
    "copod": "none: empirical copula",
    "hbos": "none: histograms",
    "pca": "none: matrix decomposition",
    "dif": "none: random untrained representations and trees",
    "ocsvm": "iterative: quadratic programme",
    "autoencoder": "iterative: gradient descent",
    "vae": "iterative: gradient descent",
    "deep_svdd": "iterative: gradient descent",
    "deep_svdd_seeded": "iterative: gradient descent",
    "ae1svm": "iterative: gradient descent",
    "lunar": "iterative: gradient descent",
}
NEAREST = 50


def fixtures(factors: int = 3) -> tuple[pd.DataFrame, pd.DataFrame, np.ndarray]:
    """Rows of ``factors`` latent factors plus noise; planted test rows are shifted in two columns.

    ``factors=0`` gives equally correlated columns, where 95 percent of the variance needs every
    principal component.
    """
    rng = np.random.default_rng(SEEDS[0])
    if factors:
        mix = rng.normal(size=(factors, COLUMNS))
        train, test = (
            rng.normal(size=(n, factors)) @ mix + 0.1 * rng.normal(size=(n, COLUMNS))
            for n in (TRAIN, TEST)
        )
    else:
        mix = np.eye(COLUMNS) + 0.3
        train, test = (rng.normal(size=(n, COLUMNS)) @ mix for n in (TRAIN, TEST))
    planted = np.zeros(TEST, dtype=bool)
    planted[rng.choice(TEST, PLANTED, replace=False)] = True
    test[planted, :2] += 8.0 * train[:, :2].std(axis=0)
    names = [f"c{i}" for i in range(COLUMNS)]
    return pd.DataFrame(train, columns=names), pd.DataFrame(test, columns=names), planted


def constructor(name: str):
    """(seed -> detector, takes a seed, declared constructor defaults)."""
    if name == "deep_svdd_seeded":
        from engine_tuning import SeededDeepSVDD as found
    else:
        spec = dr.spec(name)
        found = getattr(importlib.import_module(spec.module), spec.cls)
    parameters = inspect.signature(found.__init__).parameters
    seeded = "random_state" in parameters or "seed" in parameters
    key = "random_state" if "random_state" in parameters else "seed"
    defaults = {
        n: repr(p.default)
        for n, p in parameters.items()
        if p.default is not inspect.Parameter.empty
    }
    return (lambda seed: found(**{key: seed}) if seeded else found()), seeded, defaults


def scores(make, seed: int, train: pd.DataFrame, test: pd.DataFrame):
    detector = make(seed).fit(train)
    return detector, np.asarray(detector.score(test), dtype=float)


def attempt(work) -> str:
    """ "finite", "not finite" or the error: what a detector does with an input."""
    try:
        return "finite" if np.isfinite(work()).all() else "not finite"
    except Exception as error:
        return f"refused: {type(error).__name__}"


def numeric_checks(name: str) -> dict[str, Any]:
    train, test, planted = fixtures()
    make, seeded, defaults = constructor(name)
    out: dict[str, Any] = {"optimiser": OPTIMISER[name], "defaults": defaults, "seeded": seeded}
    detector, first = scores(make, SEEDS[0], train, test)
    out["completed"], out["finite"] = True, bool(np.isfinite(first).all())
    out["planted_roc_auc"] = round(float(roc_auc_score(planted, first)), 4)
    out["rerun_max_difference"] = float(
        np.abs(first - scores(make, SEEDS[0], train, test)[1]).max()
    )
    alone = np.asarray(detector.score(test.iloc[:NEAREST]), dtype=float)
    scale = float(np.ptp(first)) or 1.0
    out["subset_max_difference"] = float(np.abs(alone - first[:NEAREST]).max() / scale)
    if seeded:
        second = scores(make, SEEDS[1], train, test)[1]
        out["rank_correlation_across_seeds"] = round(float(spearmanr(first, second)[0]), 4)
    flat = {"c_flat": 1.0}
    out["constant_column"] = attempt(
        lambda: scores(make, SEEDS[0], train.assign(**flat), test.assign(**flat))[1]
    )
    holed = test.copy()
    holed.iloc[0, 0] = np.nan
    out["missing_value_at_scoring"] = attempt(lambda: np.asarray(detector.score(holed), float))
    if name == "pca":
        # where every component is kept the reconstruction is exact and the score is round-off
        full_train, full_test, _ = fixtures(factors=0)
        kept, noise = scores(make, SEEDS[0], full_train, full_test)
        out["equally_correlated_columns"] = {
            "columns": COLUMNS,
            "components_kept": int(kept._model.pca_.n_components_),
            "largest_score": float(noise.max()),
            "scores_are_round_off": bool(noise.max() < 1e-12),
        }
    settings = detector.settings() if hasattr(detector, "settings") else {}
    inner = getattr(detector, "_model", getattr(detector, "model", None))
    if "converged" in settings:
        out["convergence"] = {k: settings.get(k) for k in ("converged", "n_iter")}
    elif name == "ocsvm" and hasattr(inner, "n_iter_"):
        out["convergence"] = {
            "converged": getattr(inner, "fit_status_", 0) == 0,
            "n_iter": int(np.max(inner.n_iter_)),
        }
    elif out["optimiser"].startswith("iterative"):
        out["convergence"] = "no internal diagnostic exposed"
    else:
        out["convergence"] = "not applicable"
    return out


def rule_checks(name: str) -> dict[str, Any]:
    """A unit constraint rule on the synthetic fixture of its own protocol, in its native input."""
    spec = dr.spec(name)
    cls = getattr(importlib.import_module(spec.module), spec.cls)
    runner = ur.RUNNERS[spec.unit_protocol]
    train = runner.make(np.random.default_rng(SEEDS[0] + 1))
    clean = runner.make(np.random.default_rng(SEEDS[0]))
    injected, truth = runner.inject(clean, 10, SEEDS[0])
    rule = cls().fit(train)
    found, again = rule.score(injected), cls().fit(train).score(injected)
    flagged = set(found[found > 0].index)
    wanted = {str(t) for t in truth}
    return {
        "optimiser": "none: declared constraints",
        "protocol": spec.unit_protocol,
        "seeded": False,
        "completed": True,
        "finite": bool(np.isfinite(found).all()),
        "units": len(found),
        "faults": len(wanted),
        "faults_flagged": len(wanted & flagged),
        "clean_units_flagged": len(flagged - wanted),
        "rerun_identical": bool(found.equals(again)),
        "convergence": "not applicable",
    }


def run() -> dict[str, Any]:
    warnings.filterwarnings("ignore")
    found: dict[str, Any] = {}
    for name in (*dr.names(), "deep_svdd_seeded"):
        rule = name != "deep_svdd_seeded" and dr.spec(name).unit_protocol
        try:
            found[name] = rule_checks(name) if rule else numeric_checks(name)
        except Exception as error:  # a detector that cannot be checked stays listed
            found[name] = {"completed": False, "error": f"{type(error).__name__}: {error}"[:200]}
    return {
        "status": "synthetic fixtures only",
        "fixtures": {"train": TRAIN, "test": TEST, "planted": PLANTED, "columns": COLUMNS},
        "seeds": list(SEEDS),
        "detectors": found,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(run(), indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
