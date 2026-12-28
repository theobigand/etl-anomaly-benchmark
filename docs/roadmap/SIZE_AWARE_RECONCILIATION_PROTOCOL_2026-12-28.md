# Size-aware reconciliation where loads are revised (#552)

Registered before any score below was computed. The owner approved the design on 2026-12-28. **Retrospective replay of
published revisions with injected faults, on producers already seen. Exploratory.**

## Question

Where most loads carry legitimate revisions, does a score that reads the size of disagreements find small injected
faults at a false-alert rate near its budget, when counting disagreeing records does not?

## Data

The retained inputs and versions of [the four-producer replay](PRODUCER_REPLICATION_PROTOCOL_2026-12-28.md): PUDL (two
tables), US Census workforce indicators (six states, **one evaluated release pair each**, which shows nothing about
stability over time), Johns Hopkins counties, Italian provinces. Pairs, loads, keys and measures as there.

## Scores, one per load

A cell's size of disagreement is `|a - b| / max(|a|, |b|, 1)`: relative, bounded, with a floor of one natural unit of
the measure (one job, case, dollar, MWh or fuel unit) so that values near zero do not dominate; a value present on one
side only counts as 1. A record's size is the largest over its measures. A record is *disagreeing* above 0.001
(materiality, as before). A missing, additional or repeated record counts as size 1.

| Score | Definition |
|---|---|
| strict | any disagreeing, missing, additional or repeated record |
| count | share of records that are disagreeing, missing, additional or repeated (the existing score) |
| key | share missing, additional or repeated only |
| size sum | sum of record sizes over records in the reference |
| size maximum | largest record size |
| size median, size 95th | median and 95th percentile of the size over disagreeing records |
| **unusual size (primary)** | share of records whose size exceeds the 99th percentile of disagreeing records' sizes in earlier pairs |
| group totals | per measure, sum over groups of the absolute difference of totals over the reference total; largest over measures (groups as before; workforce mean earnings left out, a mean cannot be summed) |
| load total | the same with the whole load as one group |

No score reads which measure, size or direction was injected.

## Faults

Placed on records present in the output and the reference, on one measure **drawn at random for each load and case**
(not only the total column), on shares 1%, 5% and 20% of records (at least 2), seeds 20261227 and 20261228:

* records missing; additional records (copies under new keys); repeated records;
* values multiplied by 1 + d, d = 0.002, 0.01, 0.1, 1.0, on records whose value is not zero;
* values set to zero, on the same records;
* values multiplied by 1.1 only on the tenth of records with the smallest non-zero magnitude;
* values exchanged between records.

## Operating points

Calibration uses the clean loads of earlier pairs only; the first pair only calibrates.

* **deployable:** strict; split-conformal cutoffs at 1%, 5% and 10% on earlier clean loads;
* **retrospectively matched (not deployable):** cutoffs holding 1%, 5% and 10% on the judged clean loads.

Reported per producer (mean and range over pairs or states, never pooled): achieved false-alert rate, recall,
precision at faulty-load prevalence 1% and 10%.

## Readings, fixed now

* **R1:** on workforce and on Johns Hopkins separately, the primary score at the deployable 5% cutoff finds a change of
  0.1 on 1% of records in at least half of loads with an achieved false-alert rate of at most 0.10.
* **R2:** at the matched 5% point, the primary score's recall for that fault exceeds the count score's by at least 0.2.
* The other scores are secondary. Eleven scores are compared on seen data: one of them doing well is a lead, not a
  finding.
* Whatever the outcome, no further score or setting is tried. The question is then closed.

## Limits fixed in advance

Faults are injected; releases are about a quarter apart; the reference is a later version of the same source.
Categorical attributes are not evaluated: the retained inputs compare numeric measures only. The 99th percentile and
the cutoff are estimated from the same earlier loads.
