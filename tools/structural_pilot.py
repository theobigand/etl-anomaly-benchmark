"""Synthetic pilots: the detail and aggregate unit, and a ramp against a step.

    PYTHONPATH=research:.:src python tools/structural_pilot.py --output JSON

Protocol: docs/roadmap/TEMPORAL_QUALITY_HYBRID_PROTOCOL_2026-12-23.md, sections 3 and 4.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import aggregate_unit as au
import alternative_injectors as ai
import numpy as np
import pandas as pd
import temporal_quality as tq
import unit_natural as un
from sklearn.metrics import average_precision_score, roc_auc_score

SEEDS = range(20)
GROUPS, SHARE = 400, 0.05
DETECTORS = ("zscore", "iforest", "knn")


def views(data: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """What a value detector sees at each information level, without the constraints."""
    return {
        "aggregate_table": data["aggregate"][["lines", "total"]].astype(float),
        "detail_table": data["detail"][["quantity", "price", "amount"]].astype(float),
    }


def aggregate_rows() -> list[dict[str, Any]]:
    rows = []
    for seed in SEEDS:
        fit = views(au.synthetic(GROUPS, 1000 + seed))
        clean = au.synthetic(GROUPS, seed)
        for operator, (unit, _) in au.OPERATORS.items():
            for severity in (0.1, 0.5) if operator != "stale_aggregate" else (0.1,):
                size = len(clean["detail" if unit == "row" else "aggregate"])
                faulty, truth = au.inject(clean, operator, int(size * SHARE), seed, severity)
                if failed := au.validate(clean, faulty, operator, truth):
                    raise ValueError(f"{operator} seed {seed}: {failed}")
                level = "detail_table" if unit == "row" else "aggregate_table"
                frame = views(faulty)[level]
                label = frame.index.isin(truth)
                base = {"seed": seed, "operator": operator, "severity": severity}
                for name in DETECTORS:
                    model = un.make_for(name, seed)().fit(fit[level])
                    score = np.asarray(model.score(frame), dtype=float)
                    rows.append(
                        base
                        | {
                            "information": level,
                            "detector": name,
                            "roc_auc": float(roc_auc_score(label, score)),
                            "ap": float(average_precision_score(label, score)),
                        }
                    )
                found = au.violations(faulty)["rows" if unit == "row" else "groups"]
                rows.append(
                    base
                    | {
                        "information": "declared_constraints",
                        "detector": "constraint_check",
                        "exact": found == set(truth),
                    }
                )
    return rows


def series(seed: int, n: int = 24 * 60) -> np.ndarray:
    rng = np.random.default_rng(seed)
    noise = np.zeros(n)
    for i in range(1, n):
        noise[i] = 0.7 * noise[i - 1] + rng.normal()
    return 3.0 * np.sin(2 * np.pi * np.arange(n) / 24) + noise


def ramp_rows(length: int = 48) -> list[dict[str, Any]]:
    rows = []
    for seed in SEEDS:
        clean = series(seed)
        fit = len(clean) // 2
        start = int(np.random.default_rng(seed).integers(fit + 24 * 7, len(clean) - length))
        for height in (1.0, 2.0, 4.0):
            peak = height * float(clean[:fit].std())
            step = clean.copy()
            step[start : start + length] += peak
            shapes = {"step": step, "ramp": ai.ramp(clean, start, length, peak)[0]}
            for shape, values in shapes.items():
                label = np.zeros(len(values) - fit, bool)
                label[start - fit : start - fit + length] = True
                frame = pd.DataFrame({"value": values})
                mean, sd = values[:fit].mean(), values[:fit].std()
                scores = {
                    "zscore": np.abs(values[fit:] - mean) / sd,
                    "residual_7d": tq.residual(frame, 1).abs().to_numpy()[fit:, 0],
                    "linear_forecast": tq.LinearForecast()
                    .fit(frame.iloc[:fit])
                    .score(frame.iloc[fit:]),
                }
                for detector, score in scores.items():
                    rows.append(
                        {"seed": seed, "shape": shape, "height": height, "detector": detector}
                        | {"roc_auc": float(roc_auc_score(label, np.nan_to_num(score)))}
                    )
    return rows


def summarise(rows: list[dict[str, Any]], keys: list[str]) -> list[dict[str, Any]]:
    table = pd.DataFrame(rows)
    measures = [c for c in ("roc_auc", "ap", "exact") if c in table]
    grouped = table.groupby(keys)[measures]
    # t quantile for 20 seeds (19 degrees of freedom)
    half = 2.093 * grouped.sem()
    bounds = (
        (grouped.mean() - half)
        .add_suffix("_lo95")
        .join((grouped.mean() + half).add_suffix("_hi95"))
    )
    return grouped.mean().join(bounds).reset_index().to_dict("records")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    out = {
        "status": "synthetic tables and series only",
        "seeds": len(SEEDS),
        "aggregate_unit": summarise(
            aggregate_rows(), ["operator", "severity", "information", "detector"]
        ),
        "ramp_against_step": summarise(ramp_rows(), ["shape", "height", "detector"]),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=1).replace("NaN", "null") + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
