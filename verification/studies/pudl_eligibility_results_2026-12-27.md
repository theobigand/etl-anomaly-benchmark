# Incidents rebuilt from public PUDL releases: evaluable (#521, 2026-12-27)

Protocol `docs/roadmap/PUDL_ELIGIBILITY_PROTOCOL_2026-12-27.md`, registered before any table was opened.
Retrospective and exploratory. Output and file digests:
`verification/evidence/pudl_eligibility_2026-12-27/eligibility.json`. No detector was run.

| Incident | Marked cells | Missing records | Changed share of unnamed columns | Counts |
|---|---:|---:|---:|---|
| allocation to retired generators | 911,855 | 643 | 0 | yes |
| owner replaced by operator | 338,516 | 434 | 0.001% | yes |
| swapped starting and ending balances | 74,988 | 0 | 0 | yes |
| cash-flow row metadata | 25,500 | 0 | 0 | yes |
| metering column map 2007-2011 | 22,608 | 0 | 0 | yes |
| record linkage nulled identifiers | 122 | 788 | 0.3% | yes |
| rate-base values dropped | 12 | 411,358 | 0 | record-level only |
| non-utility property typo | 0 | 9,262 | 0 | record-level only |
| state code for plants with no state | 0 | 42 | 1.1% | no: the column first appears in the release with the fix |
| annual reporters | 0 | 0 | 0 | no change in report years up to 2023 |
| checkbox read as null | 4 | 7 | 0 | no: below 30 |

**Six clean incidents against five required: evaluable.** Two further incidents lose records only.

- One correction was needed after the first run: early releases ship no data package, so the key falls back to
  the unnamed columns, as the protocol already said. Nothing else changed.
- For the swapped balances, the faulty ending balance equals the corrected starting balance, as the release note
  describes.

## What this is and is not

It is the first set of **natural processing faults with cell-level truth** in this project, from public data
alone. It is **one producer** and one domain, the labels rest on the producer's own account of its faults, and
where every measure of a table is named the contamination check says little (the allocation incident). Fixes
for record loss need a record-level protocol of their own. No comparative claim between methods follows from
this count.
