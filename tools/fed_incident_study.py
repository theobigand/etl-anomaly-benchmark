"""Federal Reserve processing incidents read as issued from ALFRED (#521).

Protocol: docs/roadmap/FED_INCIDENTS_PROTOCOL_2026-12-29.md.

    python -m tools.fed_incident_study --files DIR --out FILE
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import json
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

URL = "https://alfred.stlouisfed.org/graph/alfredgraph.csv?id={}&vintage_date={}"
HISTORY = 250
AT_LEAST = 30

# Exchange rates of the H.10 release; True where the quote is US dollars per unit of the currency.
DAILY = {
    f"DEX{c}": c.startswith("US")
    for c in (  # noqa: SIM905
        "USEU USAL USNZ USUK JPUS CAUS CHUS SZUS MXUS KOUS INUS BZUS SDUS NOUS DNUS HKUS SIUS "
        "SFUS THUS TAUS SLUS MAUS VZUS"
    ).split()
}
MONTHLY = {"EX" + name[3:]: usd for name, usd in DAILY.items()}
INDEXES = ["DTWEXBGS", "DTWEXAFEGS", "DTWEXEMEGS"]
MONTHLY_INDEXES = ["TWEXBGSMTH", "TWEXAFEGSMTH", "TWEXEMEGSMTH"]
GOODS = ["DTWEXB", "DTWEXM", "DTWEXO"]


def case(key, faulty, corrected, series, first=None, last=None, kind="", controls=(), merge=None):
    return {
        "key": key,
        "faulty": faulty,
        "corrected": corrected,
        "series": list(series),
        "first": first,
        "last": last,
        "kind": kind,
        "controls": list(controls),
        "merge": merge or key,
    }


CASES = [
    case("bond_rates_2016", "2016-07-11", "2016-07-25", ["WSLB20"], "2016-06-09", "2016-07-07",
         controls=["WAAA", "WBAA"]),
    case("rates_3_aug_2026", "2026-08-10", "2026-08-17", [*DAILY, *INDEXES], "2026-08-03",
         "2026-08-03", "exchange"),
    case("monthly_july_2024", "2024-08-01", "2024-08-08", [*MONTHLY, *MONTHLY_INDEXES],
         "2024-07-01", "2024-07-01", "exchange", merge="monthly_exchange"),
    case("monthly_november_2026", "2026-12-01", "2026-12-15", [*MONTHLY, *MONTHLY_INDEXES],
         "2026-11-01", "2026-11-01", "exchange", merge="monthly_exchange"),
    case("indexes_october_2024", "2024-10-01", "2024-10-07", INDEXES, kind="exchange",
         merge="index_history"),
    case("indexes_january_2025", "2025-01-06", "2025-01-10", INDEXES, kind="exchange",
         merge="index_history"),
    case("indexes_may_2026", "2026-05-04", "2026-05-12", INDEXES, kind="exchange",
         merge="index_history"),
    case("indexes_january_2020", "2020-01-27", "2020-02-03", ["DTWEXBGS", "DTWEXEMEGS"],
         "2020-01-02", "2020-01-17", "exchange"),
    case("goods_indexes_2019", "2019-02-25", "2019-03-04", GOODS, "2019-02-15", "2019-02-21",
         "exchange"),
    case("nominal_indexes_april_2012", "2012-04-09", "2012-04-11", GOODS, kind="exchange",
         merge="indexes_2012"),
    case("real_indexes_august_2012", "2012-08-01", "2012-08-06",
         ["TWEXBPA", "TWEXOPA", "TWEXBMTH", "TWEXOMTH"], merge="indexes_2012"),
    case("bolivar_january_2019", "2019-01-02", "2019-01-10", ["EXVZUS"], "2018-12-01",
         "2018-12-01"),
    case("prime_march_2020", "2020-03-17", "2020-03-23", ["DPRIME"], "2020-03-16", "2020-03-16",
         merge="prime"),
    case("prime_june_2022", "2022-06-28", "2022-07-05", ["DPRIME"], "2022-06-27", "2022-06-27",
         merge="prime"),
    case("production_may_2006", "2006-05-16", "2006-05-17",
         ["IPB50001N", "IPG3121N", "IPGMFN"], "2006-01-01", "2006-04-01",
         controls=["INDPRO", "IPMAN"]),
    case("assemblies_may_2016", "2016-05-17", "2016-05-24",
         ["MVATOTASSS", "MVAAUTOASSS", "MVATRUCKSASSS"], "2015-01-01", "2016-04-01"),
    case("assemblies_june_2024", "2024-07-17", "2024-07-24",
         ["MVATOTASSS", "MVAAUTOASSS", "MVATRUCKSASSS"], "2024-06-01", "2024-06-01"),
    case("car_loan_rate_2008", "2008-01-08", "2008-01-15", ["TERMCBAUTO48NS"], "2007-11-01",
         "2007-11-01"),
    case("accounts_march_2007", "2007-03-08", "2007-03-12", ["FGSDODNS", "TCMDO"], "1970-01-01"),
    case("accounts_june_2016", "2016-06-09", "2016-09-16",
         ["BOGZ1FL653061110Q", "BOGZ1FL653061703Q"], "2010-01-01", "2016-01-01"),
    case("accounts_house_prices_2021", "2021-03-11", "2021-04-02",
         ["TNWBSHNO", "BOGZ1FL075035243Q", "HNOREMQ027S"], "2020-10-01", "2020-10-01"),
    case("accounts_memo_2021", "2021-06-10", "2021-09-23",
         ["BOGZ1FL103164106A", "BOGZ1FL104104016A", "BOGZ1FL104104006A", "BOGZ1FL114104006A"],
         "2017-01-01", "2020-01-01"),
    case("accounts_money_funds_2023", "2023-12-07", "2024-01-05",
         ["BOGZ1FL633061110Q", "BOGZ1FL633061120Q"]),
]  # fmt: skip


def download(series: str, vintage: str, folder: Path, pause: float = 0.5) -> Path:
    """The series as known on ``vintage``; an empty file records that ALFRED holds nothing."""
    path = folder / f"{series}_{vintage}.csv"
    if path.exists():
        return path
    for attempt in range(4):
        time.sleep(pause * (1 + 20 * attempt))
        try:
            with urllib.request.urlopen(URL.format(series, vintage), timeout=90) as answer:
                body = answer.read()
            break
        except urllib.error.HTTPError as error:
            if error.code in (400, 404):
                body = b""
                break
        except OSError:
            pass
    else:
        raise RuntimeError(f"no answer for {series} {vintage}")
    path.write_bytes(body if body.startswith(b"observation_date") else b"")
    return path


def parse(body: bytes) -> pd.Series:
    if not body:
        return pd.Series(dtype=float)
    table = pd.read_csv(io.BytesIO(body), index_col=0, parse_dates=True, na_values=".")
    return table.iloc[:, 0].astype(float).dropna()


def differs(a: pd.Series, b: pd.Series) -> pd.Series:
    """Common dates whose values differ by more than 0.1%."""
    a, b = a.align(b, join="inner")
    return (a - b).abs() > 0.001 * b.abs()


def change(values: pd.Series) -> pd.Series:
    if (values > 0).all():
        return np.log(values).diff().abs()
    return values.diff().abs()


def runs(values: pd.Series) -> pd.Series:
    """Length of the run of identical values ending at each observation."""
    return values.groupby(values.ne(values.shift()).cumsum()).cumcount() + 1


def across(table: pd.DataFrame, usd: dict[str, bool]) -> pd.DataFrame:
    """Index log change minus the mean log change of the currencies, as dollar strength."""
    moves = pd.DataFrame(
        {c: np.log(table[c]).diff() * (-1 if usd[c] else 1) for c in table.columns if c in usd}
    )
    mean = moves.mean(axis=1).where(moves.count(axis=1) >= 10)
    return pd.DataFrame(
        {c: (np.log(table[c]).diff() - mean).abs() for c in table.columns if c not in usd}
    )


def flags(statistic: pd.Series, start: pd.Timestamp) -> tuple[pd.Series, pd.Series, float | None]:
    """Flags from the start on, flags on the 250 before the calibration ones, and the cut-off."""
    before = statistic[statistic.index < start].dropna()
    window = before.iloc[-HISTORY:]
    if len(window) < AT_LEAST:
        return statistic.iloc[:0], statistic.iloc[:0], None
    limit = float(window.max())
    earlier = before.iloc[-2 * HISTORY : -len(window)]
    later = statistic[statistic.index >= start]
    return later > limit * (1 + 1e-9), earlier > limit * (1 + 1e-9), limit


def score(flagged: pd.Series, faulty_dates: pd.DatetimeIndex, window: pd.DatetimeIndex) -> dict:
    """Event, state and localisation counts of one series under one check."""
    seen = flagged.reindex(window).fillna(False).astype(bool)
    wrong = window.isin(faulty_dates)
    after = window[(window > faulty_dates.max())]
    return {
        "faulty_cells": int(wrong.sum()),
        "faulty_flagged": int((seen & wrong).sum()),
        "flagged": int(seen.sum()),
        "onset_flagged": bool(seen.get(faulty_dates.min(), False)),
        "recovery_flagged": bool(seen.get(after[0], False)) if len(after) else None,
    }


def evaluate(item: dict, read) -> dict:
    """One candidate: recoverability, primary cells and the registered checks."""
    faulty = {s: read(s, item["faulty"]) for s in item["series"]}
    correct = {s: read(s, item["corrected"]) for s in item["series"]}
    first = pd.Timestamp(item["first"] or "1900-01-01")
    last = pd.Timestamp(item["last"] or "2100-01-01")
    wrong = {}
    for s in item["series"]:
        d = differs(faulty[s], correct[s])
        d = d[d & (d.index >= first) & (d.index <= last)]
        if len(d):
            wrong[s] = d.index
    out = {
        "key": item["key"],
        "merge": item["merge"],
        "series_held": sum(bool(len(faulty[s]) and len(correct[s])) for s in item["series"]),
        "series": len(item["series"]),
        "primary_cells": int(sum(len(v) for v in wrong.values())),
        "series_wrong": sorted(wrong),
    }
    if not wrong:
        return out
    start = min(v.min() for v in wrong.values())
    step = item["faulty"]
    gap = faulty[next(iter(wrong))].index.to_series().diff().median().days
    back = 7 if gap < 20 else 32 if gap < 70 else 100 if gap < 200 else 370
    previous = (dt.date.fromisoformat(step) - dt.timedelta(days=back)).isoformat()
    usd = DAILY | MONTHLY if item["kind"] == "exchange" else {}
    checks: dict[str, list] = {}
    for label, version in (("faulty", faulty), ("corrected", correct)):
        table = pd.DataFrame({s: v for s, v in version.items() if len(v)})
        indexes = across(table, usd) if usd else pd.DataFrame()
        for s, dates in wrong.items():
            values = version[s]
            window = values.index[values.index >= start][: len(dates) + 5]
            statistics = {"jump": change(values), "repeat": runs(values)}
            if s in indexes:
                statistics["across_series"] = indexes[s].reindex(values.index)
            found = {}
            for name, statistic in statistics.items():
                got, background, limit = flags(statistic, start)
                if limit is None:
                    continue
                found[name] = (got, background)
            old = read(s, previous)
            if len(old):
                found["previous_version"] = (differs(values, old), pd.Series(dtype=bool))
            for name, (got, background) in found.items():
                row = score(got, dates, window) | {
                    "series": s,
                    "background_flagged": int(background.sum()),
                    "background_cells": int(len(background)),
                }
                checks.setdefault(f"{name}|{label}", []).append(row)
    out["checks"] = {}
    for key, rows in checks.items():
        frame = pd.DataFrame(rows)
        out["checks"][key] = {
            "series_evaluated": len(frame),
            "faulty_cells": int(frame["faulty_cells"].sum()),
            "faulty_flagged": int(frame["faulty_flagged"].sum()),
            "flagged_in_window": int(frame["flagged"].sum()),
            "series_onset_flagged": int(frame["onset_flagged"].sum()),
            "series_recovery_flagged": int(
                frame["recovery_flagged"].fillna(False).astype(bool).sum()
            ),
            "series_with_a_right_date_after": int(frame["recovery_flagged"].notna().sum()),
            "background_flagged": int(frame["background_flagged"].sum()),
            "background_cells": int(frame["background_cells"].sum()),
        }
    controls = {}
    for s in item["controls"]:
        values = read(s, item["faulty"])
        for name, statistic in (("jump", change(values)), ("repeat", runs(values))):
            got, _, limit = flags(statistic, start)
            if limit is not None:
                span = got[got.index <= max(v.max() for v in wrong.values())]
                controls[f"{s}|{name}"] = [int(span.sum()), int(len(span))]
    out["unnamed_series"] = controls
    return out


def panel(results: list[dict], merged: bool) -> dict:
    cells: dict[str, int] = {}
    for r in results:
        if r["primary_cells"]:
            key = r["merge"] if merged else r["key"]
            cells[key] = cells.get(key, 0) + r["primary_cells"]
    total = sum(cells.values())
    share = max(cells.values()) / total if total else 0.0
    return {
        "incidents": len(cells),
        "primary_cells": total,
        "largest_share": share,
        "passes": len(cells) >= 5 and total >= 30 and share <= 0.6,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("files", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)
    args.files.mkdir(parents=True, exist_ok=True)

    def read(series: str, vintage: str) -> pd.Series:
        return parse(download(series, vintage, args.files).read_bytes())

    wanted = {
        (s, item[v]) for item in CASES for s in item["series"] for v in ("faulty", "corrected")
    }
    # the archive answers in about ten seconds; a few requests at a time is still a light load
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda w: download(*w, args.files), sorted(wanted)))
    results = []
    for item in CASES:
        results.append(evaluate(item, read))
        print(item["key"], results[-1]["series_held"], results[-1]["primary_cells"], flush=True)
    digest = hashlib.sha256()
    for path in sorted(args.files.glob("*.csv")):
        digest.update(path.name.encode() + b"\0" + path.read_bytes())
    out = {
        "cases": results,
        "panel": {"by_notice": panel(results, False), "merged": panel(results, True)},
        "inputs_sha256": digest.hexdigest(),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
