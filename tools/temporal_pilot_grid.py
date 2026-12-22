"""The registered synthetic streaming and drift pilot (see TEMPORAL_PILOT_PROTOCOL_2026-12-22).

PYTHONPATH=research:. python tools/temporal_pilot_grid.py --output report.json
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

import unit_temporal as ut

SEEDS = (1, 2, 3)
DETECTORS = ("running_zscore", "zscore", "iforest", "knn")
CHANGE_AT, ROWS, QUANTILE = 3600, 4000, 0.97


def arms(detector: str) -> list[tuple[str, str]]:
    out = [("micro_batch", a) for a in ("frozen", "periodic", "drift")]
    if detector == "running_zscore":
        out.append(("micro_batch", "incremental"))
    return [*out, ("stream", "frozen")]


def make_for(detector: str, seed: int):
    if detector == "running_zscore":
        return ut.RunningZScore
    import unit_executor as ue

    return ue.make_detector(detector, seed)


def run_one(scenario: str, seed: int, detector: str, mode: str, adaptation: str) -> dict:
    x, times, labels, change = ut.synthetic_series(scenario, seed, rows=ROWS, change_at=CHANGE_AT)
    arm = {"scenario": scenario, "seed": seed, "detector": detector}
    arm |= {"mode": mode, "adaptation": adaptation}
    try:
        result = ut.run(
            x,
            times,
            make_for(detector, seed),
            mode=mode,
            adaptation=adaptation,
            batch_size=100,
            retrain_every=200,
            window=300 if adaptation in ("periodic", "drift") else 0,
            drift_window=100,
            quantile=QUANTILE,
            seed=seed,
        )
        return {
            **arm,
            "status": "completed",
            "metrics": ut.evaluate(result, labels, change_at=change),
            "failed_blocks": result["failed_blocks"],
            "refits": result["refits"],
            "drift_alarms": len(result["drift_alarms"]),
            "cost": result["cost"],
        }
    except Exception as error:  # a failed arm stays listed
        return {**arm, "status": "failed", "error": f"{type(error).__name__}: {error}"}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    runs = [
        run_one(scenario, seed, detector, mode, adaptation)
        for scenario in ut.SCENARIOS
        for seed in SEEDS
        for detector in DETECTORS
        for mode, adaptation in arms(detector)
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"runs": runs}, indent=1, sort_keys=True) + "\n")
    failed = sum(r["status"] != "completed" for r in runs)
    print(json.dumps({"runs": len(runs), "failed": failed}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
