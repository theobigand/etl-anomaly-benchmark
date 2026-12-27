# Reconciliation under observed revisions (#521)

Registered before any score was computed. The owner approved the design on 2026-12-27. **Retrospective replay of
one producer's revisions, with injected faults.** Seen before: the number of changed, removed and added records per
release pair and month in these two tables ([observed revisions](../../verification/studies/observed_revisions_results_2026-12-27.md)),
including that one pair changed storage types and that most loads have no material change. No method score has been
computed on them. The [uniform-imperfection study](STAGED_RECONCILIATION_PROTOCOL_2026-12-27.md) is the comparison.

**Question.** When the reference a check reads has been revised as a real source revises, what do strict,
calibrated, key and aggregate reconciliation still find, and can a log of revised keys separate "wrong" from
"cannot tell"?

## Replay

PUDL `core_eia923__monthly_generation_fuel` and `core_eia923__monthly_boiler_fuel`, the nine releases of the
revision count, eight successive pairs. A **load** is one report month present in both releases of a pair (at least
20 records). The **output** is the month as the earlier release holds it, the pipeline having copied it then; the
**reference** is the same month in the later release. Every disagreement between them in a clean load is a real
revision or reprocessing change. A month appears once per pair; loads of one pair, and repeats of one month, are not
independent, so results are reported per pair and summarised over pairs, never pooled into one interval.

**Faults**, injected into the output only, at 1%, 5% and 20% of its records (two seeds, `20261227`, `20261228`):
records missing at random; the last records by key missing; records written twice; values of the total column
exchanged between records; values of the total column multiplied by 1.1. The total column is net generation
(generation and fuel) and fuel consumed in physical units (boiler fuel). **Persistent** variants (missing at random;
multiplied by 1.1) put the fault into every load of every pair, including those used for calibration.

## Methods

Two values agree when both are absent, or their difference is at most `tau` times the earlier one. `tau` takes the
values 0 (exact), 1e-6, 1e-4, **1e-3** (the threshold chosen retrospectively in the revision count, kept as the
reference reading) and 1e-2.

| Method | Score of a load |
|---|---|
| record | records missing, extra, repeated, or with a disagreeing measure, over reference records |
| key | keys missing, extra or repeated, over reference records |
| aggregate | sum over energy sources of the absolute difference of totals, over the reference total |

Each is read **strict** (alert on any difference; for aggregates, a score above `tau`) and **calibrated**: the 5%
rank cutoff over the clean loads of **earlier pairs only**, either all of them or the previous pair alone. Pairs 2
to 8 are evaluated.

**Three states.** A log lists the keys whose reference changed between the two releases at all, or were added or
removed: privileged information that a real correction log would have to supply. A load is **fault** when a
disagreement at `tau` falls on a key outside the log or a key is repeated, **cannot tell** when every disagreement
falls on logged keys, and **consistent** when there is none. Read with the complete log and with a log in which each
entry is lost with probability 0.1. A "cannot tell" is never counted as a detection; its share of clean and of faulty
loads is reported, as is the share of faulty loads called consistent.

## Measures

Per table, pair, method, operating point, `tau`, fault and share: recall, false-alert rate, and precision at faulty
load prevalences of 1% and 10%. Summaries: mean, lowest and highest over the seven pairs. Recall and false alerts
are also given separately for loads whose clean comparison disagrees and for those where it does not: any assumed
association between revisions and faults is a weighting of these two.

## Readings fixed in advance

At `tau` 1e-3 unless stated; "record" means the record method calibrated on all earlier pairs.

1. Record holds a false-alert rate of at most 0.10 in at least five of the seven pairs, in both tables.
2. Record finds (recall at least 0.5) a 1% fault of missing records and of multiplied values in at least five of
   seven pairs.
3. At `tau` 0, once the pair that changed storage types is among the calibration pairs, record no longer finds a 5%
   fault of either kind.
4. Record's mean recall on persistent faults of 1% and of 5% is below 0.5.
5. With the complete log, the three-state rule's mean recall on 5% faults is at least 0.9 and it says "cannot tell"
   on at most 10% of clean loads on average.

Nothing here says anything about other producers, about the delay at which a real load is checked (releases are
about a quarter apart), or about whether real faults coincide with revisions.
