"""Outside references for the Federal Reserve exchange rates of 3 August 2026 (#521).

Protocol: docs/roadmap/INDEPENDENT_REFERENCE_PROTOCOL_2026-12-29.md.

    python -m tools.independent_reference_study --files DIR --h10 DIR --out FILE
"""

from __future__ import annotations

import argparse
import hashlib
import html
import io
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from tools import fed_incident_study as fed

FAULTY, CORRECTED, DAY = "2026-08-10", "2026-08-17", pd.Timestamp("2026-08-03")
WINDOW = 250
# H.10 series to currency code of the references
CODES = dict(
    zip(
        fed.DAILY,
        "EUR AUD NZD GBP JPY CAD CNY CHF MXN KRW INR BRL SEK NOK DKK HKD SGD ZAR THB TWD LKR MYR VES".split(),  # noqa: E501, SIM905
        strict=True,
    )
)
# names of the advanced-economies basket in the Board's weight table
BASKET = {
    "Euro Area": "DEXUSEU",
    "Canada": "DEXCAUS",
    "Japan": "DEXJPUS",
    "United Kingdom": "DEXUSUK",
    "Switzerland": "DEXSZUS",
    "Australia": "DEXUSAL",
    "Sweden": "DEXSDUS",
}


def ecb(path: Path) -> pd.DataFrame:
    """Units of each currency per euro."""
    table = pd.read_csv(path, index_col=0, parse_dates=True, na_values="N/A").sort_index()
    return table.assign(EUR=1.0)[lambda t: t.columns[~t.columns.str.startswith("Unnamed")]]


def boc(path: Path) -> pd.DataFrame:
    """Canadian dollars per unit of each currency."""
    body = path.read_text().split('"OBSERVATIONS"', 1)[1].strip()
    table = pd.read_csv(io.StringIO(body), index_col=0, parse_dates=True)
    table.columns = [c.removeprefix("FX").removesuffix("CAD") for c in table.columns]
    return table.assign(CAD=1.0)


def quoted(per_base: pd.DataFrame, invert: bool) -> pd.DataFrame:
    """A reference in the H.10 quotation. ``invert``: the table gives base per currency."""
    out = {}
    for series, code in CODES.items():
        if code not in per_base or "USD" not in per_base:
            continue
        per_dollar = per_base[code] / per_base["USD"]
        if invert:
            per_dollar = 1 / per_dollar
        out[series] = 1 / per_dollar if fed.DAILY[series] else per_dollar
    return pd.DataFrame(out).dropna(axis=1, how="all")


def weights(page: str) -> dict[str, float]:
    """The first year's weight of each basket member, normalised over the basket."""
    out: dict[str, float] = {}
    text = re.sub(r"(?s)<(script|style).*?</\1>", "", page)
    for row in re.split(r"(?i)</tr>", text):
        cells = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", row)).split())
        match = re.match(r"\*?\s*([A-Za-z ]+?) (\d+\.\d+)", cells)
        if match and match.group(1).strip() in BASKET:
            out.setdefault(BASKET[match.group(1).strip()], float(match.group(2)))
    if len(out) != len(BASKET):
        raise ValueError(f"basket weights not all found: {sorted(out)}")
    total = sum(out.values())
    return {k: v / total for k, v in out.items()}


def limits(score: pd.Series) -> dict | None:
    """Both tolerances, and the dates the background rate is read on."""
    before = score[score.index < DAY].dropna()
    window = before.iloc[-WINDOW:]
    if len(window) < WINDOW:
        return None
    return {
        "largest": (float(window.max()), before.iloc[-2 * WINDOW : -WINDOW]),
        "q99": (float(window.quantile(0.99)), before.iloc[-2 * WINDOW : -WINDOW]),
    }


def evaluate(scores: dict[str, pd.Series], corrected: dict[str, pd.Series], wrong: set) -> dict:
    """Flags at both tolerances over currencies (or an index) with their scores."""
    out: dict = {}
    for point in ("largest", "q99"):
        row = {
            "affected_with_reference": 0,
            "affected_flagged": [],
            "affected_missed": [],
            "unaffected_cells": 0,
            "unaffected_flagged": 0,
            "corrected_cells": 0,
            "corrected_flagged": 0,
            "background_cells": 0,
            "background_flagged": 0,
            "tolerance": {},
        }
        for series, score in scores.items():
            found = limits(score)
            if found is None or DAY not in score.index:
                continue
            limit, background = found[point]
            row["tolerance"][series] = limit
            on_day = bool(score[DAY] > limit)
            if series in wrong:
                row["affected_with_reference"] += 1
                row["affected_flagged" if on_day else "affected_missed"].append(series)
            else:
                row["unaffected_cells"] += 1
                row["unaffected_flagged"] += on_day
            later = score[score.index > DAY].dropna()
            row["unaffected_cells"] += len(later)
            row["unaffected_flagged"] += int((later > limit).sum())
            if DAY in corrected[series].index:
                row["corrected_cells"] += 1
                row["corrected_flagged"] += bool(corrected[series][DAY] > limit)
            row["background_cells"] += len(background)
            row["background_flagged"] += int((background > limit).sum())
        out[point] = row
    return out


def study(
    h10_faulty: pd.DataFrame, h10_right: pd.DataFrame, reference: pd.DataFrame, basket
) -> dict:
    wrong = {
        s
        for s in h10_faulty
        if abs(h10_faulty[s].get(DAY, np.nan) / h10_right[s].get(DAY, np.nan) - 1) > 0.001
    }
    currencies = [s for s in reference if s in h10_faulty]

    def rates(h10: pd.DataFrame) -> dict:
        return {
            s: np.log(h10[s] / reference[s].reindex(h10.index)).abs().dropna() for s in currencies
        }

    def index(h10: pd.DataFrame) -> dict:
        both = h10[["DTWEXAFEGS", *basket]].join(reference[list(basket)], rsuffix="_ref").dropna()
        moved = sum(
            w * (-1 if fed.DAILY[s] else 1) * np.log(both[s + "_ref"]).diff()
            for s, w in basket.items()
        )
        return {"DTWEXAFEGS": (np.log(both["DTWEXAFEGS"]).diff() - moved).abs().dropna()}

    out = {
        "affected_currencies": sorted(wrong & set(fed.DAILY)),
        "without_reference": sorted((wrong & set(fed.DAILY)) - set(currencies)),
        "currencies": evaluate(rates(h10_faulty), rates(h10_right), wrong),
    }
    if set(basket) <= set(currencies):
        out["advanced_index"] = evaluate(index(h10_faulty), index(h10_right), wrong)
    out["score_on_day"] = {
        s: [float(v.get(DAY, np.nan)), float(rates(h10_right)[s].get(DAY, np.nan))]
        for s, v in rates(h10_faulty).items()
    }
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("files", "h10", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)

    def release(vintage: str) -> pd.DataFrame:
        return pd.DataFrame(
            {
                s: fed.parse((args.h10 / f"{s}_{vintage}.csv").read_bytes())
                for s in [*fed.DAILY, "DTWEXAFEGS"]
            }
        )

    faulty, right = release(FAULTY), release(CORRECTED)
    basket = weights((args.files / "weights.html").read_text(errors="replace"))
    sources = {
        "european_central_bank": quoted(ecb(args.files / "eurofxref-hist.csv"), invert=False),
        "bank_of_canada": quoted(boc(args.files / "boc.csv"), invert=True),
    }
    out = {name: study(faulty, right, table, basket) for name, table in sources.items()}
    out["weights"] = basket
    out["files"] = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(args.files.iterdir())
        if p.is_file()
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
