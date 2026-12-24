"""Write the isolated cost campaign specification (tables spanning size, width and structure)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

#: group, category, rows of the training partition (70 percent of the view), columns, note
TABLES = [
    ("openml_47059", "C1", 7847, 6, "small, narrow, numeric"),
    ("openml_40536", "C2a", 5864, 122, "small, wide, mixed types"),
    ("openml_45580", "C1", 8327, 179, "small, very wide, numeric"),
    ("openml_574", "C1", 15949, 17, "medium, numeric"),
    ("openml_46939", "C2a", 35000, 80, "medium, wide, mixed types"),
    ("openml_46340", "C1", 73617, 16, "large, narrow, numeric"),
]
NEURAL_MAX_ROWS = 25000
TUNED_MAX_ROWS = 40000


def cell(cell_id: str, detector: str, fit_cap: int = 0, **extra: object) -> dict:
    return {"id": cell_id, "detector": detector, "fit_cap": fit_cap, **extra}


def build() -> dict:
    cells = [cell("rule_baseline", "rule_baseline"), cell("zscore", "zscore"), cell("iqr", "iqr")]
    cells += [cell(f"{d}", d) for d in ("iforest", "knn", "hbos", "pca")]
    cells += [cell(f"{d}_cap5000", d, 5000) for d in ("iforest", "knn")]
    cells += [
        cell(f"{d}_tuned", f"{d}_tuned", max_train_rows=TUNED_MAX_ROWS) for d in ("iforest", "knn")
    ]
    neural = {"repetitions": 3}
    for d in ("autoencoder", "vae", "deep_svdd", "lunar"):
        cells.append(cell(d, d, max_train_rows=NEURAL_MAX_ROWS, **neural))
        cells.append(cell(f"{d}_cap5000", d, 5000, **neural))
    cells.append(
        cell("autoencoder_lean", "autoencoder_lean", 0, max_train_rows=NEURAL_MAX_ROWS, **neural)
    )
    return {
        "study": "isolated-cost-2026-12-21",
        "purpose": "exploratory",
        "evidence_class": "injected",
        "seed": 20261221,
        "order_seed": 20261222,
        "repetitions": 5,
        "timeout_seconds": 1800,
        "limits": {"load5_per_core": 0.5, "min_free_memory_gb": 2.0, "min_free_disk_gb": 20.0},
        "instability": {"relative_iqr": 0.30, "probe_drift": 0.15},
        "tables": [
            {"group": g, "category": c, "train_rows": rows, "columns": cols, "note": note}
            for g, c, rows, cols, note in TABLES
        ],
        "cells": cells,
    }


def build_2026_12_24() -> dict:
    """The same campaign with serving latency, seeded Deep SVDD and two overhead cells."""
    spec = build()
    seeded = {"repetitions": 3}
    spec["cells"].append(
        cell("deep_svdd_seeded", "deep_svdd_seeded", max_train_rows=NEURAL_MAX_ROWS, **seeded)
    )
    spec["cells"].append(cell("deep_svdd_seeded_cap5000", "deep_svdd_seeded", 5000, **seeded))
    for one in spec["cells"]:
        one["latency"] = "tuned" not in one["id"] and "lean" not in one["id"]
    spec["cells"].append(
        cell("calibration_overhead", "calibration_overhead", tables=["openml_47059"])
    )
    spec["cells"].append(cell("hybrid_overhead", "hybrid_overhead", tables=["seoul_bike"]))
    spec["tables"].append(
        {
            "group": "seoul_bike",
            "category": "batch",
            "train_rows": 0,
            "columns": 9,
            "note": "replayed loads, hybrid overhead only",
            "cells": ["hybrid_overhead"],
        }
    )
    spec["study"] = "isolated-cost-2026-12-24"
    return spec


if __name__ == "__main__":
    target = Path(sys.argv[1])
    target.write_text(json.dumps(build_2026_12_24(), indent=1, sort_keys=True) + "\n")
