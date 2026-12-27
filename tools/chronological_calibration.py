"""Change over long spans against local dependence, on retained per-load scores.

Protocol: docs/roadmap/CHRONOLOGICAL_CALIBRATION_PROTOCOL_2026-12-27.md.

    PYTHONPATH=research:. python -m tools.chronological_calibration --store DIR --out FILE
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

from tools.calibration_study import DETECTORS, SEED, interval, rank_cutoff
from tools.history_length_study import ARM, DRAWS, LENGTHS, LIMIT

BLOCKS = (10, 5, 20)
CLASSES = {
    "observation_time": (
        "candanedo_umons",
        "cnc_five_axis_milling",
        "elder_home",
        "german_water_demand",
        "ingv_seismic",
        "metropt_porto",
        "nasa_omni_near_earth_solar_wind",
        "ndbc_moored_buoys",
        "nyc_tlc",
        "rte_france_grid",
        "steel_korea",
        "tetouan_power",
    ),
    "shared_dates": (
        "cftc_cot_disaggregated",
        "fta_national_transit_database",
        "rki_surveillance",
        "us_treasury_dts",
    ),
    "not_a_load_history": (
        "dft_stats19",
        "ademe_dpe",
        "cordis_horizon_europe",
        "inpi_bce_ratios",
        "uk_charity_commission",
        "3pfl",
    ),
}


def block_order(size: int, block: int, rng: np.random.Generator) -> np.ndarray:
    """Positions 0..size-1 with whole blocks of consecutive positions shuffled."""
    blocks = [np.arange(start, min(start + block, size)) for start in range(0, size, block)]
    return np.concatenate([blocks[i] for i in rng.permutation(len(blocks))])


def rates(cut: float, test: np.ndarray) -> tuple[float, float]:
    rate = float((test > cut).mean())
    return rate, float(rate <= LIMIT + 1e-9)


def shuffled(
    pooled: np.ndarray, n: int, test: int, block: int, rng: np.random.Generator
) -> np.ndarray:
    rows = []
    for _ in range(DRAWS):
        drawn = pooled[block_order(len(pooled), block, rng)]
        rows.append(rates(rank_cutoff(drawn[:n]), drawn[n : n + test]))
    return np.mean(rows, axis=0)


def source_rows(part: dict[str, Any]) -> dict[str, dict[str, tuple[float, float]]]:
    """Per detector and length: (rate, within limit) in each condition, averaged over seeds."""
    rng = np.random.default_rng(SEED)
    test = part["batches"]["test"]
    out: dict[str, dict[str, Any]] = {}
    for detector in DETECTORS:
        found: dict[str, dict[str, list]] = {}
        for held in part["per_seed"].values():
            validation = np.asarray(held["validation"][detector], dtype=float)
            plain = np.asarray(held["clean_test"][detector], dtype=float)
            pooled = np.concatenate([validation, plain])
            for n in (n for n in LENGTHS if n <= len(validation)):
                here = found.setdefault(str(n), {})
                here.setdefault("recorded", []).append(rates(rank_cutoff(validation[-n:]), plain))
                # a block of one load is the exchangeable condition
                for block in (1, *BLOCKS):
                    here.setdefault(f"block{block}", []).append(
                        shuffled(pooled, n, test, block, rng)
                    )
        out[detector] = {
            n: {key: tuple(np.mean(v, axis=0).tolist()) for key, v in conditions.items()}
            for n, conditions in found.items()
        }
    return out


def summarise(sources: dict[str, dict]) -> list[dict[str, Any]]:
    rows = []
    for name, members in CLASSES.items():
        names = sorted(set(members) & set(sources))
        for detector in DETECTORS:
            lengths = set.intersection(*(set(sources[s][detector]) for s in names))
            for n in sorted(lengths, key=int):
                per = [sources[s][detector][n] for s in names]
                for i, measure in enumerate(("false_alert_rate", "within_limit")):
                    row: dict[str, Any] = {
                        "class": name,
                        "detector": detector,
                        "n": int(n),
                        "measure": measure,
                        "sources": len(names),
                        "recorded": interval([p["recorded"][i] for p in per], names),
                        "exchangeable": interval([p["block1"][i] for p in per], names),
                    }
                    for block in BLOCKS:
                        key = f"block{block}"
                        row[f"long_range_b{block}"] = interval(
                            [p["recorded"][i] - p[key][i] for p in per], names
                        )
                        row[f"local_b{block}"] = interval(
                            [p[key][i] - p["block1"][i] for p in per], names
                        )
                    rows.append(row)
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    sources = {}
    for path in sorted((args.store / ARM).glob("*.json")):
        part = json.loads(path.read_text())
        if "error" not in part:
            sources[path.stem] = source_rows(part)
            print(path.stem, flush=True)
    report = {"sources": sources, "summary": summarise(sources)}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
