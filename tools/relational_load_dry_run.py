"""Dry run of the relational load unit on seeded synthetic tables (no real data).

For each injected-orphan level and registered seed, runs the unit end to end (loads, label-free
threshold, injection, alerts) and records recall, the clean false-alert rate and the threshold.
It shows that the unit runs and reacts to the fault; it measures no detector on any source.

    python -m tools.relational_load_dry_run --out <file>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import relational_faults as rf  # noqa: E402
import relational_units as ru  # noqa: E402

DEFAULT_LOADS = ru.LOADS
SEEDS = (42, 1, 2, 3, 4)
LEVELS = (0, 1, 2)
FK = rf.ForeignKey(child="orders", columns=("cid",), parent="customers", parent_columns=("cid",))


def tables(rows: int = 2400, parents: int = 300, natural: float = 0.0) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(7)
    ids = [f"c{i}" for i in range(parents)]
    orders = pd.DataFrame({"cid": rng.choice(ids, rows), "amount": rng.random(rows)})
    orders.loc[rng.random(rows) < natural, "cid"] = "gone"  # natural orphans, never labelled
    return {"customers": pd.DataFrame({"cid": ids}), "orders": orders}


def scenario(natural: float) -> dict:
    data = tables(natural=natural)
    cells = {
        str(level): [ru.relational_cells(data, FK, level, seed) for seed in SEEDS]
        for level in LEVELS
    }
    return {
        level: {
            "false_alert_rate_mean": float(np.mean([c["false_alert_rate"] for c in runs])),
            "recall_mean": float(np.mean([c["recall"] for c in runs])),
            "runs": len(runs),
            "threshold_mean": float(np.mean([c["threshold"] for c in runs])),
        }
        for level, runs in cells.items()
    }


def validation_sweep() -> dict:
    """Clean false-alert rate against the number of loads (so of validation loads) on one table."""
    data = tables(rows=24000, natural=0.03)
    out = {}
    for loads in (40, 100, 200, 400):
        ru.LOADS = loads
        runs = [ru.relational_cells(data, FK, 0, seed) for seed in SEEDS]
        out[str(loads)] = {
            "false_alert_rate_mean": float(np.mean([r["false_alert_rate"] for r in runs])),
            "test_loads": runs[0]["loads"]["test"],
            "validation_loads": runs[0]["loads"]["validation"],
        }
    ru.LOADS = DEFAULT_LOADS
    return out


def dry_run() -> dict:
    return {
        "scenarios": {
            "no_natural_orphans": scenario(0.0),
            "three_percent_natural_orphans": scenario(0.03),
        },
        "validation_sweep_24000_rows_3_percent_natural": validation_sweep(),
        "scope": "seeded synthetic tables; no real source, no detector",
        "seeds": list(SEEDS),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.write_text(json.dumps(dry_run(), indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
