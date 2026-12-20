"""Registered analysis of the neural exploratory study (exploratory_e6_neural_2026-12-20).

Per arm and cluster (here the group): best recall of the rule family (z-score, IQR), of the seven
classical detectors and of the six neural detectors; contrasts a = rules - classical,
b = classical - neural, rn = rules - neural; variability ratio k = max(sd(b), sd(rn)) / sd(a)
with a cluster-bootstrap upper 90 percent limit; the design rule of the registration. A cluster
enters an arm only when every detector of the three families completed; missing runs are listed.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

RULES = ("zscore", "iqr")
CLASSICAL = ("iforest", "hbos", "ecod", "copod", "pca", "knn", "lof")
NEURAL = ("autoencoder", "vae", "deep_svdd", "dif", "ae1svm", "lunar")
LIMIT = 1.5
RESAMPLES = 2000
SEED = 20261220


def read_runs(*directories: Path) -> list[dict[str, Any]]:
    runs = []
    for directory in directories:
        for result in sorted(directory.glob("*/result.json")):
            record = json.loads(result.read_text())
            if record.get("status", "completed") == "completed" and "recall_at_k" in record:
                runs.append(record)
    return runs


def arm_of(run: dict[str, Any]) -> str:
    c = run["config"]
    return f"{c.get('operator', 'registered')}:{float(c.get('severity', 0.0))}"


def cells(runs: list[dict[str, Any]]) -> dict[str, dict[str, dict[str, float]]]:
    """arm -> group -> detector -> recall at the budget (an ``identity`` entry for pairing)."""
    out: dict[str, dict[str, dict[str, Any]]] = defaultdict(lambda: defaultdict(dict))
    for run in runs:
        c = run["config"]
        cell = out[arm_of(run)][c["groups"][0]]
        cell[c["detector"]] = float(run["recall_at_k"])
        cell.setdefault("identity", set()).add(
            (c.get("seed"), run.get("k"), run.get("positives"), run.get("units_scored"))
        )
    return out


def contrasts(by_group: dict[str, dict[str, float]]) -> tuple[dict[str, list[float]], list[str]]:
    needed = {*RULES, *CLASSICAL, *NEURAL}
    cols: dict[str, list[float]] = {"a": [], "b": [], "rn": []}
    missing = []
    for group, found in sorted(by_group.items()):
        if needed - set(found) or len(found["identity"]) != 1:  # incomplete or not paired
            missing.append(group)
            continue
        rule = max(found[d] for d in RULES)
        classical = max(found[d] for d in CLASSICAL)
        neural = max(found[d] for d in NEURAL)
        cols["a"].append(rule - classical)
        cols["b"].append(classical - neural)
        cols["rn"].append(rule - neural)
    return cols, missing


def ratio(cols: dict[str, list[float]]) -> float | None:
    sd = {k: float(np.std(v, ddof=1)) for k, v in cols.items()}
    return max(sd["b"], sd["rn"]) / sd["a"] if sd["a"] > 0 else None


def bootstrap_ratio(cols: dict[str, list[float]]) -> dict[str, Any]:
    n = len(cols["a"])
    point = ratio(cols) if n > 2 else None
    if n < 3:
        return {"n": n, "k": point, "upper90": None, "draws": 0}
    rng = np.random.default_rng(SEED)
    draws = []
    for _ in range(RESAMPLES):
        pick = rng.integers(0, n, n)
        k = ratio({key: [v[i] for i in pick] for key, v in cols.items()})
        if k is not None:
            draws.append(k)
    return {
        "n": n,
        "k": point,
        "upper90": float(np.percentile(draws, 90)) if draws else None,
        "draws": len(draws),
    }


def mean_ci(values: list[float]) -> list[float] | None:
    if len(values) < 3:
        return None
    rng = np.random.default_rng(SEED)
    arr = np.asarray(values)
    means = [arr[rng.integers(0, len(arr), len(arr))].mean() for _ in range(RESAMPLES)]
    return [float(arr.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def design_rule(upper: float | None) -> str:
    if upper is None:
        return "undetermined: too few complete clusters"
    if upper <= LIMIT:
        return "family sizing with k = 1 as planning basis; gatekeeping design (a, then b and rn)"
    return "planning basis is contrast a alone; b and rn secondary"


def analyse(runs: list[dict[str, Any]]) -> dict[str, Any]:
    arms = {}
    for arm, by_group in sorted(cells(runs).items()):
        cols, missing = contrasts(by_group)
        arms[arm] = {
            "clusters": len(by_group),
            "complete": len(cols["a"]),
            "incomplete": missing,
            "means": {k: mean_ci(v) for k, v in cols.items()},
            "sd": {k: float(np.std(v, ddof=1)) if len(v) > 1 else None for k, v in cols.items()},
            "ratio": bootstrap_ratio(cols),
        }
        arms[arm]["design_rule"] = design_rule(arms[arm]["ratio"]["upper90"])
    return arms


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--neural", type=Path, required=True)
    parser.add_argument("--earlier", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    result = analyse(read_runs(args.earlier, args.neural))
    args.output.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(
        json.dumps(
            {a: (r["complete"], r["ratio"]["k"], r["ratio"]["upper90"]) for a, r in result.items()}
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
