"""How much does the tuning budget matter? Random search with 1 to 32 configurations, synthetic.

Rule fixed before the recorded run (nothing else is read; no benchmark dataset is opened). The data,
detectors and search spaces are those of ``tools.detector_tuning_study``. For every detector, family
and seed (ten seeds here, 11 to 110) one list of 32 random configurations is drawn and each is
scored on the validation part and on the test part. The result for a budget ``k`` is the
configuration with the best validation area among the first ``k``, and its test area; the budget
curve is therefore nested, not a set of independent searches. Reported per detector and budget: the
mean test area, the share of cells where the tuned configuration beats the library default on the
test part, the optimism (validation area of the chosen configuration minus its test area), and the
mean test area of a configuration chosen at random from the 32 (what an untuned but non-default
setting would give). The test part is used only to report, never to choose.

Tuning uses labels, so this is a best-achievable bound under a fixed search space, not a deployable
procedure, and it shows behaviour on these synthetic families only.

    python -m tools.tuning_budget_study --out <file>
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

from tools import detector_tuning_study as dts

SEEDS = tuple(range(11, 111, 10))
BUDGETS = (1, 2, 4, 8, 16, 32)


def cell(name: str, family: str, seed: int) -> dict:
    cls, space = dts.SPACES[name]
    train, val, val_y, test, test_y = dts.data(seed, family)
    extra = {"random_state": seed} if cls.supports_random_state else {}
    default = roc_auc_score(test_y, dts.run(cls, extra, train, test)[0])
    val_auc, test_auc = [], []
    for params in dts.draw(space, np.random.default_rng(seed + 1000), max(BUDGETS)):
        try:
            v = roc_auc_score(val_y, dts.run(cls, {**extra, **params}, train, val)[0])
            t = roc_auc_score(test_y, dts.run(cls, {**extra, **params}, train, test)[0])
        except Exception:  # a failed configuration cannot be chosen
            v = t = float("nan")
        val_auc.append(v)
        test_auc.append(t)
    return {"default": float(default), "validation": val_auc, "test": test_auc}


def at_budget(c: dict, k: int) -> tuple[float, float] | None:
    """Validation and test area of the best-on-validation configuration among the first ``k``."""
    v = np.asarray(c["validation"][:k])
    if np.isnan(v).all():
        return None
    i = int(np.nanargmax(v))
    return float(v[i]), float(c["test"][i])


def summarise(cells: dict) -> dict:
    out = {}
    for name, by_family in cells.items():
        entry = {"default": float(np.mean([c["default"] for cs in by_family.values() for c in cs]))}
        entry["random_configuration"] = float(
            np.nanmean([np.nanmean(c["test"]) for cs in by_family.values() for c in cs])
        )
        for k in BUDGETS:
            picked = [(c, at_budget(c, k)) for cs in by_family.values() for c in cs]
            picked = [(c, p) for c, p in picked if p]
            test = np.array([p[1] for _, p in picked])
            entry[f"budget_{k}"] = {
                "mean_test": float(test.mean()),
                "beats_default_share": float(np.mean([p[1] > c["default"] for c, p in picked])),
                "optimism": float(np.mean([p[0] - p[1] for _, p in picked])),
                "cells": len(picked),
            }
        out[name] = entry
    return out


def study() -> dict:
    cells = {
        name: {f: [cell(name, f, s) for s in SEEDS] for f in dts.FAMILIES} for name in dts.SPACES
    }
    return {"seeds": list(SEEDS), "budgets": list(BUDGETS), "summary": summarise(cells)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = study()
    args.out.write_text(json.dumps(result, indent=1) + "\n")
    for name, e in result["summary"].items():
        print(
            name, round(e["default"], 3), [round(e[f"budget_{k}"]["mean_test"], 3) for k in BUDGETS]
        )


if __name__ == "__main__":
    main()
