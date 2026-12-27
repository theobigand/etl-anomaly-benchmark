# Reconciliation under observed revisions (#521, 2026-12-27)

Protocol `docs/roadmap/CLUSTERED_REVISIONS_PROTOCOL_2026-12-27.md`, committed before any score. **Retrospective
replay of one producer's revisions with injected faults.** Two PUDL monthly tables, eight release pairs, seven of
them evaluated. Output: `verification/evidence/clustered_revisions_2026-12-27/`; raw scores in the local store.

A load is a report month. The output is the earlier release, the reference the later one. Unless stated, two values
agree within 0.1% (`tau` 1e-3), a threshold chosen retrospectively in the revision count.

## Operating points (record reconciliation, mean over seven pairs)

| | Generation and fuel | Boiler fuel |
|---|---:|---:|
| strict: false alerts (range over pairs) | 0.07 (0 to 0.13) | 0.07 (0 to 0.11) |
| strict: recall, 1% of records missing | 1.00 | 1.00 |
| calibrated on all earlier pairs: false alerts | 0.05 (0 to 0.10) | 0.06 (0 to 0.11) |
| calibrated on all earlier pairs: recall, 1% missing | 1.00 | 0.32 |
| calibrated on all earlier pairs: recall, 1% multiplied by 1.1 | 1.00 | 0.11 |
| calibrated on the previous pair: recall, 1% missing | 0.71 | 0.30 |

**A calibrated percentile is the wrong tool for concentrated revisions.** Most loads agree exactly, so a strict
comparison already alerts on few clean loads. A 5% cutoff is then set by the few heavily revised loads in the
calibration pairs; it lowers false alerts by one or two points and can lose a whole later pair. With exact equality
(`tau` 0), once the pair that changed storage types is among the calibration pairs, a 5% fault is found in no load
of the generation table and in at most 1% of boiler loads. The strict false-alert rate itself follows from the
revision counts; it is not a new measurement. This differs from the [uniform study](staged_reconciliation_results_2026-12-27.md),
where every load carried some disagreement and a strict comparison alerted on nearly all of them.

**The false alerts are not spread evenly.** In the pair that changed storage types, exact comparison alerts on every
clean load. At 0.1% the highest rate in any pair is 0.13. Calibrated record reconciliation alerts on 71 to 73% of the
clean loads that have any material revision and on none of the others.

## The other methods

| Method, 0.1% tolerance | What it did |
|---|---|
| key reconciliation, strict | every missing or repeated record found; false alerts 0.07; sees no wrong value, by definition |
| aggregate totals, strict | false alerts 0.03 (generation) and 0.05 (boiler); finds 1% losses in generation, but 1% of records multiplied by 1.1 in only 46% of its loads |
| aggregate totals, calibrated | generation: one pair alerts on every clean load (mean false alerts 0.18) |

## Persistent faults

A fault present in every load, including calibration: **recall of every calibrated method equals its false-alert
rate** (0.03 to 0.06 at 1%, 5% and 20%). Strict record reconciliation finds it in every load. Strict comparison has no
history to absorb it.

## Three states with a log of revised keys

| 5% faults, 0.1% tolerance | Generation | Boiler |
|---|---:|---:|
| complete log: fault found | 1.00 | 0.99 |
| complete log: clean loads "cannot tell" | 7% | 7% |
| complete log: faulty loads "cannot tell" / "consistent" | 0% / 0% | 1% / 0.1% |
| log with 10% of entries lost: false "fault" on clean loads | 0.05 | 0.07 |
| log with 10% of entries lost: clean loads "cannot tell" | 2% | 0.1% |

A complete log moves exactly the revised loads from "alert" to "cannot tell": its false "fault" rate is zero **by
construction**, so only the abstention share and the recall are measurements. A faulty load is still found because
faults mostly fall on unrevised records. **Losing one log entry in ten undoes the distinction**: a heavily revised
load almost always has an unlisted revision and is called faulty. The log is privileged information built from both
releases; PUDL publishes release notes, not such a list.

## Association between revisions and faults

Calibrated record reconciliation on 1% faults in the boiler table finds 29% of missing-record faults in unrevised
loads and 88% in revised ones (where the alert comes mostly from the revision, not the fault: the clean rate there is
71%). Any assumed association between revisions and faults is a weighting of these two rows
(`over_pairs.csv`, `recall_revised`, `recall_unrevised`). No association was estimated.

## Readings fixed in advance

| Reading | Result |
|---|---|
| calibrated record holds false alerts at or below 0.10 in five of seven pairs, both tables | **not met**: boiler 4 of 7 (highest 0.11) |
| and finds 1% missing and multiplied faults in five of seven pairs | **not met**: boiler 2 and 0 of 7 |
| at exact equality it loses 5% faults after the storage pair is in calibration | met |
| mean recall on persistent 1% and 5% faults below 0.5 | met |
| complete log: recall at least 0.9 on 5% faults, "cannot tell" at most 10% of clean loads | met |

## Limits

One producer, two related tables of one survey, releases about a quarter apart: not the delay at which a load is
checked, and not evidence about other producers. Faults are injected and far above the tolerance (a change smaller
than the tolerance is hidden by definition). A month recurs across pairs, so loads are not independent; seven pairs
give a range, not an interval. Precision at 1% faulty loads is low for every alerting rule (at most 0.17 for
calibrated record reconciliation in generation).
