# Sizes of value changes only (#521, follow-up to #552, 2026-12-29)

Protocol `docs/roadmap/VALUE_SIZE_RECONCILIATION_PROTOCOL_2026-12-29.md`, committed before any score of it. **Retrospective
replay, injected faults, producers already seen; exploratory.** Output:
`verification/evidence/value_size_2026-12-29/over_pairs.csv.gz`.

| Registered reading | Result |
|---|---|
| 1. the primary finds a 10% change on 1% of records in half of loads at a false-alert rate of at most 0.10, on workforce and Johns Hopkins (deployable 5%) | **not met**: recall 0.04 and 0.00 |
| 2. matched 5% point: the primary beats the count by 0.2 | **not met**: 0.05 against 0.06 (workforce), 0.01 against 0.24 (Johns Hopkins) |

Primary score at the deployable 5% cutoff, 1% of records changed (recall / false alerts):

| Change | Workforce | Johns Hopkins |
|---|---:|---:|
| x 1.1 | 0.04 / 0.04 | 0.00 / 0.00 |
| x 2 | 0.25 / 0.04 | 0.00 / 0.00 |
| set to zero | 0.78 / 0.04 | 0.59 / 0.00 |

* **Size helps only for changes far outside ordinary revisions.** Zeroing is found where the count score cannot see
  it (workforce count: 0.27 recall at 0.25 false alerts). A 10% change is not: ordinary revisions are larger.
* **Where revisions are rare** (PUDL fuel tables) the percentile primary is far worse than counting changed records:
  with almost no earlier changes, the few there are set a high bar. The Italian provinces are found by every score.
* This now answers the question the closed study could not: without missing or added records and without a
  ceiling, value sizes still do not find moderate changes where most loads are revised.

**Limits.** One size measure and these scores only; it says nothing about per-column sizes, a model of expected
revisions, or reasons published with revisions. One evaluated pair per workforce state.
