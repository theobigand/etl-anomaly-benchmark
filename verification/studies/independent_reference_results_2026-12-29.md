# Outside references for the exchange rates of 3 August 2026 (#521, 2026-12-29)

Protocol `docs/roadmap/INDEPENDENT_REFERENCE_PROTOCOL_2026-12-29.md`, committed before any reference file was
downloaded. Tool `tools/independent_reference_study.py`; output
`verification/evidence/independent_reference_2026-12-29/report.json`; files in the local store. Retrospective and
exploratory, one incident.

## What could be compared

22 currencies were wrong that day (more than 0.1% from the corrected value), and 3 dollar indexes.

- **European Central Bank:** 19 currencies; none for the Sri Lankan rupee, the Taiwan dollar or the bolivar.
- **Bank of Canada: no comparison at all.** 3 August 2026 was a Canadian holiday and it published no rates. An
  adjacent day was not substituted.

## Result against the European Central Bank

| Tolerance (from the 250 days before) | Wrong rates flagged | Other cells of 3 to 7 August | Corrected release, same day | Background |
|---|---:|---:|---:|---:|
| largest earlier disagreement | 9 of 19 | 0 of 81 | 0 of 20 | 12 of 5,000 |
| 99th percentile | 15 of 19 | 1 of 81 | 0 of 20 | 91 of 5,000 |

- Three quantities differ: **coverage** 19 of 22 wrong currencies (0.86); **recall where a reference exists** 9 and 15 of
  19 (0.47, 0.79); **recall over all wrong currencies** 9 and 15 of 22 (0.41, 0.68).
- The share of flags on wrong cells describes a five-day window chosen around a known fault. It is not a precision that a
  deployed check could expect.
- Inside the Federal Reserve's own publication the jump check flagged 3 of the 25 wrong cells and the index checks
  none. An outside measurement of the same market reaches wrong values that every internal relation accepted.
- Localisation: all 9, and 15 of 16, flags of 3 to 7 August fall on wrong cells. This is state detection of the day,
  currency by currency.
- It is still partial. Where the error was small against the ordinary noon-to-early-afternoon difference (Australian
  dollar, Mexican peso, rupee, real) nothing is flagged at either tolerance. A reference observed at another time has a
  resolution, and errors below it cannot be told from market movement.
- **Advanced-economies index**, recomputed from the reference with the Board's 2026 weights: the wrong value of 3 August
  is flagged, the corrected one is not, background 0 of 250. One further flag in the four following days: the score is a
  daily change, so the day after a wrong value is affected through that value.

## Limits

One incident, one usable source. The reference files are today's downloads, not as issued. The ECB publishes before the
H.10 and documents its own collection; a data vendor shared somewhere upstream cannot be excluded. An agreement does not
prove either value right.

## Other Federal Reserve incidents: no comparable independent public reference found

| Incident | What would be needed | Why not used |
|---|---|---|
| bond rate, 2016 | the same 20-bond municipal index | it is compiled by The Bond Buyer, the Board's own input; no public copy found; other municipal indexes measure something else |
| house-price input, 2021 | the supplier's index | proprietary; other house-price indexes differ in definition |
| memo items, 2021 | the same annual corporate items | no second compilation found |
| bolivar, December 2018 | the same official monthly rate | not published by either reference; several rates coexisted |

For the bond rate the distinction matters: the upstream series would not be independent of an error in the input, but
it would be independent of a processing error made after it. **Independence is relative to the step where the fault
arose.**
