"""Processing corrections at the Office for National Statistics, read as superseded files (#521).

Protocol: docs/roadmap/ONS_INCIDENTS_PROTOCOL_2026-12-29.md.

    python -m tools.ons_incident_study --files DIR --out FILE
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

BASE = "https://www.ons.gov.uk"
DIFFERS = 0.001
EARLIER_PAIRS = 4
MIN_HISTORY = 20
MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()  # noqa: SIM905


def case(dataset: str, version: int, first: int | None = None, last: int | None = None, group=None):
    """One eligible superseded file; ``group`` names a defect already counted elsewhere."""
    return {
        "key": f"{dataset}_v{version}",
        "dataset": dataset,
        "version": version,
        "first": first,
        "last": last,
        "group": group or f"{dataset}_v{version}",
    }


# Eligible notices, read before any data file was downloaded. Years are those the notice names.
CASES = [
    case("ct", 50, 1985, 1997),
    case("ct", 30, 1985, 1996),
    case("ct", 17, 1985, 1996),
    case("ct", 15, 1948, 1984),
    case("ct", 39, 1985, 1996),
    case("cxnv", 97),
    case("cxnv", 44),
    case("cxnv", 39),
    case("diop", 142, 1996, 1997),
    case("diop", 129, 1948, 1968),
    case("diop", 111, 2024, 2024),
    case("diop", 87),
    case("diop", 83, 2021, 2022),
    case("ios", 124),
    case("ios", 50),
    case("lms", 84),
    case("lms", 128, group="lms_v84"),
    case("lms", 87, group="lms_v84"),
    case("lms", 92, group="lms_v84"),
    case("lms", 88),
    case("lms", 73),
    case("lms", 57, 2019, 2019),
    case("lms", 53),
    case("lms", 51, 2019, 2019),
    case("lms", 44),
    case("mm22", 93, 2022, 2022),
    case("mm23", 43, 2019, 2019),
    case("mm23", 129, 2026, 2026),
    case("qna", 7, 2014, 2014),
    case("qna", 15, 1997, 1997),
    case("qna", 46, 1997, 2022),
    case("ukea", 71, 2024, 2026),
    case("ukea", 67),
    case("ukea", 55, 1987, 1997),
    case("ukea", 47),
    case("ukea", 32, 2016, 2016),
    case("ukea", 29, 1990, 1997),
    case("ukea", 25, 2017, 2018),
    case("ukea", 21, 2017, 2018),
]


def notices(pages: Path) -> dict:
    """(dataset, version) to the file link and notice text of every superseded file."""
    out = {}
    for page in sorted(pages.glob("*.html")):
        body = re.search(r"(?s)<tbody>.*?</tbody>", page.read_text(errors="replace"))
        for row in re.split(r"</tr>", body.group(0) if body else ""):
            link = re.search(r'href="(/file\?uri=[^"]+?/previous/v(\d+)/[^"/]+\.csv)"', row)
            if link:
                text = " ".join(re.sub(r"<[^>]+>", " ", row).split()).split("structured text")[-1]
                out[page.stem, int(link.group(2))] = (link.group(1), text)
    return out


def download(url: str, path: Path) -> bytes:
    """Fetch once, politely; the producer limits request rates."""
    if not path.exists():
        request = urllib.request.Request(url, headers={"User-Agent": "research-script"})
        for wait in (30, 90, 300, 0):
            try:
                with urllib.request.urlopen(request, timeout=300) as response:
                    data = response.read()
                break
            except urllib.error.HTTPError as error:
                if error.code == 404:
                    data = b""
                    break
                if not wait:
                    raise
                time.sleep(wait)
        path.with_suffix(".part").write_bytes(data)
        path.with_suffix(".part").rename(path)
        time.sleep(8)
    return path.read_bytes()


def urls(case_: dict, found: dict) -> dict[int, str]:
    """Version number to URL: four pairs before the faulty file, it, and the next one."""
    link, _ = found[case_["dataset"], case_["version"]]
    latest = max(v for d, v in found if d == case_["dataset"])
    out = {}
    for version in range(case_["version"] - EARLIER_PAIRS - 1, case_["version"] + 2):
        if (case_["dataset"], version) in found:
            out[version] = BASE + found[case_["dataset"], version][0]
        elif version == latest + 1:  # the current file
            out[version] = BASE + re.sub(r"/previous/v\d+", "", link)
    return out


def parse(data: bytes) -> pd.DataFrame:
    """Periods (annual, quarterly, monthly labels) by series identifier."""
    rows = list(csv.reader(io.StringIO(data.decode("utf-8", errors="replace"))))
    header = next((r for r in rows if r and r[0] == "CDID"), None)
    if header is None:
        return pd.DataFrame()
    body = [r for r in rows if r and re.fullmatch(r"\d{4}( Q[1-4]| [A-Z]{3})?", r[0])]
    table = pd.DataFrame(
        [r[1 : len(header)] for r in body], index=[r[0] for r in body], columns=header[1:]
    )
    table = table.loc[:, ~table.columns.duplicated()]
    return table.apply(pd.to_numeric, errors="coerce")


def years(index: pd.Index) -> np.ndarray:
    return index.str[:4].astype(int).to_numpy()


def frequency(index: pd.Index) -> np.ndarray:
    return np.array(["A" if len(p) == 4 else "Q" if p[5] == "Q" else "M" for p in index])


def ordered(table: pd.DataFrame) -> pd.DataFrame:
    """Rows in time order within a frequency."""
    key = [
        (p[:4], p[5:] and (p[5:] if p[5] == "Q" else f"{MONTHS.index(p[5:]):02d}"))
        for p in table.index
    ]
    return table.iloc[sorted(range(len(key)), key=key.__getitem__)]


def change(new: pd.DataFrame, old: pd.DataFrame) -> pd.DataFrame:
    """Relative change of the cells both files hold; NaN elsewhere and where the old one is zero."""
    old = old.reindex(index=new.index, columns=new.columns)
    return (new - old).abs() / old.abs().where(old != 0)


def steps(table: pd.DataFrame) -> pd.DataFrame:
    """Relative change from the previous period of the same frequency."""
    parts = []
    for freq in "AQM":
        part = ordered(table[frequency(table.index) == freq])
        parts.append(change(part, part.shift()))
    return pd.concat(parts).reindex(table.index)


def quarters_against_annual(table: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(year by series) relative discrepancy of the annual value from the sum and the mean."""
    annual = table[frequency(table.index) == "A"]
    annual.index = years(annual.index)
    quarterly = table[frequency(table.index) == "Q"]
    groups = quarterly.groupby(years(quarterly.index))
    complete = groups.count() == 4
    out = []
    for whole in (groups.sum(), groups.mean()):
        whole = whole.where(complete).reindex(annual.index)
        out.append((annual - whole).abs() / annual.abs().where(annual != 0))
    return out[0], out[1]


def relation(before: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Per series, sum or mean in the earlier file, and the largest discrepancy there."""
    total, mean = quarters_against_annual(before)
    kinds, limits = {}, {}
    for name in before.columns:
        for kind, table in (("sum", total), ("mean", mean)):
            values = table[name].dropna()
            if len(values) >= 5 and (values <= 0.005).mean() >= 0.95:
                kinds[name], limits[name] = kind, values.max()
                break
    return pd.Series(kinds, dtype=object), pd.Series(limits, dtype=float)


def labels(case_: dict, text: str, faulty: pd.DataFrame, right: pd.DataFrame) -> tuple:
    """The registered scope and primary cells of one superseded file."""
    in_period = np.ones(len(faulty), dtype=bool)
    if case_["first"]:
        in_period = (years(faulty.index) >= case_["first"]) & (years(faulty.index) <= case_["last"])
    moved = change(faulty, right) > DIFFERS
    named = [c for c in faulty.columns if re.search(rf"\b{re.escape(c)}\b", text)]
    changed = [c for c in faulty.columns if moved.loc[in_period, c].any()]
    scope = [c for c in changed if c in named] or changed
    wrong = pd.DataFrame(False, index=faulty.index, columns=faulty.columns)
    wrong.loc[in_period, scope] = moved.loc[in_period, scope]
    return in_period, moved, named, changed, scope, wrong


def evaluate(case_: dict, text: str, files: dict[int, pd.DataFrame]) -> dict:
    version = case_["version"]
    faulty, right = files[version], files.get(version + 1, pd.DataFrame())
    before = [files[v] for v in sorted(files) if v < version and len(files[v])]
    out = {**case_, "notice": text[:2000], "held": bool(len(faulty) and len(right) and before)}
    if not out["held"]:
        return out
    in_period, moved, named, changed, scope, wrong = labels(case_, text, faulty, right)
    cells = int(wrong.to_numpy().sum())
    untouched = [c for c in faulty.columns if not moved[c].any()]
    out |= {
        "named_series": len(named),
        "series_in_scope": len(scope),
        "scope_from_notice": bool([c for c in changed if c in named]),
        "primary_cells": cells,
        "checks": {},
    }
    if not cells:
        return out

    def score(flag_faulty: pd.DataFrame, flag_right: pd.DataFrame, evaluable: pd.DataFrame):
        unchanged = pd.DataFrame(False, index=faulty.index, columns=faulty.columns)
        unchanged.loc[in_period, scope] = True
        unchanged &= ~wrong
        return {
            "wrong_evaluable": int((wrong & evaluable).to_numpy().sum()),
            "wrong_flagged": int((wrong & flag_faulty).to_numpy().sum()),
            "corrected_flagged": int((wrong & flag_right).to_numpy().sum()),
            "unchanged_evaluable": int((unchanged & evaluable).to_numpy().sum()),
            "unchanged_flagged": int((unchanged & flag_faulty).to_numpy().sum()),
            "untouched_evaluable": int(evaluable[untouched].to_numpy().sum()),
            "untouched_flagged": int(flag_faulty[untouched].to_numpy().sum()),
        }

    # previous release
    previous = before[-1]
    # A reading added after the results: wrong cells that only repeat the release before.
    same = change(faulty, previous) == 0
    out["wrong_as_before"] = int((wrong & same).to_numpy().sum())
    out["wrong_held_before"] = int(
        (wrong & previous.reindex(index=faulty.index, columns=faulty.columns).notna())
        .to_numpy()
        .sum()
    )
    earlier = [change(b, a).max() for a, b in zip(before[:-1], before[1:], strict=True)]
    if earlier:
        limit = pd.concat(earlier, axis=1).max(axis=1).reindex(faulty.columns)
        moved_now = change(faulty, previous)
        corrected = change(right, previous).reindex(faulty.index)[faulty.columns]
        out["checks"]["previous_release"] = score(
            moved_now.gt(limit), corrected.gt(limit), moved_now.notna() & limit.notna()
        )
    # jump
    history = faulty[
        (years(faulty.index) < years(faulty.index[in_period]).min())
        if case_["first"]
        else np.zeros(len(faulty), dtype=bool)
    ]
    if not case_["first"]:
        first_wrong = years(faulty.index[wrong.any(axis=1)]).min()
        history = faulty[years(faulty.index) < first_wrong]
    past = steps(history) if len(history) else pd.DataFrame(columns=faulty.columns)
    limit = past.max().where(past.count() >= MIN_HISTORY).reindex(faulty.columns)
    now = steps(faulty)
    corrected = steps(right.reindex(index=faulty.index, columns=faulty.columns))
    out["checks"]["jump"] = score(now.gt(limit), corrected.gt(limit), now.notna() & limit.notna())
    # annual against quarters, one unit per series and year
    kinds, limit = relation(previous)
    names = [c for c in kinds.index if c in faulty.columns]
    if names:

        def discrepancy(table: pd.DataFrame) -> pd.DataFrame:
            total, mean = quarters_against_annual(table.reindex(columns=names))
            return pd.DataFrame({n: (total if kinds[n] == "sum" else mean)[n] for n in names})

        now, then = discrepancy(faulty), discrepancy(right)
        wrong_year = (
            wrong[names].groupby(years(faulty.index)).any().reindex(now.index, fill_value=False)
        )
        flag = now.gt(limit[names])
        # Which side of the relation the fault reached; a reading added after the results.
        annual = wrong[names][frequency(faulty.index) == "A"]
        annual.index = years(annual.index)
        quarterly = wrong[names][frequency(faulty.index) == "Q"]
        quarterly = quarterly.groupby(years(quarterly.index)).any()
        sides = {
            side: table.reindex(now.index, fill_value=False).astype(bool)
            for side, table in (("annual", annual), ("quarters", quarterly))
        }
        out["sides"] = {
            key: [int((mask & flag).to_numpy().sum()), int((mask & now.notna()).to_numpy().sum())]
            for key, mask in (
                ("annual_only", sides["annual"] & ~sides["quarters"]),
                ("quarters_only", sides["quarters"] & ~sides["annual"]),
                ("both", sides["annual"] & sides["quarters"]),
            )
        }
        out["checks"]["annual_against_quarters"] = {
            "wrong_evaluable": int((wrong_year & now.notna()).to_numpy().sum()),
            "wrong_flagged": int((wrong_year & flag).to_numpy().sum()),
            "corrected_flagged": int(
                (wrong_year & then.reindex(now.index).gt(limit[names])).to_numpy().sum()
            ),
            "unchanged_evaluable": int((~wrong_year & now.notna()).to_numpy().sum()),
            "unchanged_flagged": int((~wrong_year & flag).to_numpy().sum()),
        }
    return out


def panel(cases: list[dict], key: str) -> dict:
    cells: dict[str, int] = {}
    for c in cases:
        if c.get("primary_cells"):
            cells[c[key]] = cells.get(c[key], 0) + c["primary_cells"]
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
    parser.add_argument("--files", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    found = notices(args.files / "pages")
    raw = args.files / "raw"
    raw.mkdir(exist_ok=True)
    results, hashes = [], {}
    for item in CASES:
        files = {}
        for version, url in urls(item, found).items():
            name = f"{item['dataset']}_v{version}.csv"
            data = download(url, raw / name)
            hashes[name] = hashlib.sha256(data).hexdigest()
            files[version] = parse(data)
        text = found[item["dataset"], item["version"]][1]
        files.setdefault(item["version"], pd.DataFrame())
        results.append(evaluate(item, text, files))
        done = results[-1]
        print(done["key"], done["held"], done.get("primary_cells"), flush=True)
    out = {
        "cases": results,
        "panel": {
            "by_notice": panel(results, "key"),
            "by_defect": panel(results, "group"),
        },
        "files": hashes,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
