"""Write the study specifications of the tuned-neural study (registration: verification/studies).

The panel is every table of the fifth exploratory study (exposed, outside the protected reserve)
whose training part has at most 20,000 rows, so that eight configurations of a neural detector
fit within the selection time limit. Only the table size is read, never an outcome. The owner
seeds of the two replicates are those of the tuning study, so the injections of the tables
shared by both studies are identical.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

STUDY = "exploratory-e9-tuned-neural-2026-12-20"
MAX_TRAIN_ROWS = 20_000
NEURAL = ("autoencoder", "vae", "deep_svdd", "lunar")
VARIANTS = ("", "_lean", "_tuned")  # library default, 4 configurations, 8 configurations
OWNER_SEEDS = {"main": 207645263, "seed2": 20261221, "seed3": 20261222}
ARMS = {"main": (("registered", 0.0), ("scale", 3.0), ("shift", 2.0))}
ARMS["seed2"] = ARMS["seed3"] = (("registered", 0.0), ("shift", 2.0))
REPLICATE_TABLES = 8  # the smallest tables only


def sizes_of(results: Path) -> dict[str, int]:
    """Training rows per group from the stored fifth-study runs (a data size, not an outcome)."""
    found: dict[str, int] = {}
    for result in results.glob("*/result.json"):
        run = json.loads(result.read_text())
        found[run["config"]["groups"][0]] = int(run["partitions"]["train_units"])
    return found


def panel(sizes: dict[str, int]) -> list[tuple[str, int]]:
    """Groups within the row limit, smallest first (ties by name)."""
    return sorted(
        ((g, n) for g, n in sizes.items() if n <= MAX_TRAIN_ROWS), key=lambda t: (t[1], t[0])
    )


def build(series: str, fifth_spec: dict[str, Any], sizes: dict[str, int]) -> dict[str, Any]:
    category = {p["group"]: p["category"] for p in fifth_spec["participations"]}
    chosen = panel(sizes)
    if series != "main":
        chosen = chosen[:REPLICATE_TABLES]
    return {
        "study": STUDY,
        "purpose": "exploratory",
        "owner_seed": OWNER_SEEDS[series],
        "detectors": [f"{d}{v}" for d in NEURAL for v in VARIANTS],
        "arms": [
            {"protocol": "P-TAB", "operator": op, "severity": sev, "preprocessing": "pooled"}
            for op, sev in ARMS[series]
        ],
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
    touched = reserved & {g for g, _ in panel(sizes)}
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
