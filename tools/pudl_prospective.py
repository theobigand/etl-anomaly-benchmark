"""Record the alerts of the frozen PUDL checks on a release, before its faults are known (#521).

Protocol: docs/roadmap/PUDL_PROSPECTIVE_RECORD_2026-12-27.md.

    python -m tools.pudl_prospective --cache DIR --raw DIR --out alerts.csv
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from tools import pudl_eligibility as pl
from tools import pudl_reconciliation as pr

RELEASE, PREVIOUS = "v2026.12.0", "v2026.11.0"


def alerts(cache: Path, raw: Path) -> dict[str, set]:
    found: dict[str, set] = {}
    unit = ["form", "borrower", "year"]
    now, before = (pr.balance_sheets(cache, r, "assets") for r in (RELEASE, PREVIOUS))
    filed: set = set()
    for form in ("rus7", "rus12"):
        source = pr.raw_balance_sheets(raw, form)
        keep = source.iloc[:, 4:].apply(pd.to_numeric, errors="coerce").fillna(0).ne(0).any(axis=1)
        years = pd.to_numeric(source["Year"], errors="coerce")
        filed |= {
            (form, str(b), int(y))
            for b, y in zip(source["RUSBorrowerId"][keep], years[keep], strict=True)
            if y <= pl.LAST_YEAR
        }
    found["balance_release_comparison"] = pr.fewer_rows(now, before, unit)
    found["balance_volume"] = pr.short_of_mode(now, unit)
    found["balance_key_coverage"] = filed - pr.units_of(now, unit)
    found["balance_form_identities"] = pr.broken_identities(now, unit)

    unit, line = (
        ["utility_id_ferc1", "report_year"],
        ["utility_id_ferc1", "report_year", "xbrl_factoid"],
    )
    base, old = (pr.read(cache, r, "out_ferc1__yearly_rate_base") for r in (RELEASE, PREVIOUS))
    source = pd.concat(
        [
            pr.read(cache, RELEASE, f"out_ferc1__yearly_detailed_balance_sheet_{side}")
            for side in ("assets", "liabilities")
        ],
        ignore_index=True,
    )
    source = source[source["in_rate_base"].eq(True) & (source["ending_balance"].fillna(0) != 0)]
    found["rate_base_release_comparison"] = pr.fewer_rows(base, old, unit)
    found["rate_base_volume"] = pr.short_of_mode(base, unit)
    found["rate_base_key_coverage"] = pr.units_of(source, unit) - pr.units_of(base, unit)
    found["rate_base_line_coverage"] = {
        k[:2] for k in pr.units_of(source, line) - pr.units_of(base, line)
    }

    table, old = (pr.read(cache, r, pr.ALLOCATED) for r in (RELEASE, PREVIOUS))
    reported = pr.plant_years(pr.read(cache, RELEASE, pr.REPORTED))
    dated = table.assign(year=pd.to_datetime(table["report_date"]).dt.year)
    found["generation_release_comparison"] = pr.apart(pr.plant_years(table), pr.plant_years(old))
    found["generation_volume"] = pr.short_of_mode(dated, ["plant_id_eia", "year"])
    found["generation_key_coverage"] = set(reported[reported != 0].index) - set(
        pr.plant_years(table).index
    )
    found["generation_conservation"] = pr.apart(pr.plant_years(table), reported)

    owners = pr.read(cache, RELEASE, "out_eia__yearly_generators_by_ownership").reset_index(
        drop=True
    )
    entities = pd.read_parquet(pl.fetch(RELEASE, "core_eia__entity_utilities.parquet", cache))
    wrong = owners[pr.wrong_owner_name(owners, entities)]
    key = ["report_date", "plant_id_eia", "generator_id", "owner_utility_id_eia", "utility_id_eia"]
    found["owner_name"] = set(
        wrong[[c for c in key if c in wrong]].itertuples(index=False, name=None)
    )
    swaps = pr.read(cache, RELEASE, "core_ferc1__yearly_other_regulatory_liabilities_sched278")
    swaps = swaps.reset_index(drop=True)
    wrong = swaps[pr.broken_roll_forward(swaps)]
    key = ["utility_id_ferc1", "report_year", "record_id", "description"]
    found["roll_forward"] = set(
        wrong[[c for c in key if c in wrong]].itertuples(index=False, name=None)
    )
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("cache", "raw", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)
    rows = [
        (check, "|".join(str(v) for v in unit))
        for check, units in alerts(args.cache, args.raw).items()
        for unit in units
    ]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    table = pd.DataFrame(sorted(rows), columns=["check", "unit"])
    table.to_csv(args.out, index=False)
    print(table["check"].value_counts().to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
