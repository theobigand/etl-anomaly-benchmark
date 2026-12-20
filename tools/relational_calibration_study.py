"""Compare threshold calibrations of the relational load rule on seeded synthetic tables.

The registered rule alerts when a load's orphan share is above the 95th percentile of the clean
validation loads, which at the registered 40 loads means eight loads. This study asks which
calibration keeps the false-alert rate near the 5 percent budget, with and without natural orphans,
and how many loads that needs. Everything is fixed before the run; no real source is read.

Procedures (alert when the share is strictly above the threshold):
  registered       95th percentile of the validation loads (40 percent to 60 percent of the loads)
  pooled_quantile  95th percentile of the reference and validation loads (the first 60 percent)
  conformal        the ceil((n + 1) * 0.95)-th smallest pooled share, infinite when that exceeds n
                   (marginal false-alert control for exchangeable loads)
  binomial_bound   the 95th percentile of a binomial load of the pooled rows' natural orphan rate
                   raised to its upper 95 percent Clopper-Pearson bound (needs one rate, so it
                   assumes loads are alike)
Scenarios: natural orphan rate 0 (none), 0.03 (constant), and 0.03 on average with a rate that
varies from load to load (beta-distributed, concentration 40). Loads: 40, 100, 200. Faulty loads
(30 percent of the test loads) carry the registered severity of level 0, 1 or 2. 200 seeds per cell.
Amendment after the first run (its record is kept): recall was 1.00 in nearly every cell at levels 1
and 2, which cannot separate procedures, so the weakest registered level 0 was added; no procedure,
scenario or load count changed.
Reported per cell: mean and 90th percentile of the clean false-alert rate, the share of seeds whose
rate exceeds 0.10, and the mean recall. It is software evidence on synthetic tables only.

    python -m tools.relational_calibration_study --out <file>
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import relational_faults as rf  # noqa: E402

BUDGET, FAULT_SHARE, SEEDS, ROWS_PER_LOAD, PARENTS = 0.05, 0.3, 200, 100, 300
LOADS = (40, 100, 200)
LEVELS = (0, 1, 2)
SCENARIOS = ("none", "constant", "varying")
PROCEDURES = ("registered", "pooled_quantile", "conformal", "binomial_bound")
FK = rf.ForeignKey(child="orders", columns=("cid",), parent="customers", parent_columns=("cid",))


def tables(loads: int, scenario: str, rng: np.random.Generator) -> dict[str, pd.DataFrame]:
    rows = loads * ROWS_PER_LOAD
    ids = [f"c{i}" for i in range(PARENTS)]
    orders = pd.DataFrame({"cid": rng.choice(ids, rows)})
    if scenario != "none":
        if scenario == "constant":
            rate = np.full(loads, 0.03)
        else:
            rate = rng.beta(0.03 * 40, 0.97 * 40, size=loads)
        per_row = np.repeat(rate, ROWS_PER_LOAD)
        orders.loc[rng.random(rows) < per_row, "cid"] = "gone"
    return {"customers": pd.DataFrame({"cid": ids}), "orders": orders}


def threshold(procedure: str, ref: np.ndarray, val: np.ndarray) -> float:
    pooled = np.concatenate([ref, val])
    if procedure == "registered":
        return float(np.quantile(val, 1 - BUDGET))
    if procedure == "pooled_quantile":
        return float(np.quantile(pooled, 1 - BUDGET))
    if procedure == "conformal":
        k = math.ceil((len(pooled) + 1) * (1 - BUDGET))
        return float(np.sort(pooled)[k - 1]) if k <= len(pooled) else math.inf
    if procedure == "binomial_bound":
        hits = int(round(pooled.sum() * ROWS_PER_LOAD))
        total = len(pooled) * ROWS_PER_LOAD
        upper = float(stats.beta.ppf(1 - BUDGET, hits + 1, total - hits)) if hits < total else 1.0
        return float(stats.binom.ppf(1 - BUDGET, ROWS_PER_LOAD, upper) / ROWS_PER_LOAD)
    raise ValueError(procedure)


def cell(loads: int, scenario: str, level: int, seed: int) -> dict[str, dict[str, float]]:
    rng = np.random.default_rng([seed, loads, level])
    data = tables(loads, scenario, rng)
    child = data["orders"]
    parts = [child.iloc[i * ROWS_PER_LOAD : (i + 1) * ROWS_PER_LOAD] for i in range(loads)]
    ref_end, val_end = int(loads * 0.4), int(loads * 0.6)
    shares = np.array([rf.orphan_share(FK, data, p) for p in parts])
    ref, val = shares[:ref_end], shares[ref_end:val_end]
    test = parts[val_end:]
    faulty = set(
        int(i) for i in rng.permutation(len(test))[: max(1, round(FAULT_SHARE * len(test)))]
    )
    test_shares = []
    for i, load in enumerate(test):
        if i in faulty:
            load, _ = rf.inject_orphans(FK, data, load.copy(), level, rng)
        test_shares.append(rf.orphan_share(FK, data, load))
    test_shares = np.array(test_shares)
    mask = np.isin(np.arange(len(test)), list(faulty))
    out = {}
    for name in PROCEDURES:
        alerts = test_shares > threshold(name, ref, val)
        out[name] = {"far": float(alerts[~mask].mean()), "recall": float(alerts[mask].mean())}
    return out


def study(seeds: int = SEEDS) -> dict:
    rows = []
    for loads in LOADS:
        for scenario in SCENARIOS:
            for level in LEVELS:
                runs = [cell(loads, scenario, level, s) for s in range(seeds)]
                for name in PROCEDURES:
                    far = np.array([r[name]["far"] for r in runs])
                    rows.append(
                        {
                            "loads": loads, "scenario": scenario, "level": level, "procedure": name,
                            "far_mean": float(far.mean()), "far_p90": float(np.quantile(far, 0.9)),
                            "share_far_above_0.10": float((far > 0.10).mean()),
                            "recall_mean": float(np.mean([r[name]["recall"] for r in runs])),
                        }
                    )  # fmt: skip
    return {"seeds": seeds, "budget": BUDGET, "rows": rows}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.write_text(json.dumps(study(), indent=1) + "\n")


if __name__ == "__main__":
    main()
