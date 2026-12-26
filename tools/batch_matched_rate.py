"""Batch pilot replay with retained scores, compared at matched false-alert rates (issue #522).

Protocol: ``docs/roadmap/BATCH_MATCHED_RATE_PROTOCOL_2026-12-26.md``. The registered runner is
called unchanged; only its metric function is wrapped to keep the scores it was given.

    python -m tools.batch_matched_rate --archived <pilot results> --scores <dir> --out <file>
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import batch_statistics as bs  # noqa: E402
import pipeline_batch as pb  # noqa: E402
import registry_units as ru  # noqa: E402

PAIR = ("constraint_rules", "isolation_forest")
TARGETS = (0.05, 0.10, 0.20)
TOLERANCE = 1e-9
SEED = 42


def rank_cutoff(validation: np.ndarray, alpha: float = pb.ALERT_BUDGET) -> float:
    """Split-conformal cutoff; infinite when the validation set is too small for the level."""
    k = math.ceil((1 - alpha) * (len(validation) + 1) - 1e-12)
    return float(np.sort(validation)[k - 1]) if k <= len(validation) else math.inf


def matched_cutoff(clean: np.ndarray, target: float) -> float:
    """Smallest cutoff whose share of clean scores strictly above it is at most ``target``."""
    allowed = math.floor(target * len(clean) + 1e-12)
    return float(np.sort(clean)[::-1][allowed]) if allowed < len(clean) else -math.inf


def rates(scores: np.ndarray, faulty: np.ndarray, cutoff: float) -> tuple[float, float]:
    """Recall and clean false-alert rate of the alerts strictly above ``cutoff``."""
    flags = scores > cutoff
    return float(flags[faulty].mean()), float(flags[~faulty].mean())


def replay(table: Any) -> list[dict[str, Any]]:
    """The clean-reference arm of one dataset, one row per seed, mechanism, severity, detector."""
    kept: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = []
    original = pb.alert_metrics

    def keep(val: np.ndarray, scores: np.ndarray, faulty: np.ndarray) -> dict[str, float]:
        kept.append((val.copy(), scores.copy(), faulty.copy()))
        return original(val, scores, faulty)

    pb.alert_metrics = keep
    try:
        active = pb.run_source(table, pb.SEEDS, learned=(PAIR[1],))["detectors"]
    finally:
        pb.alert_metrics = original
    # the order of the runner's own loops
    keys = itertools.product(pb.SEEDS, pb.MECHANISMS, pb.LEVELS, active)
    return [
        {
            "seed": seed,
            "mechanism": mechanism,
            "level": level,
            "detector": detector,
            "validation": val.tolist(),
            "scores": scores.tolist(),
            "faulty": faulty.tolist(),
        }
        for (seed, mechanism, level, detector), (val, scores, faulty) in zip(
            keys, kept, strict=True
        )
        if detector in PAIR
    ]


def points(row: dict[str, Any]) -> dict[str, tuple[float, float]]:
    """Recall and false-alert rate of one stream at every operating point."""
    val, scores = np.array(row["validation"]), np.array(row["scores"])
    faulty = np.array(row["faulty"], dtype=bool)
    cutoffs = {
        "historical": float(np.quantile(val, 1 - pb.ALERT_BUDGET)),
        "rank": rank_cutoff(val),
        **{f"matched_{t:.2f}": matched_cutoff(scores[~faulty], t) for t in TARGETS},
    }
    return {name: rates(scores, faulty, c) for name, c in cutoffs.items()}


def differences(rows: list[dict[str, Any]], archived: dict[str, Any]) -> list[str]:
    """Cells where the historical cutoff does not reproduce the archived recall or rate."""
    cells: dict[tuple, list[tuple[float, float]]] = {}
    for row in rows:
        key = (row["detector"], row["mechanism"], str(row["level"]))
        cells.setdefault(key, []).append(points(row)["historical"])
    bad = []
    for (detector, mechanism, level), values in cells.items():
        old = archived["results"][detector][mechanism][level]
        new = np.mean(values, axis=0)
        for name, value in zip(("recall", "false_alert_rate"), new, strict=True):
            if abs(old[name] - value) > TOLERANCE:
                bad.append(f"{detector} {mechanism} {level} {name}: {old[name]} != {value}")
    return bad


def per_dataset(rows: list[dict[str, Any]]) -> dict[str, dict[str, dict[str, float]]]:
    out: dict[str, dict[str, list[tuple[float, float]]]] = {d: {} for d in PAIR}
    for row in rows:
        for name, value in points(row).items():
            out[row["detector"]].setdefault(name, []).append(value)
    return {
        d: {
            name: dict(
                zip(("recall", "false_alert_rate"), np.mean(v, axis=0).tolist(), strict=True)
            )
            for name, v in by_point.items()
        }
        for d, by_point in out.items()
    }


def summarise(datasets: dict[str, Any]) -> dict[str, Any]:
    names = sorted(datasets)
    out = {}
    for point in datasets[names[0]][PAIR[0]]:
        value = {d: np.array([datasets[g][d][point]["recall"] for g in names]) for d in PAIR}
        diff = value[PAIR[0]] - value[PAIR[1]]
        out[point] = {
            "difference": bs.cluster_bootstrap(diff, names, SEED),
            "datasets_rules_ahead": int((diff > 0).sum()),
            "datasets_forest_ahead": int((diff < 0).sum()),
            **{
                d: {
                    metric: float(np.mean([datasets[g][d][point][metric] for g in names]))
                    for metric in ("recall", "false_alert_rate")
                }
                for d in PAIR
            },
        }
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archived", type=Path, required=True)
    parser.add_argument("--scores", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    evidence = ROOT / "verification/evidence"
    groups = json.loads((evidence / "batch_pilot_2026-12-19/pilot_plan.json").read_text())["pilot"]
    audit = json.loads((evidence / "dataset_registry_v2/batch_eligibility.json").read_text())[
        "groups"
    ]
    args.scores.mkdir(parents=True, exist_ok=True)
    datasets, mismatches = {}, []
    for group in groups:
        table, _ = ru.load_group(group, audit[group], ru.bp.VIEWS)
        rows = replay(table)
        (args.scores / f"{group}.json").write_text(json.dumps(rows) + "\n")
        archived = json.loads((args.archived / f"{group}.json").read_text())
        mismatches += [
            f"{group}: {m}" for m in differences(rows, archived["arms"]["clean_reference"])
        ]
        datasets[group] = per_dataset(rows)
        print(group, len(mismatches), flush=True)
    report = {"datasets": datasets, "mismatches": mismatches}
    if not mismatches:
        report["summary"] = summarise(datasets)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    return 1 if mismatches else 0


if __name__ == "__main__":
    raise SystemExit(main())
