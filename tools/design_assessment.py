"""Confirmatory design sizing at the neural variability measured in the exploratory neural study.

Reuses the simulation of tools/family_sizing.py with the variability ratios k of that study (1.0 as
the equal-variance reference, 1.62 its estimate and 2.57 its upper 90 percent limit on the primary
arm). It reads no outcome of any reserve cluster and authorises nothing.

    python -m tools.design_assessment --out <file>
"""

from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

import numpy as np

from tools import family_sizing as fs

SEED = 20261221
K_MEASURED = (1.0, 1.62, 2.57)
SIGMA_A = (0.181, 0.318)
DELTAS = (0.05, 0.10)
RHO = 0.5
SCENARIOS = {"equal_gaps": (1, 1), "only_a": (1, 0)}
DESIGN_EFFECTS = (1.0, 1.3, 1.7, 2.0)


def raw_clusters(effective: int | None, design_effect: float) -> int | None:
    return None if effective is None else int(np.ceil(effective * design_effect))


def run() -> dict:
    rng = np.random.default_rng(SEED)
    cells = []
    for delta, sigma_a, k, (name, (ua, ub)) in itertools.product(
        DELTAS, SIGMA_A, K_MEASURED, SCENARIOS.items()
    ):
        effects = np.array([ua * delta, ub * delta])
        nonzero = np.array([effects[0] != 0, effects[1] != 0, effects.sum() != 0])
        curves = {d: {"marginal": {}, "joint": {}} for d in fs.DESIGNS}
        for n in fs.N_GRID:
            p = fs.pvalues(n, effects, sigma_a, k, RHO, rng)
            for d in fs.DESIGNS:
                tested = nonzero & np.array([True, d != "single", d != "single"])
                crit = fs.criteria(fs.rejections(p, d), tested)
                for c in curves[d]:
                    curves[d][c][n] = crit[c]
        minimum = {d: {c: fs.smallest(v) for c, v in curves[d].items()} for d in curves}
        cells.append(
            {
                "delta": delta,
                "sigma_a": sigma_a,
                "k_neural": k,
                "scenario": name,
                "min_effective": minimum,
                "raw_at_design_effect": {
                    str(de): {d: raw_clusters(minimum[d]["joint"], de) for d in minimum}
                    for de in DESIGN_EFFECTS
                },
            }
        )
    return {"seed": SEED, "reps": fs.REPS, "rho": RHO, "cells": cells}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = run()
    args.out.write_text(json.dumps(out, indent=1) + "\n")
    print(len(out["cells"]), "cells")


if __name__ == "__main__":
    main()
