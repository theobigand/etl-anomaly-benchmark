"""Partial and complete scale faults in World Development Indicators (#521).

Protocol: docs/roadmap/WDI_PROPAGATION_PROTOCOL_2026-12-29.md.

    python -m tools.wdi_propagation_study --files DIR --out FILE
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import zipfile
from collections.abc import Iterator
from pathlib import Path
from typing import IO
from xml.etree.ElementTree import iterparse

import numpy as np
import pandas as pd

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
FACTOR = 5.0
WANTED = re.compile(r"^(NE\.|NV\.|NY\.GDP\.MKTP\.|PA\.NUS\.FCRF$|EG\.ELC\.)")
FIVE = ("ISL", "IRL", "JPN", "CHE", "USA")
PARTS = {
    "expenditure": (("NE.CON.TOTL.CN", "NE.GDI.TOTL.CN", "NE.RSB.GNFS.CN"), 0.8, 1.2),
    "value_added": (("NV.AGR.TOTL.CN", "NV.IND.TOTL.CN", "NV.SRV.TETC.CN"), 0.5, 1.1),
}
SHARES = ("NV.AGR.TOTL.ZS", "NV.IND.TOTL.ZS", "NV.SRV.TETC.ZS")


def column(reference: str) -> int:
    index = 0
    for letter in reference:
        if not letter.isalpha():
            break
        index = index * 26 + ord(letter) - ord("A") + 1
    return index - 1


def rows(sheet: IO[bytes], strings: list[str]) -> Iterator[dict[int, str]]:
    """Cells of each row of a worksheet, by column index, without loading the sheet."""
    for _, element in iterparse(sheet):
        if element.tag != NS + "row":
            continue
        row = {}
        for cell in element.findall(NS + "c"):
            value = cell.findtext(NS + "v")
            if cell.get("t") == "inlineStr":
                value = "".join(t.text or "" for t in cell.iter(NS + "t"))
            elif value is not None and cell.get("t") == "s":
                value = strings[int(value)]
            if value is not None:
                row[column(cell.get("r", ""))] = value
        yield row
        element.clear()


def data_of(book: zipfile.ZipFile) -> pd.DataFrame:
    """The wanted series of the data sheet, indexed by (country, indicator), one column a year."""
    strings: list[str] = []
    if "xl/sharedStrings.xml" in book.namelist():
        with book.open("xl/sharedStrings.xml") as handle:
            for _, element in iterparse(handle):
                if element.tag == NS + "si":
                    strings.append("".join(t.text or "" for t in element.iter(NS + "t")))
                    element.clear()
    sheets = [n for n in book.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n)]
    name = max(sheets, key=lambda n: book.getinfo(n).file_size)
    with book.open(name) as handle:
        stream = rows(handle, strings)
        header = next(stream)
        country = next(k for k, v in header.items() if v.strip() == "Country Code")
        indicator = next(
            k
            for k, v in header.items()
            if v.strip() in ("Indicator Code", "Series Code", "SeriesCode")
        )
        years = {k: int(float(v)) for k, v in header.items() if re.match(r"^(19|20)\d\d", v)}
        found = {}
        for row in stream:
            code = row.get(indicator, "")
            if WANTED.match(code):
                found[row[country], code] = {y: float(row[k]) for k, y in years.items() if k in row}
    table = pd.DataFrame.from_dict(found, orient="index", columns=sorted(years.values()))
    table.index.names = ["country", "indicator"]
    return table.sort_index()


def read(path: Path) -> pd.DataFrame:
    cache = path.with_suffix(".parquet")
    if not cache.exists():
        with zipfile.ZipFile(path) as outer:
            member = next(n for n in outer.namelist() if n.endswith(".xlsx"))
            with zipfile.ZipFile(outer.open(member)) as book:
                table = data_of(book)
        table.rename(columns=str).to_parquet(cache)
    return pd.read_parquet(cache).rename(columns=int)


def apart(a: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
    """Cells at least FACTOR times larger or smaller than their counterpart (both present)."""
    a, b = a.align(b, join="left")
    ratio = (a / b).where((a != 0) & (b != 0)).abs()
    return (ratio >= FACTOR) | (ratio <= 1 / FACTOR)


def levels(table: pd.DataFrame) -> np.ndarray:
    """Series that are amounts, not rates, growth, shares or prices."""
    codes = table.index.get_level_values("indicator")
    return np.asarray(codes.str.match(r"^(NE|NV)\..*\.(CN|CD|KN|KD|XD|PP\.CD|PP\.KD)$"))


def step(table: pd.DataFrame, first: int | None = None) -> pd.DataFrame:
    """A cell FACTOR times away from the previous year, reading only years from ``first``."""
    seen = table if first is None else table[[y for y in table.columns if y >= first]]
    return apart(seen, seen.shift(1, axis=1))


def of(table: pd.DataFrame, indicator: str) -> pd.DataFrame:
    if indicator not in table.index.get_level_values("indicator"):
        return pd.DataFrame(columns=table.columns, dtype=float)
    return table.xs(indicator, level="indicator")


def outside_parts(table: pd.DataFrame, parts: tuple[str, ...], low: float, high: float):
    """(country by year) True where the parts over current-currency GDP leave the range."""
    gdp = of(table, "NY.GDP.MKTP.CN")
    total = None
    for code in parts:
        part = of(table, code).reindex(gdp.index)
        total = part if total is None else total + part
    ratio = total / gdp
    return ((ratio < low) | (ratio > high)) & ratio.notna(), ratio.notna()


def second(table: pd.DataFrame):
    """Current US$ GDP and components against local currency over the official rate."""
    rate = of(table, "PA.NUS.FCRF")
    out, seen = [], []
    for code in ("NY.GDP.MKTP", "NE.CON.TOTL", "NE.GDI.TOTL", "NV.IND.TOTL"):
        usd = of(table, code + ".CD")
        local = of(table, code + ".CN").reindex(usd.index) / rate.reindex(usd.index)
        out.append(apart(usd, local))
        seen.append(usd.notna() & local.notna())
    return pd.concat(out), pd.concat(seen)


def share(mask: pd.DataFrame, seen: pd.DataFrame, countries, years) -> list[int]:
    """(fired, evaluable) over the cells of the countries (None: all others) and years."""
    pick = mask.index.isin(countries) if countries is not None else ~mask.index.isin(FIVE)
    cols = [y for y in years if y in mask.columns]
    return [
        int((mask[pick][cols] & seen[pick][cols]).sum().sum()),
        int(seen[pick][cols].sum().sum()),
    ]


def accounts(faulty: pd.DataFrame, corrected: pd.DataFrame, previous: pd.DataFrame) -> dict:
    scope = faulty.index.get_level_values("country").isin(FIVE) & levels(faulty)
    years = [y for y in range(2010, 2016) if y in faulty.columns]
    wrong = apart(faulty, corrected.reindex(columns=faulty.columns))
    primary = wrong[scope][years]
    out: dict = {
        "faulty_cells": int(primary.sum().sum()),
        "scope_cells": int(faulty[scope][years].notna().sum().sum()),
        "by_country": primary.sum(axis=1).groupby(level="country").sum().astype(int).to_dict(),
        "indicators": sorted(primary[primary.any(axis=1)].index.get_level_values(1).unique()),
    }
    if not out["faulty_cells"]:
        return out | {"recoverable": False}
    before = [y for y in faulty.columns if y < 2010]
    for name, table in (("faulty", faulty), ("corrected", corrected)):
        for label, mask in (("step", step(table)), ("step_affected_only", step(table, 2010))):
            mask = mask.reindex(index=faulty.index, columns=faulty.columns).fillna(False)
            hit = mask[scope][years] & primary
            out.setdefault(label, {})[name] = {
                "series_with_fault": int(primary.any(axis=1).sum()),
                "series_found": int((mask[scope][years].any(axis=1) & primary.any(axis=1)).sum()),
                "faulty_cells_fired": int(hit.sum().sum()),
                "controls_other_countries": int(mask[~scope & levels(faulty)][years].sum().sum()),
                "controls_earlier_years": int(mask[levels(faulty)][before].sum().sum()),
            }
        checks = {k: outside_parts(table, *v) for k, v in PARTS.items()}
        checks["bound"] = bound(table, SHARES, 100.0)
        checks["second_calculation"] = second(table)
        for label, (mask, seen) in checks.items():
            out.setdefault(label, {})[name] = {
                "affected": share(mask, seen, FIVE, years),
                "other_countries": share(mask, seen, None, years),
            }
    current = faulty.index.get_level_values("indicator").str.endswith((".CN", ".CD"))
    moved = apart(faulty, previous.reindex(columns=faulty.columns)).reindex(faulty.index)
    fixed = apart(corrected, previous.reindex(columns=corrected.columns)).reindex(faulty.index)
    out["previous_release"] = {
        "faulty_cells_fired": int(
            (moved[scope & current][years] & primary[current[scope]]).sum().sum()
        ),
        "faulty_cells_current_price": int(primary[current[scope]].sum().sum()),
        "corrected_fired": int(fixed.fillna(False)[scope & current][years].sum().sum()),
        "other_countries_fired": int(moved.fillna(False)[~scope & current][years].sum().sum()),
    }
    return out | {"recoverable": True}


def bound(table: pd.DataFrame, codes: tuple[str, ...], ceiling: float):
    found = [of(table, c) for c in codes]
    values = pd.concat([f for f in found if len(f)])
    return values > ceiling, values.notna()


def losses(faulty: pd.DataFrame, corrected: pd.DataFrame) -> dict:
    scope = faulty.index.get_level_values("indicator").str.startswith("EG.ELC.LOSS")
    wrong = apart(faulty[scope], corrected.reindex(columns=faulty.columns))
    out: dict = {
        "faulty_cells": int(wrong.sum().sum()),
        "scope_cells": int(faulty[scope].notna().sum().sum()),
        "by_indicator": wrong.sum(axis=1).groupby(level="indicator").sum().astype(int).to_dict(),
    }
    if not out["faulty_cells"]:
        return out | {"recoverable": False}
    hit_series = wrong.any(axis=1)
    out["share_of_years_wrong_in_hit_series"] = float(
        wrong[hit_series].sum().sum() / faulty[scope][hit_series].notna().sum().sum()
    )
    first_bad = [y for y in wrong.columns if wrong[y].any()][0]
    for name, table in (("faulty", faulty), ("corrected", corrected)):
        mask = step(table[table.index.get_level_values(1).str.startswith("EG.ELC.LOSS")])
        out.setdefault("step", {})[name] = {
            "series_found": int(
                (mask.reindex(wrong.index).fillna(False).any(axis=1) & hit_series).sum()
            ),
            "series_with_fault": int(hit_series.sum()),
        }
        out.setdefault("bound", {})[name] = [
            int((of(table, "EG.ELC.LOSS.ZS") > 100).sum().sum()),
            int(of(table, "EG.ELC.LOSS.ZS").notna().sum().sum()),
        ]
        kwh, produced = of(table, "EG.ELC.LOSS.KH"), of(table, "EG.ELC.PROD.KH")
        computed = 100 * kwh / produced.reindex(kwh.index)
        published = of(table, "EG.ELC.LOSS.ZS").reindex(kwh.index)
        mask2 = apart(computed, published)
        seen = computed.notna() & published.notna()
        out.setdefault("second_calculation", {})[name] = [
            int((mask2 & seen).sum().sum()),
            int(seen.sum().sum()),
        ]
    out["first_wrong_year"] = int(first_bad)
    return out | {"recoverable": True}


# Controlled replication: injected scale faults, one country at a time.

YEARS = list(range(2000, 2016))
COMPONENTS = tuple(c for parts, _, _ in PARTS.values() for c in parts)
AMOUNT = r"^(?:(?:NE|NV)\..*\.(?:CN|CD)|NY\.GDP\.MKTP\.(?:CN|CD))$"
SPANS = {"one_year": [2013], "last_six": list(range(2010, 2016)), "all_years": YEARS}
FACTORS = (1000.0, 10.0, 2.0, 1.1)


def largest_log(values) -> float:
    """Largest absolute log of the positive ratios given; NaN when there is none."""
    ratios = np.asarray(values, float).ravel()
    ratios = ratios[np.isfinite(ratios) & (ratios > 0)]
    return float(np.abs(np.log(ratios)).max()) if len(ratios) else float("nan")


def statistics(country: pd.DataFrame, previous: pd.DataFrame, affected: list[int]) -> dict:
    """``country``: indicator by year. ``previous``: the same country in the earlier archive."""
    amounts = country[country.index.str.match(AMOUNT)]
    local = amounts[amounts.index.str.endswith(".CN")]
    seen = local[affected]
    gdp = country.loc["NY.GDP.MKTP.CN"]
    parts = [
        country.reindex(list(codes)).sum(min_count=len(codes)) / gdp
        for codes, _, _ in PARTS.values()
    ]
    dollars = []
    if "PA.NUS.FCRF" in country.index:
        rate = country.loc["PA.NUS.FCRF"]
        for code in amounts.index[amounts.index.str.endswith(".CD")]:
            twin = code[:-2] + "CN"
            if twin in country.index:
                dollars.append(country.loc[code] / (country.loc[twin] / rate))
    return {
        "step": largest_log(local / local.shift(1, axis=1)),
        "step_affected_only": largest_log(seen / seen.shift(1, axis=1)),
        "parts_and_whole": largest_log(parts),
        "second_calculation": largest_log(dollars),
        "previous_release": largest_log(amounts / previous.reindex_like(amounts)),
    }


def injected(country: pd.DataFrame, series: str, years: list[int], factor: float) -> pd.DataFrame:
    codes = country.index
    pick = {
        "components": codes.isin(COMPONENTS),
        "components_and_gdp": codes.isin((*COMPONENTS, "NY.GDP.MKTP.CN")),
        "every_amount": codes.str.match(AMOUNT),
    }[series]
    out = country.copy()
    out.loc[pick, years] *= factor
    return out


def countries(current: pd.DataFrame, previous: pd.DataFrame) -> dict:
    """Countries with GDP and value added in every year, with their earlier values."""
    tables = {}
    for name, part in current.reindex(columns=YEARS).groupby(level="country"):
        part = part.droplevel("country")
        needed = ["NY.GDP.MKTP.CN", *PARTS["value_added"][0]]
        if set(needed) <= set(part.index) and part.loc[needed].notna().all().all():
            old = previous.reindex(columns=YEARS)
            have = name in old.index.get_level_values("country")
            tables[name] = (part, old.xs(name, level="country") if have else part.iloc[:0])
    return tables


def controlled(current: pd.DataFrame, previous: pd.DataFrame) -> dict:
    tables = countries(current, previous)
    out: dict = {"countries": len(tables), "scenarios": [], "thresholds": {}}
    for span, years in SPANS.items():
        clean = pd.DataFrame([statistics(t, p, years) for t, p in tables.values()])
        threshold = clean.quantile(0.95)
        out["thresholds"][span] = threshold.to_dict()
        for series in ("components", "components_and_gdp", "every_amount"):
            for factor in FACTORS:
                got = pd.DataFrame(
                    [
                        statistics(injected(t, series, years, factor), p, years)
                        for t, p in tables.values()
                    ]
                )
                row = {"years": span, "series": series, "factor": factor}
                for check in got:
                    there = got[check].notna()
                    # a single affected year has no step inside it
                    row[check] = (
                        float((got[check][there] > threshold[check]).mean())
                        if there.any()
                        else None
                    )
                    row[f"{check}_countries"] = int(there.sum())
                out["scenarios"].append(row)
    return out


def per_year(table: pd.DataFrame, previous: pd.DataFrame, year: int) -> dict:
    """One country's statistics at ``year``; components carry the step and history checks."""
    parts = table.loc[table.index.isin(COMPONENTS)]
    before = previous.reindex_like(parts)
    gdp = table.loc["NY.GDP.MKTP.CN", year]
    shares = [
        table.reindex(list(c))[year].sum(min_count=len(c)) / gdp for c, _, _ in PARTS.values()
    ]
    change = parts[year] / parts[year - 1]
    logs = np.log(change.where(change > 0))
    return {
        "change": float(logs.median()),
        "step": largest_log(change),
        "parts_and_whole": largest_log(shares),
        "previous_release": largest_log(parts[year] / before[year]),
    }


def flags(rows: pd.DataFrame, clean: pd.DataFrame) -> pd.DataFrame:
    """Each check against the 95th percentile of its fault-free value over countries."""
    peer = (rows["change"] - rows["change"].median()).abs()
    usual = (clean["change"] - clean["change"].median()).abs()
    got = rows.drop(columns="change").assign(peer_comparison=peer)
    limit = clean.drop(columns="change").assign(peer_comparison=usual).quantile(0.95)
    return got > limit[got.columns]


def coverage(current: pd.DataFrame, previous: pd.DataFrame, draws: int = 20, seed: int = 0) -> dict:
    tables = countries(current, previous)
    names = list(tables)

    def at(year: int, hit: set[str], factor: float, years: list[int]) -> pd.DataFrame:
        return pd.DataFrame(
            [
                per_year(
                    injected(t, "components", years, factor) if n in hit else t, tables[n][1], year
                )
                for n, (t, _) in tables.items()
            ],
            index=names,
        )

    rng = np.random.default_rng(seed)
    clean = at(2013, set(), 1.0, [2013])
    out: dict = {"countries": len(names), "by_coverage": [], "over_time": []}
    for factor in (1000.0, 10.0):
        # one faulted row per country; a set of affected countries is a choice between the two
        faulted = at(2013, set(names), factor, [2013])
        for fraction in (None, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0):
            size = 1 if fraction is None else round(fraction * len(names))
            sets = (
                [[n] for n in names]
                if fraction is None
                else [rng.choice(names, size, replace=False) for _ in range(draws)]
            )
            hit_rate, other_rate = [], []
            for chosen in sets:
                mask = clean.index.isin(chosen)
                got = flags(faulted.where(pd.Series(mask, clean.index), clean, axis=0), clean)
                hit_rate.append(got[mask].mean())
                if (~mask).any():
                    other_rate.append(got[~mask].mean())
            out["by_coverage"].append(
                {
                    "factor": factor,
                    "countries_affected": size,
                    "affected": pd.DataFrame(hit_rate).mean().to_dict(),
                    "unaffected": pd.DataFrame(other_rate).mean().to_dict() if other_rate else None,
                }
            )
        for year in range(2008, 2016):
            baseline = at(year, set(), 1.0, [year])
            got = flags(at(year, set(names), factor, list(range(2010, 2014))), baseline)
            out["over_time"].append({"factor": factor, "year": year} | got.mean().to_dict())
    return out


ONE_YEAR = ["step", "parts_and_whole", "peer_comparison"]
EARLIER = range(2001, 2008)
READ = range(2008, 2016)


def one_year(tables: dict, year: int, hit: set[str], factor: float = 10.0) -> pd.DataFrame:
    """Each country's one-year statistics, the countries in ``hit`` carrying the fault."""
    rows = pd.DataFrame(
        [
            per_year(injected(t, "components", [year], factor) if n in hit else t, p, year)
            for n, (t, p) in tables.items()
        ],
        index=list(tables),
    )
    # a persistent fault does not move the step from the year before
    rows["peer_comparison"] = (rows["change"] - rows["change"].median()).abs()
    return rows[ONE_YEAR]


def history(tables: dict, hit: set[str]) -> pd.DataFrame:
    """Pooled country-years of the calibration period, a fault in ``hit`` throughout it."""
    faulty = {
        n: (injected(t, "components", list(EARLIER), 10.0) if n in hit else t, p)
        for n, (t, p) in tables.items()
    }
    return pd.concat([one_year(faulty, year, set()) for year in EARLIER])


def calibration(current: pd.DataFrame, previous: pd.DataFrame, seed: int = 0) -> dict:
    tables = countries(current, previous)
    names = list(tables)
    clean = {y: one_year(tables, y, set()) for y in READ}
    faulty = {y: one_year(tables, y, set(names)) for y in READ}
    rng = np.random.default_rng(seed)
    out: dict = {"other_countries": [], "earlier_years": [], "earlier_years_contaminated": []}

    def rates(limit: pd.Series, year: int, rows) -> dict:
        # one country faulty at a time for the peer comparison: its median is that of the clean year
        return {
            "false_alerts": (clean[year].loc[rows] > limit).mean().to_dict(),
            "detected": (lone[year].loc[rows] > limit).mean().to_dict(),
        }

    lone = {}
    for year in READ:
        rows = faulty[year].copy()
        at = per_year_changes(tables, year, 1.0)
        moved = per_year_changes(tables, year, 10.0)
        rows["peer_comparison"] = (moved - at.median()).abs()
        lone[year] = rows
    for year in READ:
        got = []
        for _ in range(200):
            order = rng.permutation(names)
            fit, read = order[: len(names) // 2], order[len(names) // 2 :]
            got.append(rates(clean[year].loc[fit].quantile(0.95), year, read))
        out["other_countries"].append({"year": year} | mean_rates(got))
    limit = history(tables, set()).quantile(0.95)
    out["earlier_years_limits"] = limit.to_dict()
    for year in READ:
        out["earlier_years"].append({"year": year} | rates(limit, year, names))
    limits = [
        history(tables, set(rng.choice(names, len(names) // 10, replace=False))).quantile(0.95)
        for _ in range(20)
    ]
    for year in READ:
        got = [rates(value, year, names) for value in limits]
        out["earlier_years_contaminated"].append({"year": year} | mean_rates(got))
    return out


def per_year_changes(tables: dict, year: int, factor: float) -> pd.Series:
    return pd.Series(
        {
            n: per_year(injected(t, "components", [year], factor), p, year)["change"]
            for n, (t, p) in tables.items()
        }
    )


def mean_rates(got: list[dict]) -> dict:
    return {
        key: pd.DataFrame([g[key] for g in got]).mean().to_dict()
        for key in ("false_alerts", "detected")
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("files", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)

    def archive(name: str) -> pd.DataFrame:
        return read(args.files / f"{name}.zip")

    corrected = archive("WDI_excel_2016_08")
    out: dict = {"accounts_by_faulty_archive": {}}
    for faulty, previous in (("2016_07", "2016_06"), ("2016_06", "2016_04")):
        if not (args.files / f"WDI_excel_{previous}.zip").exists():
            continue
        out["accounts_by_faulty_archive"][faulty] = accounts(
            archive(f"WDI_excel_{faulty}"), corrected, archive(f"WDI_excel_{previous}")
        )
    out["losses_by_faulty_archive"] = {
        v: losses(archive(f"WDIandGDF_excel_{v}"), archive("WDIandGDF_excel_2012_04"))
        for v in ("2011_12", "2011_09")
    }
    out["controlled"] = controlled(corrected, archive("WDI_excel_2016_06"))
    out["coverage"] = coverage(corrected, archive("WDI_excel_2016_06"))
    out["calibration"] = calibration(corrected, archive("WDI_excel_2016_06"))
    out["files"] = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(args.files.glob("*.zip"))
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=1, default=lambda v: np.asarray(v).item()) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
