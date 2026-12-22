# Third incident round, 2026-12-22

23 records (I24 to I46) from six organisations: Wikimedia (7), the US Federal Audit Clearinghouse (11), the UK Office for National Statistics (3), Cloudflare and LootLocker. Records: `records_round3.json`; search log: `round3_search_log.md`; codes: `coding_E.json`, `coding_F.json`; agreement: `agreement_round3.json`.

Read and coded by model instances: pages through a fetch tool that returns summaries; two coders each coding alone under `coding_rule_v2.md`. No human review is claimed.

## Agreement

Exact leaf agreement 19 of 23 (0.83), Cohen's kappa 0.80; family agreement 0.87; full agreement on whether the failure was silent. The four disagreements stay open and are not resolved by a third pass: I25 and I46 (late data or missing load), I35 (wrong value or misaligned field), I44 (seasonal or wrong value).

These figures are higher than the second round (0.65, kappa 0.58). The records are not independent: eleven entries come from one producer's data-concern pages and describe one migration several times, so the agreement is optimistic and the counts below are not rates.

## Leaves with agreed records

| Leaf | Agreed records | Organisations |
|---|---:|---:|
| B1 Partial load | 5 | 3 |
| B2 Distribution shift of a batch | 1 | 1 |
| D11 Near-duplicate records | 2 | 1 |
| D2 Shifted values | 1 | 1 |
| D3 Duplicated records | 3 | 3 |
| D5 Silent value corruption | 4 | 3 |
| M1 Cross-field invariant violation | 1 | 1 |
| S1 Broken reference | 2 | 1 |

## What each record can support

| Category | Records |
|---|---|
| Documented incident with accessible evaluation data containing the symptom | **none verified** |
| Documented incident, data public or partly public but the symptom not verified in it | Wikimedia pageview losses and bot traffic; FAC downloads (the download itself did not succeed); ONS series |
| Documented incident without accessible data | the remaining records |
| Incident-inspired injected scenario | none created in this round |

No detection performance is claimed from any of these records. The incident-supported tier of the coverage report stays zero: it requires an evaluation on incident data.

## Codes per record

| Id | Organisation | Coder E | Coder F | Public data, as checked |
|---|---|---|---|---|
| I24 | Wikimedia Foundation | B1 | B1 | Hourly files are listed at https://dumps |
| I25 | Wikimedia Foundation | T4 | B1 | Hourly files listed at https://dumps |
| I26 | Wikimedia Foundation | B2 | B2 | Pageview dumps are public; whether pre-correction values survive anywhere public was not c |
| I27 | Wikimedia Foundation | D3 | D3 | Affected snapshot no longer available: https://dumps |
| I28 | Wikimedia Foundation | B1 | B1 | Derived dumps are public; affected hours and pre/post-backfill versions not identified or  |
| I29 | Wikimedia Foundation | B1 | B1 | none stated; no public download looked for beyond the report |
| I30 | US Federal Audit Clearinghouse | D3 | D3 | Current CSVs are linked at https://www |
| I31 | US Federal Audit Clearinghouse | D11 | D11 | The curation log links per-year and roll-up chain CSVs under https://www |
| I32 | US Federal Audit Clearinghouse | D2 | D2 | historic and current CSVs linked (see note) |
| I33 | US Federal Audit Clearinghouse | D5 | D5 | CSVs linked (see note) |
| I34 | US Federal Audit Clearinghouse | D5 | D5 | CSVs linked (see note) |
| I35 | US Federal Audit Clearinghouse | D5 | D10 | CSVs linked (see note) |
| I36 | US Federal Audit Clearinghouse | B1 | B1 | CSVs linked; the records are missing |
| I37 | US Federal Audit Clearinghouse | S1 | S1 | The page lists the affected IDs; report files not checked |
| I38 | US Federal Audit Clearinghouse | S1 | S1 | The page lists the affected DBKEYs; CSVs linked (see note) |
| I39 | US Federal Audit Clearinghouse | D11 | D11 | CSVs linked (see note) |
| I40 | US Federal Audit Clearinghouse | M1 | M1 | CSVs linked (see note) |
| I41 | Cloudflare | D3 | D3 | none stated |
| I42 | UK Office for National Statistics | D5 | D5 | Current CSV/XLSX at https://www |
| I43 | UK Office for National Statistics | B1 | B1 | not checked |
| I44 | UK Office for National Statistics | T5 | D5 | not checked |
| I45 | Wikimedia Foundation | D5 | D5 | not checked |
| I46 | LootLocker | T4 | B1 | none stated |
