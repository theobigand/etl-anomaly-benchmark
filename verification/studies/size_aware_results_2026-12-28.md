# Size-aware reconciliation where loads are revised (#552, 2026-12-28)

Protocol `docs/roadmap/SIZE_AWARE_RECONCILIATION_PROTOCOL_2026-12-28.md`, committed before any score was computed.
**Retrospective replay with injected faults on producers already seen; exploratory.** Output:
`verification/evidence/size_aware_2026-12-28/over_pairs.csv.gz` (every score, operating point, fault and share, with ranges
and precision at 1% and 10% prevalence).

## Readings

| Registered reading | Result |
|---|---|
| R1: the primary score (share of records larger than the 99th percentile of earlier disagreements) finds a 10% change on 1% of records in half of loads at a false-alert rate of at most 0.10, on workforce and on Johns Hopkins | **not met**: recall 0.00 on both (false alerts 0.00) |
| R2: at the matched 5% point it beats the count score by 0.2 | **not met** (0.00 against 0.05 and 0.24) |

**Why the primary score is blind: a fault in its specification.** A missing or added record counts as size 1, the
largest a change of value can reach without a change of sign. On workforce data and Johns Hopkins more than 1% of
disagreeing records are of that kind, so the 99th percentile is 1 and nothing can exceed it (checked after the run).
This result says nothing about a percentile taken over changed values only. As registered, no further setting was tried.

## Secondary scores (deployable 5% cutoff; recall / false alerts)

| Fault | Share | Score | Workforce | Johns Hopkins |
|---|---:|---|---:|---:|
| records missing | 1% | count (existing) | 0.25 / 0.23 | 0.18 / 0.17 |
| | | key only | 0.88 / 0.03 | 0.22 / 0.00 |
| | | group totals | 0.94 / 0.05 | 0.04 / 0.01 |
| values x 1.1 | 1% | count | 0.24 / 0.23 | 0.19 / 0.17 |
| | | group totals | 0.34 / 0.05 | 0.05 / 0.01 |
| values x 1.1 | 5% | group totals | 0.77 / 0.05 | 0.06 / 0.01 |
| values x 2 | 1% | group totals | 0.82 / 0.05 | 0.11 / 0.01 |
| values x 1.002 or 1.01 | 5% | group totals | 0.05 to 0.26 / 0.05 | 0.01 / 0.01 |

* **No per-record size summary** (sum, maximum, median, 95th percentile) finds a 1% change of 10% on either producer
  at the deployable point, above its false-alert rate by more than a few points.
* **The useful checks there are not size-aware per record.** Key comparison finds lost records and totals find large
  changes; neither is new. Workforce, lost records, 1%: recall over states 0.81 to 1.00 for totals, false alerts 0.01 to
  0.15, precision 0.15 at 1% faulty loads and 0.66 at 10%.
* **Johns Hopkins** stays out of reach of a deployable cutoff. Matched to the judged loads (not deployable) totals reach
  0.61 for lost records and 0.26 for a 10% change, and key comparison 1.00 for lost records: the earlier releases are a
  poor calibration set for the later ones.
* **Where revisions are rare** (PUDL, provinces) strict comparison remains simplest: recall 1.00 at false alerts 0.07
  or less.
* Group totals here take the largest over all summable measures, unlike the earlier single-column aggregate; on PUDL
  generation their 5% cutoff overshoots (0.18).

**Answer to the question:** on these data, reading the size of each record's disagreement did not help. Comparing at a
coarser unit, or on keys alone, helps for some faults on one producer. The question is closed.

**Limits.** One evaluated pair per workforce state, so nothing about stability over time. Faults are injected. Additional
and repeated records are indistinguishable to these scores and reported once. Categorical attributes were not evaluated:
the retained inputs compare numeric measures only.

## Amendment, 2026-12-29: the secondary maximum and 95th percentile were saturated too

The size-1 ceiling given to missing and added records affects every size summary, not only the primary. On clean
loads the maximum equals 1 in all workforce loads and 44% of Johns Hopkins loads, the 95th percentile in 81% and 15%.
Their recall of 0.00 is therefore a property of the specification, **not** evidence that change sizes carry no
information. The sentence above that no per-record summary finds these faults stands for the sum and median only, and
the closing answer is narrowed accordingly. The follow-up registered on 2026-12-29, without absent records or a
ceiling, is in `value_size_results_2026-12-29.md`: moderate changes are still missed; zeroed values are found. Original
text and outputs are unchanged.
