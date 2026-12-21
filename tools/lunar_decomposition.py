"""Where LUNAR's ceiling and floor come from: detector, data, thresholding or anomaly mechanism.

Reads finished study folders (one folder per run: result, config, scores, ground truth). For every
LUNAR run it records recall, the best recall the alert budget allows, the ranking area (AUC) and the
average precision, and matches the same table, fault, seed and cap with k-nearest neighbours when a
study ran both (LUNAR builds on a k-nearest-neighbour graph). A run is at the ceiling when its
recall equals the best the budget allows (every alert is a true fault), at the floor when it is
zero, and between otherwise.

A floor with a high ranking area points at thresholding (the faults rank high but outside the alert
budget); a floor with an area near 0.5 points at the detector or the data (the faults are not
distinguishable); a ceiling that k-nearest neighbours shares points at the data or the mechanism,
not at LUNAR.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

EPS = 1e-9
#: a floor run whose ranking area exceeds this still ranks the faults well
RANKS_WELL = 0.8


def run_record(folder: Path) -> dict[str, Any] | None:
    result = json.loads((folder / "result.json").read_text())
    config = json.loads((folder / "config.json").read_text())
    scores = pd.read_csv(folder / "scores.csv")
    truth = {str(u) for u in json.loads((folder / "ground_truth.json").read_text())["truth"]}
    y = scores["unit"].astype(str).isin(truth).to_numpy()
    both = bool(y.any() and not y.all())
    return {
        "detector": config["detector"],
        "group": config["groups"][0],
        "operator": config.get("operator", "registered"),
        "severity": config.get("severity", 0.0),
        "seed": config["seed"],
        "fit_cap": config.get("fit_cap", 0),
        "recall": float(result["recall_at_k"]),
        "max_recall": float(result["max_recall"]),
        "k": int(result["k"]),
        "positives": int(result["positives"]),
        "auc": float(roc_auc_score(y, scores["score"])) if both else None,
        "ap": float(average_precision_score(y, scores["score"])) if both else None,
        "distinct_scores": int(scores["score"].nunique()),
        "units": int(len(scores)),
    }


def position(record: dict[str, Any]) -> str:
    if record["recall"] <= EPS:
        return "floor"
    return "ceiling" if record["recall"] >= record["max_recall"] - EPS else "between"


def load(directories: list[Path]) -> list[dict[str, Any]]:
    records = []
    for directory in directories:
        for folder in sorted(directory.iterdir()):
            if (folder / "result.json").is_file() and (folder / "scores.csv").is_file():
                record = run_record(folder)
                if record:
                    record["study"] = directory.name
                    records.append(record)
    return records


def recall_correlation(paired) -> float | None:
    if len(paired) < 3:
        return None
    first = [a["recall"] for a, _ in paired]
    second = [b["recall"] for _, b in paired]
    return float(np.corrcoef(first, second)[0, 1])


def decompose(records: list[dict[str, Any]]) -> dict[str, Any]:
    lunar = [r for r in records if r["detector"] == "lunar"]
    key = lambda r: (r["group"], r["operator"], r["severity"], r["seed"], r["fit_cap"])  # noqa: E731
    knn = {key(r): r for r in records if r["detector"] == "knn"}
    out: dict[str, Any] = {"lunar_runs": len(lunar)}
    out["positions"] = dict(Counter(position(r) for r in lunar))
    floors = [r for r in lunar if position(r) == "floor" and r["auc"] is not None]
    out["floor_runs"] = {
        "runs": len(floors),
        "auc_median": float(np.median([r["auc"] for r in floors])) if floors else None,
        "ranks_well": sum(r["auc"] > RANKS_WELL for r in floors),
        "near_chance": sum(r["auc"] < 0.6 for r in floors),
    }
    ceilings = [r for r in lunar if position(r) == "ceiling"]
    out["ceiling_runs"] = {
        "runs": len(ceilings),
        "budget_limited": sum(r["max_recall"] < 1 - EPS for r in ceilings),
        "auc_median": float(np.median([r["auc"] for r in ceilings if r["auc"] is not None]))
        if ceilings
        else None,
    }
    paired = [(r, knn[key(r)]) for r in lunar if key(r) in knn]
    out["paired_with_knn"] = {
        "pairs": len(paired),
        "same_position": sum(position(a) == position(b) for a, b in paired),
        "lunar_floor_knn_not": sum(position(a) == "floor" != position(b) for a, b in paired),
        "knn_floor_lunar_not": sum(position(b) == "floor" != position(a) for a, b in paired),
        "median_auc_difference": float(
            np.median(
                [
                    a["auc"] - b["auc"]
                    for a, b in paired
                    if a["auc"] is not None and b["auc"] is not None
                ]
            )
        )
        if paired
        else None,
        "recall_correlation": float(
            np.corrcoef([a["recall"] for a, _ in paired], [b["recall"] for _, b in paired])[0, 1]
        )
        if len(paired) > 2
        else None,
    }
    by_operator: dict[str, Any] = {}
    for operator in sorted({r["operator"] for r in lunar}):
        mine = [r for r in lunar if r["operator"] == operator]
        by_operator[operator] = dict(Counter(position(r) for r in mine))
    out["by_operator"] = by_operator
    out["by_table"] = {}
    for g in sorted({r["group"] for r in lunar}):
        mine = [r for r in lunar if r["group"] == g]
        areas = [r["auc"] for r in mine if r["auc"] is not None]
        out["by_table"][g] = {
            "positions": dict(Counter(position(r) for r in mine)),
            "auc_median": float(np.median(areas)) if areas else None,
        }
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("studies", type=Path, nargs="+")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    report = decompose(load(args.studies))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    print(
        json.dumps(
            {k: report[k] for k in ("lunar_runs", "positions", "floor_runs", "ceiling_runs")}
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
