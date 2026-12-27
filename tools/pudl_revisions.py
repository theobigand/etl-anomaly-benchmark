"""How revisions between successive PUDL releases spread over monthly loads (#521).

Protocol: docs/roadmap/OBSERVED_REVISIONS_PROTOCOL_2026-12-27.md.

    python -m tools.pudl_revisions --cache DIR --out FILE
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from tools import pudl_eligibility as pl

TABLES = ("core_eia923__monthly_generation_fuel", "core_eia923__monthly_boiler_fuel")
RELEASES = tuple(
    f"v{v}.0" for v in ("2025.2", "2025.5", "2025.8", "2025.11", "2026.2", "2026.5", "2026.8")
) + ("v2026.11.0", "v2026.12.0")
# post hoc: one release changed the storage type, moving nearly every value by rounding only
MATERIAL = 0.001


def per_load(
    before: pd.DataFrame, after: pd.DataFrame, key: list[str], material: float = 0.0
) -> pd.DataFrame:
    """Per report month of both releases: records, changed or gone, and added."""
    measures = [
        c for c in before.columns if c in after and c not in key and before[c].dtype.kind == "f"
    ]
    both = before.merge(after, on=key, how="outer", suffixes=("__a", "__b"), indicator=True)
    matched = (both["_merge"] == "both").to_numpy()
    changed = np.zeros(len(both), dtype=bool)
    for c in measures:
        a, b = both[f"{c}__a"], both[f"{c}__b"]
        differs = pl.differs(a, b)
        if material:
            x, y = a.to_numpy(float, na_value=np.nan), b.to_numpy(float, na_value=np.nan)
            differs &= ~np.isclose(x, y, rtol=material, atol=0)  # a null on one side stays
        changed |= differs
    gone = (both["_merge"] == "left_only").to_numpy()
    frame = pd.DataFrame(
        {
            "month": pd.to_datetime(both["report_date"]),
            "records": (matched | gone).astype(int),
            "changed": ((matched & changed) | gone).astype(int),
            "added": (both["_merge"] == "right_only").to_numpy().astype(int),
        }
    )
    table = frame.groupby("month").sum()
    present = set(pd.to_datetime(before["report_date"])) & set(pd.to_datetime(after["report_date"]))
    return table[table.index.isin(present)].reset_index()


def spread(loads: pd.DataFrame) -> dict:
    share = loads["changed"] / loads["records"]
    worst = loads.assign(share=share).nlargest(max(1, round(len(loads) / 10)), "share")
    total = int(loads["changed"].sum())
    by_pair = loads.groupby("pair")["changed"].sum().sort_values(ascending=False)
    needed = int((by_pair.cumsum() < 0.9 * total).sum()) + 1 if total else 0
    return {
        "loads": len(loads),
        "records_changed": total,
        "records_added": int(loads["added"].sum()),
        "loads_unchanged": round(float((loads["changed"] == 0).mean()), 4),
        "median_share_of_changed_loads": round(float(share[share > 0].median()), 4),
        "largest_share": round(float(share.max()), 4),
        "changes_in_top_tenth_of_loads": round(float(worst["changed"].sum() / total), 4),
        "pairs": int(loads["pair"].nunique()),
        "pairs_holding_90pct": needed,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("cache", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)
    report = {}
    for table in TABLES:
        parts, material = [], []
        for old, new in zip(RELEASES, RELEASES[1:], strict=False):
            before, after = (
                pd.read_parquet(pl.fetch(r, f"{table}.parquet", args.cache)) for r in (old, new)
            )
            loads = per_load(before, after, pl.primary_key(new, table, args.cache))
            parts.append(loads.assign(pair=f"{old}..{new}"))
            loads = per_load(before, after, pl.primary_key(new, table, args.cache), MATERIAL)
            material.append(loads.assign(pair=f"{old}..{new}"))
        loads = pd.concat(parts, ignore_index=True)
        report[table] = spread(loads) | {
            "by_pair": loads.groupby("pair")[["records", "changed", "added"]].sum().to_dict("index")
        }
        report[table]["post_hoc_material"] = spread(pd.concat(material, ignore_index=True))
        shown = {k: v for k, v in report[table].items() if k != "by_pair"}
        print(table, json.dumps(shown))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
