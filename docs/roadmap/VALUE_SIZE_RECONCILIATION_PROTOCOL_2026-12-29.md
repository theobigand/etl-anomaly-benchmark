# Sizes of value changes only: a separate comparison (#521, follow-up to #552)

Registered before any score of this protocol was computed. The owner approved the design on 2026-12-29.
**Exploratory: the producers, loads and injected faults have all been seen.**

## Why

In the closed study (`SIZE_AWARE_RECONCILIATION_PROTOCOL_2026-12-28.md`) a missing, added or repeated record counted
as size 1, the ceiling of the size measure. That saturated the primary score and, as checked afterwards, the
secondary maximum (all clean workforce loads at 1) and 95th percentile (81% of them). Whether the size of value
changes helps was therefore not tested. That study stays closed and its scores are not recomputed or replaced.

## Fixed design

Same producers, loads, faults, shares, seeds, calibration loads and 1%, 5% and 10% cutoffs as that protocol. Only
the measure differs.

- **Records**: present in output and reference. Missing, added and repeated records are not read; key comparison
  already covers them.
- **Measures**: only those with a number on both sides. A number that appears or disappears is not a size.
- **Size**: per record, the largest over measures of log(1 + |a - b| / max(min(|a|, |b|), 1)). It has no ceiling.
  A record is changed when its size exceeds log(1.001).
- **Scores**: (primary) the share of records whose size exceeds the 99th percentile of the changed sizes of earlier
  clean loads; maximum size; median size of changed records; count of changed records (the comparator).

## Readings

1. The primary finds a 10% change on 1% of records in at least half of loads at a false-alert rate of at most 0.10,
   on workforce and on Johns Hopkins, at the deployable 5% cutoff.
2. At the cutoff matched to the judged loads (not deployable) the primary beats the count comparator's recall by
   at least 0.2 for that fault, on either producer.

A score whose clean value is 0 in every calibration load is reported as never calibrated. All faults and shares are
reported. No further score or setting is tried after the results are seen.
