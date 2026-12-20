"""Sample size of the confirmatory contrast family under coherent scenarios, before any outcome.

The three contrasts are rules - classical (a), classical - neural (b) and rules - neural (a + b) on
the same clusters, so they are linearly dependent: the true effects must satisfy rn = a + b, and
"all three equal 0.10" is not a coherent scenario. This tool simulates per-cluster scores of three
detector families (variance s^2 for rules and classical, k^2 s^2 for neural, common within-cluster
correlation rho between families), derives the three paired differences, tests them with paired t
tests and reports the smallest number of effective clusters at which each criterion reaches 0.80:
  marginal   each contrast with a true non-zero effect is rejected with probability 0.80 (the min)
  joint      all contrasts with a true non-zero effect are rejected together
  any        at least one contrast is rejected
for three designs at familywise level 0.05 (two-sided): holm (Holm over the three), single (only
contrast a, level 0.05) and gate (a at 0.05; b and a + b by Holm at 0.05 only if a rejects).
The planning standard deviation of contrast a is sigma_a (0.181 pilot estimate, 0.318 registered
planning value); only contrast a has a pilot estimate. Contrasts b and a + b have no pilot
data (no neural detector in the pilot), so k stands for that ignorance.
The grid is fixed here, before the run.

    python -m tools.family_sizing --out <file>
"""

from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

import numpy as np
from scipy import stats

SEED, REPS, ALPHA, TARGET = 20261220, 1500, 0.05, 0.80
N_GRID = tuple(range(40, 641, 20))
DELTAS = (0.05, 0.10)
SIGMA_A = (0.181, 0.318)
K_NEURAL = (1.0, 2.0)
RHO = (0.0, 0.5)
# scenarios: (true a, true b) in units of delta; a + b is the third contrast
SCENARIOS = {"equal_gaps": (1, 1), "only_a": (1, 0), "only_b": (0, 1), "opposed": (1, -1)}
DESIGNS = ("holm", "single", "gate")


def pvalues(n: int, effects: np.ndarray, sigma_a: float, k: float, rho: float, rng) -> np.ndarray:
    """(reps, 3) two-sided paired t p-values for a, b, a + b."""
    s = sigma_a / np.sqrt(2 * (1 - rho))
    sd = np.array([s, s, k * s])
    cov = rho * np.outer(sd, sd) + (1 - rho) * np.diag(sd**2)
    chol = np.linalg.cholesky(cov)
    z = rng.standard_normal((REPS, n, 3)) @ chol.T
    # means of the families: rules, classical, neural -> contrasts a, b with the stated effects
    a, b = effects
    z += np.array([a + b, b, 0.0])
    contrasts = np.stack([z[..., 0] - z[..., 1], z[..., 1] - z[..., 2], z[..., 0] - z[..., 2]], -1)
    t = contrasts.mean(1) / (contrasts.std(1, ddof=1) / np.sqrt(n))
    return 2 * stats.t.sf(np.abs(t), n - 1)


def rejections(p: np.ndarray, design: str) -> np.ndarray:
    if design == "single":
        return np.stack([p[:, 0] < ALPHA, np.zeros(len(p), bool), np.zeros(len(p), bool)], 1)
    if design == "gate":
        first = p[:, 0] < ALPHA
        rest = p[:, 1:]
        lo = rest.min(1)
        hi = rest.max(1)
        r_lo = lo < ALPHA / 2
        r_hi = r_lo & (hi < ALPHA)
        sec = np.where(rest <= rest.min(1, keepdims=True), r_lo[:, None], r_hi[:, None])
        return np.concatenate([first[:, None], sec & first[:, None]], 1)
    order = np.argsort(p, 1)
    sorted_p = np.take_along_axis(p, order, 1)
    thresholds = ALPHA / np.array([3, 2, 1])
    passed = np.cumprod(sorted_p < thresholds, 1).astype(bool)
    out = np.zeros_like(passed)
    np.put_along_axis(out, order, passed, 1)
    return out


def criteria(rej: np.ndarray, true_nonzero: np.ndarray) -> dict:
    marginal = rej[:, true_nonzero].mean(0).min() if true_nonzero.any() else float("nan")
    joint = rej[:, true_nonzero].all(1).mean() if true_nonzero.any() else float("nan")
    return {"marginal": float(marginal), "joint": float(joint), "any": float(rej.any(1).mean())}


def smallest(curve: dict[int, float]) -> int | None:
    return next((n for n in sorted(curve) if curve[n] >= TARGET), None)


def run() -> dict:
    rng = np.random.default_rng(SEED)
    cells = []
    for delta, sigma_a, k, rho, (name, (ua, ub)) in itertools.product(
        DELTAS, SIGMA_A, K_NEURAL, RHO, SCENARIOS.items()
    ):
        effects = np.array([ua * delta, ub * delta])
        nonzero = np.array([effects[0] != 0, effects[1] != 0, effects.sum() != 0])
        curves = {d: {c: {} for c in ("marginal", "joint", "any")} for d in DESIGNS}
        for n in N_GRID:
            p = pvalues(n, effects, sigma_a, k, rho, rng)
            for d in DESIGNS:
                tested = nonzero & np.array([True, d != "single", d != "single"])
                for c, v in criteria(rejections(p, d), tested).items():
                    curves[d][c][n] = v
        cells.append(
            {
                "delta": delta,
                "sigma_a": sigma_a,
                "k_neural": k,
                "rho": rho,
                "scenario": name,
                "true_effects": [float(effects[0]), float(effects[1]), float(effects.sum())],
                "min_clusters": {
                    d: {c: smallest(v) for c, v in curves[d].items()} for d in DESIGNS
                },
            }
        )
    return {"seed": SEED, "reps": REPS, "n_grid": [N_GRID[0], N_GRID[-1], 20], "cells": cells}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = run()
    args.out.write_text(json.dumps(out, indent=1) + "\n")
    print(len(out["cells"]), "cells")


if __name__ == "__main__":
    main()
