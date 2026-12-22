"""Threshold-free metrics of stored runs, read from their scores and ground truth (post hoc).

Nothing is fitted or rewritten: the run directories are only read. Also counts the stored runs
whose effectiveness check passed, which is what makes intended and effective labels coincide.

    PYTHONPATH=research:. python tools/stored_score_metrics.py --output report.json RUN_ROOT...
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import ground_truth as gt
import numpy as np
import pandas as pd

KEYS = ("auroc", "average_precision", "recall_at_positives", "false_alert_rate", "prevalence")


def summarise(roots: list[Path]) -> dict:
    cells: dict[tuple, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    checks = {"runs": 0, "effectiveness_passed": 0}
    for root in roots:
        for path in sorted(root.glob("*/result.json")):
            result = json.loads(path.read_text())
            config = result["config"]
            truth = json.loads((path.parent / "ground_truth.json").read_text())
            scores = pd.read_csv(path.parent / "scores.csv", dtype={"unit": str})
            found = gt.metrics(scores.set_index("unit")["score"], truth["truth"], truth["alerts"])
            checks["runs"] += 1
            checks["effectiveness_passed"] += bool(result["checks"].get("injection_effective"))
            detector = config["detector"]
            if detector == "rule_baseline":
                detector = config.get("rule_set", "train_constraints")
            cell = cells[(config["operator"], config.get("severity", 0.0), detector)]
            for key in KEYS:
                if found[key] is not None:
                    cell[key].append(found[key])
    return {
        "analysis": "post hoc, exploratory, injected faults; means over stored runs",
        "label_check": checks,
        "cells": [
            {
                "operator": operator,
                "severity": severity,
                "detector": detector,
                "runs": len(values["auroc"]),
                **{key: round(float(np.mean(v)), 4) for key, v in sorted(values.items())},
            }
            for (operator, severity, detector), values in sorted(cells.items())
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("roots", type=Path, nargs="+")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summarise(args.roots), indent=1) + "\n")
