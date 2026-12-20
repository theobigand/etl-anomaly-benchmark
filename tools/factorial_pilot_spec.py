"""Write the study specifications of the factorial pilot (registration: verification/studies).

Design: tables (blocks) x anomaly arms (registered rule, scale 3 and 30, shift 2 and 8) x detector
cells. A cell is a detector at a resource level: ``capped`` (every method fitted on at most 5,000
training rows, library defaults: the equal-resource comparison), ``uncapped`` (all training rows,
defaults: the reference) or ``tuned`` (all training rows, label-free selection among eight
configurations: the best-achievable comparison). Rules have no tuned level. Owner seeds are new
(no injection of the pilot was seen in an earlier study). Only table sizes are read to choose the
panel: the tables of the fifth study with at most 9,800 training rows.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

STUDY = "exploratory-e10-factorial-2026-12-20"
OWNER_SEEDS = {"main": 20261225, "seed2": 20261226}
MAX_TRAIN_ROWS = 9_800
CAP = 5_000
RULES = ("rule_baseline", "zscore", "iqr")
LEARNED = ("iforest", "knn", "autoencoder", "vae")
ARMS = {
    "main": (("registered", 0.0), ("scale", 3.0), ("scale", 30.0), ("shift", 2.0), ("shift", 8.0)),
    "seed2": (("registered", 0.0), ("shift", 2.0)),
}
REPLICATE_TABLES = 5  # the smallest tables only
FAMILY = {
    "rule_baseline": "constraint_rule",
    "zscore": "statistical_rule",
    "iqr": "statistical_rule",
    **dict.fromkeys(("iforest", "knn"), "classical"),
    **dict.fromkeys(("autoencoder", "vae"), "neural"),
}


def sizes_of(results: Path) -> dict[str, int]:
    """Training rows per group from the stored fifth-study runs (a data size, not an outcome)."""
    found: dict[str, int] = {}
    for result in results.glob("*/result.json"):
        run = json.loads(result.read_text())
        found[run["config"]["groups"][0]] = int(run["partitions"]["train_units"])
    return found


def level_of(detector: str, fit_cap: int) -> tuple[str, str]:
    """(detector without suffix, resource level) of a planned cell."""
    if detector.endswith("_tuned"):
        return detector[: -len("_tuned")], "tuned"
    return detector, "capped" if fit_cap else "uncapped"


def build(series: str, fifth_spec: dict[str, Any], sizes: dict[str, int]) -> dict[str, Any]:
    category = {p["group"]: p["category"] for p in fifth_spec["participations"]}
    chosen = sorted(
        ((g, n) for g, n in sizes.items() if n <= MAX_TRAIN_ROWS), key=lambda t: (t[1], t[0])
    )
    if series != "main":
        chosen = chosen[:REPLICATE_TABLES]
    arms: list[dict[str, Any]] = []
    for operator, severity in ARMS[series]:
        base = {"protocol": "P-TAB", "operator": operator, "severity": severity}
        base["preprocessing"] = "pooled"
        arms += [
            {**base, "fit_cap": CAP, "detectors": [*RULES, *LEARNED]},
            {**base, "detectors": [*RULES, *LEARNED]},
            {**base, "detectors": [f"{d}_tuned" for d in LEARNED]},
        ]
    return {
        "study": STUDY,
        "purpose": "exploratory",
        "owner_seed": OWNER_SEEDS[series],
        "detectors": [*RULES, *LEARNED, *(f"{d}_tuned" for d in LEARNED)],
        "arms": arms,
        "participations": [
            {"category": category[g], "group": g, "protocol": "P-TAB", "train_rows": n}
            for g, n in chosen
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fifth-spec", type=Path, required=True)
    parser.add_argument("--fifth-results", type=Path, required=True)
    parser.add_argument("--reserve", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    fifth = json.loads(args.fifth_spec.read_text())
    reserved = set(json.loads(args.reserve.read_text())["clusters"])
    sizes = sizes_of(args.fifth_results)
    touched = reserved & {g for g, n in sizes.items() if n <= MAX_TRAIN_ROWS}
    if touched:
        raise ValueError(f"the panel touches the protected reserve: {sorted(touched)}")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for series in OWNER_SEEDS:
        name = "study_spec.json" if series == "main" else f"study_spec_{series}.json"
        text = json.dumps(build(series, fifth, sizes), indent=1, sort_keys=True) + "\n"
        (args.output_dir / name).write_text(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
