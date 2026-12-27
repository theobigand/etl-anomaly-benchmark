"""Reconstruct labelled processing faults from public PUDL releases (issue #521).

Protocol: docs/roadmap/PUDL_ELIGIBILITY_PROTOCOL_2026-12-27.md. No detector is run.

    python -m tools.pudl_eligibility --cache DIR --out FILE
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

BASE = "https://s3.us-west-2.amazonaws.com/pudl.catalyst.coop"
LAST_YEAR, TOLERANCE, MIN_INCIDENTS, MIN_CELLS, MAX_NOISE = 2023, 1e-9, 5, 30, 0.01
MEASURES = "*measures"
# incident -> (release before, release with the fix, {table: named columns})
INCIDENTS: dict[str, tuple[str, str, dict[str, tuple[str, ...]]]] = {
    "non_utility_property_typo": (
        "v2026.10.0",
        "v2026.11.0",
        {
            "core_rus7__yearly_balance_sheet_assets": (MEASURES,),
            "core_rus12__yearly_balance_sheet_assets": (MEASURES,),
        },
    ),
    "metering_column_map": (
        "v2026.10.0",
        "v2026.11.0",
        {"core_eia861__yearly_advanced_metering_infrastructure": ("short_form", "entity_type")},
    ),
    "checkbox_read_as_null": (
        "v2026.10.0",
        "v2026.11.0",
        {
            "core_eia861__yearly_dynamic_pricing": (
                "time_of_use_pricing",
                "critical_peak_pricing",
                "real_time_pricing",
                "variable_peak_pricing",
            )
        },
    ),
    "owner_replaced_by_operator": (
        "v2026.8.0",
        "v2026.9.0",
        {"out_eia__yearly_generators_by_ownership": ("utility_id_pudl", "utility_name_eia")},
    ),
    "linkage_nulled_ids": (
        "v2026.8.0",
        "v2026.9.0",
        {
            "out_pudl__yearly_assn_eia_ferc1_plant_parts": (
                "report_date",
                "report_year",
                "plant_id_pudl",
                "utility_id_pudl",
            )
        },
    ),
    "state_code_without_state": (
        "v2026.9.0",
        "v2026.10.0",
        {"core_eia__entity_plants": ("state_id_fips",)},
    ),
    "cash_flow_metadata_override": (
        "v2026.9.0",
        "v2026.10.0",
        {
            "core_ferc1__yearly_cash_flows_sched120": (
                "row_type_xbrl",
                "is_within_table_calc",
                "balance",
                "ferc_account",
            )
        },
    ),
    "swapped_balances": (
        "v2024.11.0",
        "v2025.2.0",
        {
            "core_ferc1__yearly_other_regulatory_liabilities_sched278": (
                "starting_balance",
                "ending_balance",
            )
        },
    ),
    "rate_base_dropped": (
        "v2025.2.0",
        "v2025.5.0",
        {"out_ferc1__yearly_rate_base": (MEASURES,)},
    ),
    "annual_reporters": (
        "v2026.11.0",
        "v2026.12.0",
        {
            "core_eia923__monthly_boiler_fuel": (MEASURES,),
            "core_eia923__monthly_generation": (MEASURES,),
        },
    ),
    "allocation_to_retired": (
        "v2026.3.0",
        "v2026.4.0",
        {"out_eia923__monthly_generation_fuel_by_generator_energy_source": (MEASURES,)},
    ),
}


def fetch(release: str, name: str, cache: Path) -> Path:
    path = cache / release / name
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        urllib.request.urlretrieve(f"{BASE}/{release}/{name}", part)
        part.replace(path)
    return path


def primary_key(release: str, table: str, cache: Path) -> list[str]:
    try:
        path = fetch(release, "pudl_parquet_datapackage.json", cache)
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        return []  # early releases ship no data package: the protocol's fallback applies
    package = json.loads(path.read_text())
    for resource in package["resources"]:
        if resource["name"] == table:
            key = resource.get("schema", {}).get("primaryKey", [])
            return [key] if isinstance(key, str) else list(key)
    return []


def differs(before: pd.Series, after: pd.Series) -> np.ndarray:
    a, b = before.reset_index(drop=True), after.reset_index(drop=True)
    missing_a, missing_b = a.isna().to_numpy(), b.isna().to_numpy()
    if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
        x = pd.to_numeric(a, errors="coerce").to_numpy(dtype=float, na_value=np.nan)
        y = pd.to_numeric(b, errors="coerce").to_numpy(dtype=float, na_value=np.nan)
        unequal = ~np.isclose(x, y, rtol=TOLERANCE, atol=0, equal_nan=True)
    else:
        unequal = a.astype(str).to_numpy() != b.astype(str).to_numpy()
    return np.where(missing_a | missing_b, missing_a != missing_b, unequal)


def settled(table: pd.DataFrame) -> pd.DataFrame:
    """Rows of report years that no later source data can change."""
    if "report_year" in table and table["report_year"].notna().any():
        year = pd.to_numeric(table["report_year"], errors="coerce")
    elif "report_date" in table:
        year = pd.to_datetime(table["report_date"], errors="coerce").dt.year
    else:
        return table
    return table[~(year > LAST_YEAR)]


def compare(
    before: pd.DataFrame, after: pd.DataFrame, key: list[str], named: tuple[str, ...]
) -> dict[str, Any]:
    shared = [c for c in before.columns if c in after.columns]
    measures = [c for c in shared if c not in key and pd.api.types.is_float_dtype(after[c].dtype)]
    columns = measures if named == (MEASURES,) else [c for c in named if c in shared]
    on = [c for c in key if c in shared and c not in columns] or [
        c for c in shared if c not in columns and c not in measures
    ]
    left, right = settled(before), settled(after)
    # a key repeated inside one release cannot be matched one to one
    left = left[~left.duplicated(on, keep=False)]
    right = right[~right.duplicated(on, keep=False)]
    both = left.merge(right, on=on, how="outer", suffixes=("__a", "__b"), indicator=True)
    matched = both[both["_merge"] == "both"]
    marked = {c: int(differs(matched[f"{c}__a"], matched[f"{c}__b"]).sum()) for c in columns}
    others = [c for c in shared if c not in on and c not in columns]
    changed = sum(int(differs(matched[f"{c}__a"], matched[f"{c}__b"]).sum()) for c in others)
    return {
        "key": on,
        "matched_rows": len(matched),
        "only_before": int((both["_merge"] == "left_only").sum()),
        "only_after": int((both["_merge"] == "right_only").sum()),
        "marked_cells": marked,
        "other_cells": len(matched) * len(others),
        "other_changed": changed,
    }


def verdict(tables: dict[str, dict[str, Any]]) -> dict[str, Any]:
    cells = sum(sum(t["marked_cells"].values()) for t in tables.values())
    other = sum(t["other_cells"] for t in tables.values())
    noise = sum(t["other_changed"] for t in tables.values()) / other if other else 0.0
    return {
        "marked_cells": cells,
        "noise_share": noise,
        "missing_records": sum(t["only_after"] for t in tables.values()),
        "counts": bool(noise <= MAX_NOISE and cells >= MIN_CELLS),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    incidents: dict[str, Any] = {}
    for name, (old, new, tables) in INCIDENTS.items():
        found: dict[str, Any] = {}
        files = {}
        try:
            for table, named in tables.items():
                paths = [fetch(r, f"{table}.parquet", args.cache) for r in (old, new)]
                files |= {
                    f"{p.parent.name}/{p.name}": hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in paths
                }
                before, after = (pd.read_parquet(p) for p in paths)
                found[table] = compare(before, after, primary_key(new, table, args.cache), named)
            incidents[name] = {"releases": [old, new], "tables": found, "files": files}
            incidents[name] |= verdict(found)
        except Exception as error:  # listed, never silently dropped
            incidents[name] = {"releases": [old, new], "error": f"{type(error).__name__}: {error}"}
        print(name, {k: incidents[name].get(k) for k in ("marked_cells", "noise_share", "error")})
    count = sum(bool(i.get("counts")) for i in incidents.values())
    report = {
        "incidents": incidents,
        "clean_incidents": count,
        "evaluable": count >= MIN_INCIDENTS,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
