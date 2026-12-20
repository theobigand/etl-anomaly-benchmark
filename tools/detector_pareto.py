"""Pareto front of detectors over quality, time and memory, from the recorded tuning study.

Reads the committed record of ``tools.detector_tuning_study`` (no detector is run, so the output is
a deterministic function of that record). Every detector and arm (library default or tuned) is a
point per anomaly family with three objectives: mean test area (maximize), mean fit plus score
seconds (minimize) and mean peak memory in MB (minimize). A point is on the front when no other
point of the same family is at least as good on all three and strictly better on one. Ties on all
three objectives keep both points.

    python -m tools.detector_pareto --study <study.json> --out <file>
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def points(study: dict) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for name, by_family in study["cells"].items():
        for family, runs in by_family.items():
            runs = [r for r in runs if not r.get("failed")]
            for arm in ("default", "tuned"):
                out.setdefault(family, []).append(
                    {
                        "detector": name,
                        "arm": arm,
                        "auc": float(np.mean([r[f"auc_{arm}"] for r in runs])),
                        "seconds": float(
                            np.mean(
                                [r[f"fit_seconds_{arm}"] + r[f"score_seconds_{arm}"] for r in runs]
                            )
                        ),
                        "peak_mb": float(np.mean([r[f"peak_mb_{arm}"] for r in runs])),
                    }
                )
    return out


def dominates(a: dict, b: dict) -> bool:
    ge = a["auc"] >= b["auc"] and a["seconds"] <= b["seconds"] and a["peak_mb"] <= b["peak_mb"]
    gt = a["auc"] > b["auc"] or a["seconds"] < b["seconds"] or a["peak_mb"] < b["peak_mb"]
    return ge and gt


def front(pts: list[dict]) -> list[dict]:
    return [p for p in pts if not any(dominates(q, p) for q in pts if q is not p)]


def build(study: dict) -> dict:
    pts = points(study)
    return {
        family: {
            "front": sorted(front(p), key=lambda x: -x["auc"]),
            "points": len(p),
            "dominated": len(p) - len(front(p)),
        }
        for family, p in sorted(pts.items())
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--study", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = build(json.loads(args.study.read_text()))
    args.out.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    for family, e in out.items():
        print(family, [f"{p['detector']}:{p['arm']}" for p in e["front"]])


if __name__ == "__main__":
    main()
