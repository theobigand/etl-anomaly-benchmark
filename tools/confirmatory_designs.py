"""Compare confirmatory designs and multiplicity rules by simulation, before any outcome exists.

Everything here is fixed before the run and uses no outcome of any benchmark unit: the standard
deviation is the registered planning value (0.318), the smallest effect of interest 0.10 and the
exploratory target 0.05 are both reported, and the grid of effective cluster counts, correlations
and scenarios is the one written below. A design is not chosen by its power in a scenario that
the data could pick; the registered design (Holm over three contrasts) stays the default and the
comparison shows what each alternative would cost or buy.

Designs, each at familywise level 0.05 (two-sided, as the registered sizing rule):
  single      one primary contrast only (the first), alpha 0.05
  bonferroni  three contrasts, each at 0.05 / 3
  holm        three contrasts, Holm step-down (registered)
  sequence    three contrasts tested in a fixed order, each at 0.05 while the earlier ones reject
  conjunctive all three must be significant at 0.05 each (an intersection-union claim)
Scenarios (true mean differences): null (0, 0, 0); first (delta, 0, 0); all (delta, delta, delta);
mixed (delta, delta/2, 0). The contrasts share clusters, so their statistics correlate (0 or 0.5).

    python -m tools.confirmatory_designs --out <file>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
from target_framework import holm_rejections  # noqa: E402

SIGMA, ALPHA, REPS, SEED = 0.318, 0.05, 4000, 20261219
DELTAS = (0.05, 0.10)
CLUSTERS = (30, 60, 82, 107, 142, 175, 320, 416)  # effective clusters (after the design effect)
RHOS = (0.0, 0.5)
SCENARIOS = {
    "null": (0.0, 0.0, 0.0),
    "first": (1.0, 0.0, 0.0),
    "all": (1.0, 1.0, 1.0),
    "mixed": (1.0, 0.5, 0.0),
}
DESIGNS = ("single", "bonferroni", "holm", "sequence", "conjunctive")


def decide(design: str, p: np.ndarray) -> np.ndarray:
    """Boolean rejection of the three hypotheses, in the order given."""
    if design == "single":
        return np.array([p[0] <= ALPHA, False, False])
    if design == "bonferroni":
        return p <= ALPHA / 3
    if design == "holm":
        return np.array(holm_rejections(list(p), ALPHA))
    if design == "sequence":
        out = np.zeros(3, dtype=bool)
        for i in range(3):
            if p[i] > ALPHA:
                break
            out[i] = True
        return out
    if design == "conjunctive":
        return np.array([bool((p <= ALPHA).all())] * 3)
    raise ValueError(design)


def power(design: str, clusters: int, delta: float, scenario: str, rho: float, reps: int = REPS):
    """Familywise error under null, otherwise any / all / per-contrast rejection rates."""
    rng = np.random.default_rng(SEED)
    cov = SIGMA**2 * (np.full((3, 3), rho) + (1 - rho) * np.eye(3))
    mean = np.array(SCENARIOS[scenario]) * delta
    hits = np.zeros((reps, 3), dtype=bool)
    for r in range(reps):
        x = rng.multivariate_normal(mean, cov, size=clusters)
        p = stats.ttest_1samp(x, 0.0).pvalue
        hits[r] = decide(design, np.asarray(p))
    truth = mean > 0
    if scenario == "null":
        return {"familywise_error": float(hits.any(axis=1).mean())}
    return {
        "any": float(hits.any(axis=1).mean()),
        "all_true_effects": float(hits[:, truth].all(axis=1).mean()),
        "per_contrast": [float(v) for v in hits.mean(axis=0)],
        "false_rejection_of_zero_effect": float(hits[:, ~truth].any(axis=1).mean())
        if (~truth).any()
        else None,
    }


def study(reps: int = REPS) -> dict:
    out: dict = {"sigma": SIGMA, "alpha": ALPHA, "reps": reps, "seed": SEED, "cells": []}
    for delta in DELTAS:
        for rho in RHOS:
            for design in DESIGNS:
                for scenario in SCENARIOS:
                    for n in CLUSTERS if scenario != "null" else (60, 142):
                        out["cells"].append(
                            {
                                "delta": delta,
                                "rho": rho,
                                "design": design,
                                "scenario": scenario,
                                "clusters": n,
                                **power(design, n, delta, scenario, rho, reps),
                            }  # fmt: skip
                        )
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.write_text(json.dumps(study(), indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
