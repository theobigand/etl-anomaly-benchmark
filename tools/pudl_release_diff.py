"""Would a release-over-release comparison have touched each PUDL fault (issue #521)?

Protocol: docs/roadmap/PUDL_RELEASE_DIFF_PROTOCOL_2026-12-27.md.

    python -m tools.pudl_release_diff --cache DIR --out FILE
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from tools import pudl_detector_study as ds
from tools import pudl_eligibility as pl

PREVIOUS = {
    "allocation_to_retired": "v2026.2.0",
    "cash_flow_metadata_override": "v2026.8.0",
    "linkage_nulled_ids": "v2026.7.2",
    "metering_column_map": "v2026.9.0",
    "owner_replaced_by_operator": "v2026.7.2",
    "swapped_balances": "v2024.10.0",
}


def reached(
    previous: pd.DataFrame, faulty: pd.DataFrame, truth: np.ndarray, on: list[str], named: list[str]
) -> dict[str, float | str | int]:
    """Share of faulty and of correct rows that differ from the previous release."""
    old = pl.settled(previous)
    old = old[~old.duplicated(on, keep=False)]
    both = faulty.merge(old, on=on, how="left", suffixes=("", "__p"), indicator=True)
    changed = np.array(both["_merge"] != "both", dtype=bool)
    for column in named:
        if f"{column}__p" in both:
            changed |= pl.differs(both[column], both[f"{column}__p"]) & (both["_merge"] == "both")
        else:  # the column did not exist before
            changed |= faulty[column].notna().to_numpy()
    hit, noise = float(changed[truth].mean()), float(changed[~truth].mean())
    reading = "inherited" if hit < 0.1 else "visible" if hit >= 0.5 and noise < 0.05 else "mixed"
    return {"reached": hit, "noise": noise, "reading": reading, "faulty_rows": int(truth.sum())}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    report = {}
    for name, previous in PREVIOUS.items():
        old, new, tables = pl.INCIDENTS[name]
        ((table, named),) = tables.items()
        try:
            key = pl.primary_key(new, table, args.cache)
            before, after = (
                pd.read_parquet(args.cache / r / f"{table}.parquet") for r in (old, new)
            )
            on = pl.compare(before, after, key, named)["key"]
            data, truth = ds.labelled(before, after, key, named)
            columns = (
                [c for c in data.columns if c not in on and pd.api.types.is_float_dtype(data[c])]
                if named == (pl.MEASURES,)
                else [c for c in named if c in data.columns]
            )
            earlier = pd.read_parquet(pl.fetch(previous, f"{table}.parquet", args.cache))
            report[name] = {"previous": previous, "faulty": old}
            report[name] |= reached(earlier, data, truth, on, columns)
        except Exception as error:  # listed, never silently dropped
            report[name] = {"previous": previous, "error": f"{type(error).__name__}: {error}"}
        print(name, report[name], flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
