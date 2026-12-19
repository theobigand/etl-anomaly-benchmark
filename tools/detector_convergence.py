"""Convergence and reproducibility check of the learned detectors on seeded synthetic data.

Rule fixed before the recorded run: a detector passes when (a) the same seed reproduces its
scores to within float32 noise (largest difference at most 1e-4 of the score scale),
(b) quadrupling its training budget changes the area under the ROC curve by less than 0.02 on
every seed (it had converged at the default budget), and (c) its scores rank alike across seeds
(Spearman correlation of at least 0.8, reported as its own flag).
The data are Gaussian rows with correlated columns and a 5 percent block of shifted outliers in
the test part; no benchmark dataset is read. A first probe used a shift of 5 standard deviations,
which every detector solved perfectly (area 1.0, so a budget change could not show), and an exact
comparison that float32 threading breaks; the shift was lowered to 2 and the comparison relaxed
before the recorded run. It shows that a detector trains and is stable, not
that it detects any real defect.

    python -m tools.detector_convergence --out <file>
"""

from __future__ import annotations

import argparse
import json
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from etl_benchmark.quality import autoencoder, deep  # noqa: E402

SEEDS = (11, 22, 33)
TOLERANCE, MIN_RANK_AGREEMENT, SHIFT, FLOAT32_DIFF = 0.02, 0.8, 2.0, 1e-4
#: detector -> (class, name of the training-budget argument, default budget)
BUDGETS = {
    "autoencoder": (autoencoder.AutoencoderDetector, "max_iter", 300),
    "vae": (deep.VAEDetector, "epoch_num", 30),
    "deep_svdd": (deep.DeepSVDDDetector, "epochs", 100),
    "dif": (deep.DIFDetector, "n_ensemble", 50),
    "ae1svm": (deep.AE1SVMDetector, "epochs", 50),
    "lunar": (deep.LUNARDetector, "n_epochs", 200),
}


def data(
    seed: int, train: int = 1500, test: int = 600
) -> tuple[pd.DataFrame, pd.DataFrame, np.ndarray]:
    rng = np.random.default_rng(seed)
    mixing = rng.normal(size=(8, 8)) / 3 + np.eye(8)
    rows = rng.normal(size=(train + test, 8)) @ mixing
    labels = np.zeros(test, dtype=int)
    labels[rng.permutation(test)[: test // 20]] = 1
    rows[train:][labels == 1, :3] += SHIFT
    frame = pd.DataFrame(rows, columns=[f"c{i}" for i in range(8)])
    return frame.iloc[:train], frame.iloc[train:].reset_index(drop=True), labels


def scores(name: str, seed: int, factor: float, tables) -> np.ndarray:
    cls, argument, default = BUDGETS[name]
    detector = cls(random_state=seed, **{argument: max(1, int(default * factor))})
    detector.fit(tables[0])
    return np.asarray(detector.score(tables[1]), dtype=float)


def check(names=tuple(BUDGETS), seeds=SEEDS, train=1500, test=600) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for name in names:
        per_seed, base = {}, {}
        for seed in seeds:
            fit, held, labels = data(seed, train, test)
            tables = (fit, held)
            first = scores(name, seed, 1.0, tables)
            base[seed] = first
            per_seed[seed] = {
                "auc_default": float(roc_auc_score(labels, first)),
                "auc_quarter": float(roc_auc_score(labels, scores(name, seed, 0.25, tables))),
                "auc_quadruple": float(roc_auc_score(labels, scores(name, seed, 4.0, tables))),
                "same_seed_max_abs_difference": float(
                    np.abs(first - scores(name, seed, 1.0, tables)).max()
                    / max(1.0, np.abs(first).max())
                ),
            }
        # ranks are compared across seeds on one shared test set built from the first seed
        shared = data(seeds[0], train, test)
        cross = [
            float(
                stats.spearmanr(
                    scores(name, a, 1.0, (shared[0], shared[1])),
                    scores(name, b, 1.0, (shared[0], shared[1])),
                ).statistic
            )
            for a, b in combinations(seeds, 2)
        ]
        shift = max(abs(v["auc_quadruple"] - v["auc_default"]) for v in per_seed.values())
        out[name] = {
            "budget_argument": BUDGETS[name][1],
            "cross_seed_spearman_min": min(cross),
            "default_budget": BUDGETS[name][2],
            "max_auc_change_when_budget_x4": shift,
            "per_seed": {str(k): v for k, v in per_seed.items()},
            "reproducible": all(
                v["same_seed_max_abs_difference"] <= FLOAT32_DIFF for v in per_seed.values()
            ),
            "converged_at_default": shift < TOLERANCE,
            "rank_agreement_ok": min(cross) >= MIN_RANK_AGREEMENT,
        }
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = check()
    args.out.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(
        json.dumps(
            {
                k: (v["reproducible"], v["converged_at_default"], v["rank_agreement_ok"])
                for k, v in result.items()
            }
        )
    )


if __name__ == "__main__":
    main()
