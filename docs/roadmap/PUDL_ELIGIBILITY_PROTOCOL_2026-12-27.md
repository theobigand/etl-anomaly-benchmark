# PUDL releases as ground truth: eligibility protocol (#521)

Registered after reading release notes and before reading any data value. The owner approved the design on
2026-12-27. Retrospective and exploratory. No detector is run under this protocol.

## Source

[PUDL](https://github.com/catalyst-cooperative/pudl) (Catalyst Cooperative): an open ETL pipeline over US energy
data, CC BY 4.0, with every versioned release public in an anonymous object store. Its release notes list fixes
to its own processing.

**Seen before this protocol:** the list of releases, the text of the bug-fix notes, the size of one file and
that the files can be fetched. No table was opened.

## Which fixes count as incidents

A fix qualifies when all hold: it states a defect in PUDL's own processing (not a change at the source agency);
its effect is a wrong or missing value or record in a published table; the note names the table and the columns,
or the values are the table's only measures; the release before it and the release with it are both public.
Renames, unit standardisations, metadata and documentation changes do not qualify.

| Incident | Release with the fix (compared with the one before) | Tables and columns |
|---|---|---|
| non-utility property typo | v2026.11.0 | `core_rus7__yearly_balance_sheet_assets`, `core_rus12__yearly_balance_sheet_assets`: balance |
| metering column map 2007-2011 | v2026.11.0 | `core_eia861__yearly_advanced_metering_infrastructure`: `short_form`, `entity_type` |
| checkbox `X` read as null | v2026.11.0 | `core_eia861__yearly_dynamic_pricing`: the four flag columns |
| owner replaced by operator | v2026.9.0 | `out_eia__yearly_generators_by_ownership`: `utility_id_pudl`, `utility_name_eia` |
| record linkage nulled dates and ids | v2026.9.0 | `out_pudl__yearly_assn_eia_ferc1_plant_parts`: `report_date`, `report_year`, `plant_id_pudl`, `utility_id_pudl` |
| state code for plants with no state | v2026.10.0 | `core_eia__entity_plants`: `state_id_fips` |
| cash-flow row metadata override | v2026.10.0 | `core_ferc1__yearly_cash_flows_sched120`: `row_type_xbrl`, `is_within_table_calc`, `balance`, `ferc_account` |
| swapped starting and ending balances | v2025.2.0 | `core_ferc1__yearly_other_regulatory_liabilities_sched278`: the two balances |
| rate-base values dropped | v2025.5.0 | `out_ferc1__yearly_rate_base`: measures |
| annual reporters misidentified | v2026.12.0 | `core_eia923__monthly_boiler_fuel`, `core_eia923__monthly_generation`: measures |
| allocation to retired generators | v2026.4.0 | `out_eia923__monthly_generation_fuel_by_generator_energy_source`: measures |

Fixes that only lose records (the `core_eia923__monthly_generation` duplicate removal, v2025.8.0; the change-log
records, v2026.11.0) are counted as record-level incidents, apart.

Excluded from the notes read: fixes naming no column ("several output columns", the 2024 reliability mappings,
the double counting in plant parts), internal tables, renames and unit changes.

## Marks

- Rows of the two releases are matched on the table's primary key as declared in the release's data package;
  without one, on all columns not named above.
- Only report years up to **2023** are compared, so that new source data do not enter.
- A **marked cell** is a named column of a matched row whose value differs between the two releases (two missing
  values are equal; numbers equal within a relative 1e-9 are equal). The value in the earlier release is the fault.
- A **missing record** is a key present after and absent before.
- **Contamination check:** the share of changed cells in the columns not named, over matched rows. Above 1% the
  incident is reported as contaminated and does not count.

## Evaluability rule

At least **5 clean incidents with 30 or more marked cells each**. Evaluation is then per incident and averaged
over incidents, so no incident can dominate by size. This replaces the share rule of the two earlier producers,
which was written for a pooled count; it is stated here before any count. If the rule passes, a separate detector
protocol is registered before any detector runs.

## Limits stated in advance

The labels come from one producer's account of its own faults. A release differs from the one before in more than
the fix; the contamination check bounds that, and does not remove it. Faults never noticed are not labelled.
