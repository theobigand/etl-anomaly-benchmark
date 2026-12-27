"""Lost records and source-to-target checks on the PUDL faults (issue #521).

Protocol: docs/roadmap/PUDL_RECONCILIATION_PROTOCOL_2026-12-27.md.

    python -m tools.pudl_reconciliation --cache DIR --raw DIR --store DIR --out FILE
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import roc_auc_score

from tools import pudl_detector_study as ds
from tools import pudl_eligibility as pl
from tools import value_swap_study as vs

MONEY, MWH, RELATIVE, CARRIED = 2.0, 1.0, 0.01, 0.5
ASSOCIATED = "investments_associated_orgs_"
IDENTITIES: dict[str, dict[str, int]] = {
    "total_utility_plant": {"utility_plant_in_service": 1, "construction_work_in_progress": 1},
    "net_utility_plant": {"total_utility_plant": 1, "depreciation_and_amortization": -1},
    "total_other_property_and_investments": dict.fromkeys(
        [
            "non_utility_property",
            "investments_subsidiary_companies",
            ASSOCIATED + "patronage_capital",
            ASSOCIATED + "other_general_funds",
            ASSOCIATED + "other_non_general_funds",
            "investments_economic_development",
            "investments_other",
            "special_funds",
        ],
        1,
    ),
    "total_current_and_accrued": dict.fromkeys(
        [
            "cash_general_funds",
            "cash_construction_funds_trustee",
            "special_deposits",
            "investments_temporary",
            "notes_receivable",
            "accounts_receivable_sales_of_energy",
            "accounts_receivable_other",
            "renewable_energy_credits",
            "materials_and_supplies",
            "fuel_stock",
            "prepayments",
            "other_current_and_accrued",
        ],
        1,
    ),
    "total": dict.fromkeys(
        [
            "net_utility_plant",
            "total_other_property_and_investments",
            "total_current_and_accrued",
            "regulatory",
            "other_deferred_debits",
            "unamortized_debt_discount_property_losses",
            "accumulated_deferred_income_taxes_debits",
        ],
        1,
    ),
}


def read(cache: Path, release: str, table: str) -> pd.DataFrame:
    return pl.settled(pd.read_parquet(pl.fetch(release, f"{table}.parquet", cache)))


def judge(affected: set, flagged: set, universe: set, fixed_flagged: set, fixed: set) -> dict:
    hit = len(flagged & affected)
    recall = hit / len(affected) if affected else 0.0
    false_share = len(fixed_flagged) / len(fixed) if fixed else 0.0
    return {
        "units": len(universe),
        "affected": len(affected),
        "flagged": len(flagged),
        "recall": round(recall, 4),
        "precision": round(hit / len(flagged), 4) if flagged else None,
        "flagged_share": round(len(flagged) / len(universe), 4),
        "flagged_share_fixed": round(false_share, 4),
        "finds": bool(recall >= 0.5 and false_share <= 0.05),
    }


def units_of(table: pd.DataFrame, columns: list[str]) -> set:
    return set(table[columns].dropna().itertuples(index=False, name=None))


def short_of_mode(table: pd.DataFrame, unit: list[str]) -> set:
    size = table.groupby(unit, observed=True).size()
    return set(size[size < size.mode().iloc[0]].index)


def fewer_rows(table: pd.DataFrame, previous: pd.DataFrame, unit: list[str]) -> set:
    size = table.groupby(unit, observed=True).size()
    old = previous.groupby(unit, observed=True).size()
    return set(old.index[size.reindex(old.index, fill_value=0) < old])


# --- balance sheets --------------------------------------------------------------------------


def balance_sheets(cache: Path, release: str, side: str) -> pd.DataFrame:
    parts = []
    for form in ("rus7", "rus12"):
        table = read(cache, release, f"core_{form}__yearly_balance_sheet_{side}")
        table = table.assign(
            form=form,
            borrower=table["borrower_id_rus"].astype(str),
            year=pd.to_datetime(table["report_date"]).dt.year,
            line=table.filter(regex="_type$").iloc[:, 0].astype(str),
        )
        parts.append(table[["form", "borrower", "year", "line", "ending_balance"]])
    return pd.concat(parts, ignore_index=True)


def broken_identities(assets: pd.DataFrame, unit: list[str]) -> set:
    wide = assets.pivot_table(index=unit, columns="line", values="ending_balance", aggfunc="sum")
    broken = pd.Series(False, index=wide.index)
    for total, parts in IDENTITIES.items():
        if total not in wide:
            continue
        value = sum(
            sign * (wide[c].fillna(0).abs() if sign < 0 else wide[c].fillna(0))
            for c, sign in parts.items()
            if c in wide
        )
        broken |= wide[total].notna() & ((wide[total] - value).abs() > MONEY)
    return set(broken[broken].index)


def raw_balance_sheets(raw: Path, form: str) -> pd.DataFrame:
    parts = []
    for path in sorted(raw.glob(f"{form}-*.zip")):
        with zipfile.ZipFile(path) as archive:
            (name,) = [n for n in archive.namelist() if n.endswith("BalanceSheet.csv")]
            text = archive.read(name).decode("latin-1")
        # RUS 12 rows end with a delimiter: without index_col=False every column shifts by one
        parts.append(pd.read_csv(io.StringIO(text), dtype=str, index_col=False))
    return pd.concat(parts, ignore_index=True)


def carried(source: pd.DataFrame, published: pd.DataFrame) -> dict[str, float]:
    """Per raw column, the share of its nonzero values found among the unit's published balances."""
    values = {
        unit: np.sort(part.dropna().to_numpy(dtype=float))
        for unit, part in published.groupby(["borrower", "year"])["ending_balance"]
    }
    years = pd.to_numeric(source["Year"], errors="coerce")
    units = list(zip(source["RUSBorrowerId"].astype(str), years, strict=True))
    shares = {}
    for column in source.columns[4:]:
        found = total = 0
        for unit, value in zip(units, pd.to_numeric(source[column], errors="coerce"), strict=True):
            if pd.isna(value) or value == 0 or unit not in values:
                continue
            pool = values[unit]
            at = np.searchsorted(pool, value - 1.0)
            total += 1
            found += bool(at < len(pool) and pool[at] <= value + 1.0)
        if total:
            shares[column] = found / total
    return shares


def lost_balance_lines(cache: Path, raw: Path) -> dict[str, Any]:
    faulty, fixed, previous = (
        balance_sheets(cache, r, "assets") for r in ("v2026.10.0", "v2026.11.0", "v2026.9.0")
    )
    unit, key = ["form", "borrower", "year"], ["form", "borrower", "year", "line"]
    nonzero = fixed[fixed["ending_balance"].fillna(0) != 0]
    absent = units_of(nonzero, key) - units_of(faulty, key)
    affected = {k[:3] for k in absent}
    filed: set = set()
    for form in ("rus7", "rus12"):
        source = raw_balance_sheets(raw, form)
        numbers = source.iloc[:, 4:].apply(pd.to_numeric, errors="coerce")
        keep = numbers.fillna(0).ne(0).any(axis=1)
        years = pd.to_numeric(source["Year"], errors="coerce")
        filed |= {
            (form, str(b), int(y))
            for b, y in zip(source["RUSBorrowerId"][keep], years[keep], strict=True)
            if y <= pl.LAST_YEAR
        }
    universe = units_of(fixed, unit) | units_of(faulty, unit) | filed

    def checks(table: pd.DataFrame) -> dict[str, set]:
        return {
            "release_comparison": fewer_rows(table, previous, unit),
            "volume": short_of_mode(table, unit),
            "key_coverage": filed - units_of(table, unit),
            "form_identities": broken_identities(table, unit),
        }

    on_fixed = checks(fixed)
    result: dict[str, Any] = {
        name: judge(affected, flagged, universe, on_fixed[name], universe)
        for name, flagged in checks(faulty).items()
    }
    columns = {}
    for label, release, assets in (
        ("faulty", "v2026.10.0", faulty),
        ("fixed", "v2026.11.0", fixed),
    ):
        published = pd.concat([assets, balance_sheets(cache, release, "liabilities")])
        columns[label] = {
            form: carried(raw_balance_sheets(raw, form), published[published["form"] == form])
            for form in ("rus7", "rus12")
        }
    flagged = {
        label: {f"{f}:{c}" for f, part in found.items() for c, s in part.items() if s < CARRIED}
        for label, found in columns.items()
    }
    result["raw_columns"] = {
        "truth": sorted(flagged["faulty"] - flagged["fixed"]),
        "flagged_faulty": sorted(flagged["faulty"]),
        "flagged_fixed": sorted(flagged["fixed"]),
        "columns_checked": sum(len(p) for p in columns["faulty"].values()),
        "shares": columns,
    }
    return result


# --- rate base -------------------------------------------------------------------------------


def rate_base(cache: Path) -> dict[str, Any]:
    faulty, fixed, previous = (
        read(cache, r, "out_ferc1__yearly_rate_base")
        for r in ("v2025.2.0", "v2025.5.0", "v2024.11.0")
    )
    unit = ["utility_id_ferc1", "report_year"]
    line = [*unit, "xbrl_factoid"]
    full = [*line, "plant_function", "plant_status", "utility_type"]

    def keys(table: pd.DataFrame, columns: list[str]) -> set:
        text = table[columns].astype(str)
        return set(text.itertuples(index=False, name=None))

    def expected(release: str) -> set:
        parts = [
            read(cache, release, f"out_ferc1__yearly_detailed_balance_sheet_{side}")
            for side in ("assets", "liabilities")
        ]
        source = pd.concat(parts, ignore_index=True)
        inside = source["in_rate_base"].eq(True)  # booleans, with a few missing
        return keys(source[inside & (source["ending_balance"].fillna(0) != 0)], line)

    affected = {k[:2] for k in keys(fixed, full) - keys(faulty, full)}
    universe = keys(fixed, unit) | keys(faulty, unit)

    def checks(table: pd.DataFrame, release: str) -> dict[str, set]:
        source = expected(release)
        return {
            "release_comparison": keys_of(fewer_rows(table, previous, unit)),
            "volume": keys_of(short_of_mode(table, unit)),
            "key_coverage": {k[:2] for k in source} - keys(table, unit),
            "line_coverage": {k[:2] for k in source - keys(table, line)},
        }

    def keys_of(units: set) -> set:
        return {tuple(str(v) for v in u) for u in units}

    on_fixed = checks(fixed, "v2025.5.0")
    every = keys(fixed, unit) | {k[:2] for k in expected("v2025.5.0")}
    return {
        name: judge(affected, flagged, universe | flagged, on_fixed[name], every)
        for name, flagged in checks(faulty, "v2025.2.0").items()
    }


# --- generation ------------------------------------------------------------------------------

ALLOCATED = "out_eia923__monthly_generation_fuel_by_generator_energy_source"
REPORTED = "core_eia923__monthly_generation_fuel"


def plant_years(table: pd.DataFrame) -> pd.Series:
    year = pd.to_datetime(table["report_date"]).dt.year
    return table["net_generation_mwh"].astype(float).groupby([table["plant_id_eia"], year]).sum()


def apart(total: pd.Series, reference: pd.Series) -> set:
    index = total.index.union(reference.index)
    a, b = total.reindex(index, fill_value=0.0), reference.reindex(index, fill_value=0.0)
    return set(index[(a - b).abs() > np.maximum(MWH, RELATIVE * b.abs())])


def lost_generation(cache: Path) -> dict[str, Any]:
    faulty, fixed, previous = (
        read(cache, r, ALLOCATED) for r in ("v2026.9.0", "v2026.10.0", "v2026.8.0")
    )
    source = {r: plant_years(read(cache, r, REPORTED)) for r in ("v2026.9.0", "v2026.10.0")}
    affected = apart(plant_years(faulty), plant_years(fixed))
    universe = set(plant_years(fixed).index) | set(plant_years(faulty).index)

    def checks(table: pd.DataFrame, release: str) -> dict[str, set]:
        year = pd.to_datetime(table["report_date"]).dt.year.rename("year")
        dated = table.assign(year=year)
        return {
            "release_comparison": apart(plant_years(table), plant_years(previous)),
            "volume": short_of_mode(dated, ["plant_id_eia", "year"]),
            "key_coverage": set(source[release][source[release] != 0].index)
            - set(plant_years(table).index),
            "conservation": apart(plant_years(table), source[release]),
        }

    on_fixed = checks(fixed, "v2026.10.0")
    every = set(plant_years(fixed).index) | set(source["v2026.10.0"].index)
    return {
        name: judge(affected, flagged, universe | flagged, on_fixed[name], every)
        for name, flagged in checks(faulty, "v2026.9.0").items()
    }


# --- cell faults -----------------------------------------------------------------------------


def wrong_owner_name(table: pd.DataFrame, entities: pd.DataFrame) -> np.ndarray:
    names = entities.drop_duplicates("utility_id_eia").set_index("utility_id_eia")
    expected = table["utility_id_eia"].map(names["utility_name_eia"])
    known = table["utility_id_eia"].notna().to_numpy()
    return known & pl.differs(table["utility_name_eia"], expected)


def broken_roll_forward(table: pd.DataFrame) -> np.ndarray:
    moved = (
        table["starting_balance"]
        + table["increase_in_other_regulatory_liabilities"].fillna(0)
        - table["decrease_in_other_regulatory_liabilities"].fillna(0)
    )
    return ((moved - table["ending_balance"]).abs() > MONEY).fillna(False).to_numpy(dtype=bool)


def labelled(cache: Path, name: str) -> tuple[pd.DataFrame, np.ndarray, pd.DataFrame]:
    old, new, tables = pl.INCIDENTS[name]
    ((table, named),) = tables.items()
    before, after = (pd.read_parquet(pl.fetch(r, f"{table}.parquet", cache)) for r in (old, new))
    data, truth = ds.labelled(before, after, pl.primary_key(new, table, cache), named)
    return data, truth, pl.settled(after)


def cell_checks(cache: Path) -> dict[str, Any]:
    result = {}
    for name, flag in {
        "owner_replaced_by_operator": lambda t, r: wrong_owner_name(
            t,
            pd.read_parquet(pl.fetch(r, "core_eia__entity_utilities.parquet", cache)),
        ),
        "swapped_balances": lambda t, r: broken_roll_forward(t),
    }.items():
        old, new, _ = pl.INCIDENTS[name]
        data, truth, fixed = labelled(cache, name)
        rows, fixed_rows = set(range(len(data))), set(range(len(fixed)))
        result[name] = judge(
            set(np.flatnonzero(truth)),
            set(np.flatnonzero(flag(data, old))),
            rows,
            set(np.flatnonzero(flag(fixed, new))),
            fixed_rows,
        )
    old, new, _ = pl.INCIDENTS["allocation_to_retired"]
    data, truth, fixed = labelled(cache, "allocation_to_retired")
    years = pd.to_datetime(data["report_date"]).dt.year
    affected = set(zip(data["plant_id_eia"][truth], years[truth], strict=True))
    table = read(cache, old, ALLOCATED)
    on_fixed = apart(plant_years(fixed), plant_years(read(cache, new, REPORTED)))
    flagged = apart(plant_years(table), plant_years(read(cache, old, REPORTED)))
    universe = set(plant_years(table).index)
    result["allocation_to_retired"] = judge(
        affected, flagged, universe | flagged, on_fixed, set(plant_years(fixed).index)
    )
    return result


# --- conditional relationships ----------------------------------------------------------------


def conditional_scores(
    table: pd.DataFrame, seed: int, clean: pd.DataFrame | None = None
) -> np.ndarray:
    """The largest, over columns, of the rank of the surprise given all the other columns.

    Each half is predicted by a model fitted on the other half, or on ``clean`` when given.
    """
    scored = len(table)
    if clean is not None:
        table = pd.concat([table, clean[table.columns]], ignore_index=True)
    encoded = vs.Encoder(table)(table).astype("float64").replace([np.inf, -np.inf], np.nan)
    targets = [
        c
        for c in table.columns
        if encoded[c].nunique() >= 2 and (table[c].dtype.kind in "iuf" or table[c].nunique() <= 50)
    ]
    rng = np.random.default_rng(seed)
    if clean is None:
        halves = np.array_split(rng.permutation(scored), 2)
        folds = [(halves[0], halves[1]), (halves[1], halves[0])]
    else:
        folds = [(np.arange(scored), scored + rng.permutation(len(table) - scored))]
    best = np.zeros(scored)
    for column in targets:
        x, y = encoded.drop(columns=column), encoded[column].to_numpy()
        surprise = np.full(scored, np.nan)
        for held, other in folds:
            fit = other[: ds.REFERENCE]
            fit = fit[~np.isnan(y[fit])]
            # a column wholly missing in the fitting half cannot be split on, and breaks the binning
            used = x.columns[x.iloc[fit].notna().any()]
            if table[column].dtype.kind in "iuf":
                if len(fit) < 2:
                    continue
                model = HistGradientBoostingRegressor(random_state=seed).fit(
                    x[used].iloc[fit], y[fit]
                )
                residual = np.abs(y[held] - model.predict(x[used].iloc[held]))
                scale = np.nanmedian(residual) or np.nanmean(residual) or 1.0
                surprise[held] = residual / scale
            elif len(np.unique(y[fit])) >= 2:
                model = vs.model(seed).fit(x[used].iloc[fit], y[fit])
                surprise[held] = vs.surprise(model, x[used].iloc[held], y[held])
        ranked = pd.Series(surprise).rank(pct=True).fillna(0).to_numpy()
        best = np.maximum(best, ranked)
    return best


def conditional(cache: Path, store: Path) -> dict[str, Any]:
    store.mkdir(parents=True, exist_ok=True)
    log = store / "cells.jsonl"
    done = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    seen = {(d["incident"], d["seed"]) for d in done}
    for name, (old, new, tables) in pl.INCIDENTS.items():
        ((table, named),) = list(tables.items())[:1]
        if (name, ds.SEEDS[-1]) in seen or len(tables) != 1:
            continue
        paths = [cache / r / f"{table}.parquet" for r in (old, new)]
        if not all(p.exists() for p in paths):
            continue
        before, after = (pd.read_parquet(p) for p in paths)
        key = pl.primary_key(new, table, cache)
        marks = pl.compare(before, after, key, named)
        if sum(marks["marked_cells"].values()) < pl.MIN_CELLS:
            continue
        data, faulty = ds.labelled(before, after, key, named)
        for seed in ds.SEEDS:
            if (name, seed) in seen:
                continue
            rng = np.random.default_rng(seed)
            drawn = np.sort(rng.choice(len(data), size=min(ds.ROWS, len(data)), replace=False))
            part, truth = data.iloc[drawn].reset_index(drop=True), faulty[drawn]
            row = {"incident": name, "seed": seed, "prevalence": float(truth.mean())}
            row["auc"] = float(roc_auc_score(truth, conditional_scores(part, seed)))
            with log.open("a") as handle:
                handle.write(json.dumps(row) + "\n")
            done.append(row)
            print(name, seed, round(row["auc"], 3), flush=True)
    per = pd.DataFrame(done).groupby("incident")["auc"].mean()
    return {
        "incidents": per.round(4).to_dict(),
        "mean_auc": round(float(per.mean()), 3),
        "incidents_found": int((per >= ds.FOUND).sum()),
    }


def contamination(cache: Path, store: Path) -> dict[str, Any]:
    """The conditional model fitted on corrected rows outside the draw.

    Protocol: docs/roadmap/CONDITIONAL_CONTAMINATION_PROTOCOL_2026-12-27.md.
    """
    store.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, (old, new, tables) in pl.INCIDENTS.items():
        ((table, named),) = list(tables.items())[:1]
        paths = [cache / r / f"{table}.parquet" for r in (old, new)]
        if len(tables) != 1 or not all(p.exists() for p in paths):
            continue
        before, after = (pd.read_parquet(p) for p in paths)
        key = pl.primary_key(new, table, cache)
        marks = pl.compare(before, after, key, named)
        if sum(marks["marked_cells"].values()) < pl.MIN_CELLS:
            continue
        data, faulty = ds.labelled(before, after, key, named)
        on, fixed = marks["key"], pl.settled(after).reset_index(drop=True)
        for seed in ds.SEEDS:
            rng = np.random.default_rng(seed)
            drawn = np.sort(rng.choice(len(data), size=min(ds.ROWS, len(data)), replace=False))
            part, truth = data.iloc[drawn].reset_index(drop=True), faulty[drawn]
            used = fixed.merge(part[on].drop_duplicates(), on=on, how="left", indicator=True)
            pool = fixed[(used["_merge"] == "left_only").to_numpy()]
            pool = pool.sample(min(len(pool), ds.REFERENCE), random_state=seed)
            auc = float(roc_auc_score(truth, conditional_scores(part, seed, pool)))
            rows.append({"incident": name, "seed": seed, "auc": auc, "fit_rows": len(pool)})
            print(name, seed, round(auc, 3), flush=True)
    (store / "clean_fit.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    per = pd.DataFrame(rows).groupby("incident")[["auc", "fit_rows"]].mean()
    return {
        "auc": per["auc"].round(4).to_dict(),
        "fit_rows": per["fit_rows"].round().to_dict(),
        "mean_auc": round(float(per["auc"].mean()), 3),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("cache", "raw", "store", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)
    report: dict[str, Any] = {}
    for name, step in {
        "non_utility_property": lambda: lost_balance_lines(args.cache, args.raw),
        "rate_base_dropped": lambda: rate_base(args.cache),
        "generation_lost": lambda: lost_generation(args.cache),
        "cell_faults": lambda: cell_checks(args.cache),
        "conditional": lambda: conditional(args.cache, args.store),
    }.items():
        try:
            report[name] = step()
        except Exception as error:  # listed, never silently dropped
            report[name] = {"error": f"{type(error).__name__}: {error}"}
        shown = {k: v for k, v in report[name].items() if k != "raw_columns"}
        print(name, json.dumps(shown, default=str), flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1, sort_keys=True, default=str) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
