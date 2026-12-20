"""Write the study specifications of the fit-cap ablation (registration: verification/studies).

The panel is the eight tables of the fifth exploratory study whose training part exceeds the
neural cap of 20,000 rows. Only the table size (training rows of the stored fifth-study runs) is
read, never an outcome. The caps are 2,000 and 5,000 rows, the neural cap of 20,000, the 50,000
rows above which local outlier factor and kNN were skipped before the unit executor, and no cap.
A cap at or above the training rows of a table is not planned for it.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

STUDY = "exploratory-e8-fit-cap-2026-12-20"
OWNER_SEEDS = {"main": 207645263, "seed2": 20261223, "seed3": 20261224}
PANEL = (
    "openml_46430",
    "openml_46355",
    "openml_43066",
    "openml_46920",
    "openml_46340",
    "openml_46939",
    "openml_279",
    "openml_43873",
)
CAPS = (2000, 5000, 20000, 50000)
LEARNED = ("iforest", "hbos", "lof", "knn", "autoencoder", "vae", "deep_svdd", "lunar")
RULES = ("zscore", "iqr")
#: arms of the main series; the two seed replicates use the registered arm only
ARMS = {"main": (("registered", 0.0), ("shift", 2.0)), "seed2": (("registered", 0.0),)}
ARMS["seed3"] = ARMS["seed2"]


def train_rows(results: Path, groups: tuple[str, ...]) -> dict[str, int]:
    """Training rows per group from the stored fifth-study runs (a data size, not an outcome)."""
    found: dict[str, int] = {}
    for result in results.glob("*/result.json"):
        run = json.loads(result.read_text())
        group = run["config"]["groups"][0]
        if group in groups:
            found[group] = int(run["partitions"]["train_units"])
    missing = sorted(set(groups) - set(found))
    if missing:
        raise ValueError(f"no stored run for {missing}")
    return found


def build(series: str, fifth_spec: dict[str, Any], sizes: dict[str, int]) -> dict[str, Any]:
    category = {p["group"]: p["category"] for p in fifth_spec["participations"]}
    arms: list[dict[str, Any]] = []
    for operator, severity in ARMS[series]:
        base = {"protocol": "P-TAB", "operator": operator, "severity": severity}
        arms.append({**base, "preprocessing": "pooled", "detectors": [*RULES, *LEARNED]})
        arms += [
            {**base, "preprocessing": "pooled", "fit_cap": cap, "detectors": list(LEARNED)}
            for cap in CAPS
        ]
    return {
        "study": STUDY,
        "purpose": "exploratory",
        "owner_seed": OWNER_SEEDS[series],
        "detectors": [*RULES, *LEARNED],
        "arms": arms,
        "participations": [
            {
                "category": category[g],
                "group": g,
                "protocol": "P-TAB",
                "train_rows": sizes[g],
            }
            for g in PANEL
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
    if reserved & set(PANEL):
        raise ValueError(
            f"the panel touches the protected reserve: {sorted(reserved & set(PANEL))}"
        )
    sizes = train_rows(args.fifth_results, PANEL)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for series in OWNER_SEEDS:
        name = "study_spec.json" if series == "main" else f"study_spec_{series}.json"
        text = json.dumps(build(series, fifth, sizes), indent=1, sort_keys=True) + "\n"
        (args.output_dir / name).write_text(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
