"""Eligible notices of datasets not read before, decided from notice texts alone.

Protocol: docs/roadmap/SEMANTIC_CONSTRAINTS_UNSEEN_PROTOCOL_2026-12-30.md.

    python -m tools.unseen_constraint_cases --files DIR
"""

from __future__ import annotations

import argparse
from pathlib import Path

from tools import ons_incident_study as ons

BOP = "balanceofpayments"
CAPITAL = "capitalstock"
CLAIMANT = "claimantcountandvacanciesdataset"
PRODUCTIVITY = "labourproductivity"
PSF = "publicsectorfinances"
GDP = "secondestimateofgdp"
TRADE = "tradeingoodsmretsallbopeu2013timeseriesspreadsheet"
ULC = "unitlabourcostandunitwagecosttimeseries"

# Years are those the notice names; ``group`` joins one described error seen twice.
CASES = [
    ons.case(BOP, 22),
    ons.case(BOP, 18, 2017, 2018),
    ons.case(CAPITAL, 12),
    ons.case(CLAIMANT, 126),
    ons.case(CLAIMANT, 114, 2013, 2023),
    ons.case(CLAIMANT, 27),
    ons.case(PRODUCTIVITY, 53, 2020, 2020),
    ons.case(PRODUCTIVITY, 34),
    ons.case(PRODUCTIVITY, 33),
    ons.case(PRODUCTIVITY, 12),
    ons.case(PRODUCTIVITY, 6),
    ons.case(PRODUCTIVITY, 5, group=f"{PRODUCTIVITY}_v6"),
    ons.case(PRODUCTIVITY, 3),
    ons.case(PSF, 81, 2020, 2021),
    ons.case(PSF, 60, 1987, 2019),
    ons.case(PSF, 15, 2015, 2016),
    ons.case(PSF, 14, 2014, 2014, group=f"{PSF}_v15"),
    ons.case(GDP, 24, 2020, 2020),
    ons.case(GDP, 13, 2013, 2016),
    ons.case(TRADE, 147),
    ons.case(TRADE, 109, 2023, 2023),
    ons.case(TRADE, 78, 2020, 2020),
    ons.case(TRADE, 45, 2017, 2018),
    ons.case(TRADE, 42, 2018, 2018),
    ons.case(TRADE, 39, 1998, 2018),
    ons.case(TRADE, 35, 2018, 2018),
    ons.case(TRADE, 13, 1998, 2012),
    ons.case(ULC, 12, 2020, 2026),
    ons.case(ULC, 6, 2020, 2020),
]

# Flagged by the word search and excluded from the notice text.
EXCLUDED = {
    "no cause stated": [
        "averageweeklyearnings v100 v102 (also read with labour market statistics)",
        f"{BOP} v15 v6",
        f"{PRODUCTIVITY} v50",
        "unit labour cost v27",
        "publicsectoremploymenttimeseriesdataset v29",
        f"{PSF} v119 v55",
        f"{TRADE} v96 v27 v18",
    ],
    "publication tables only, not the time series": [f"{CLAIMANT} v35", f"{TRADE} v93"],
    "availability or removal, no wrong value": [
        f"{PRODUCTIVITY} v49 v35",
        f"{GDP} v37 v3",
    ],
    "same described error already read": [f"{CLAIMANT} v121 v82", f"{GDP} v50"],
}


def fetch(files: Path) -> None:
    found = ons.notices(files / "pages")
    (files / "raw").mkdir(parents=True, exist_ok=True)
    for case in CASES:
        for version, url in ons.urls(case, found).items():
            data = ons.download(url, files / "raw" / f"{case['dataset']}_v{version}.csv")
            print(case["dataset"], version, len(data), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--files", type=Path, required=True)
    fetch(parser.parse_args().files)
