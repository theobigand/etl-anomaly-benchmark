# Registered protocol: hybrid comparison at comparable operating points

Registered 2026-12-24, before any computation of this study. Exploratory, injected faults, only
tables whose outcomes were already visible. No reserved table is read. It follows the pilot of
`TEMPORAL_QUALITY_HYBRID_PROTOCOL_2026-12-23.md`, whose results stand unchanged.

## What was checked before registration

- The pilot stored one row per cluster, seed, mechanism, severity and method, not per load. Recall
  at matched false-alert rates, partial ROC areas, incremental detections and intended-against-
  effective labels cannot be computed from it. Its runs are seeded, so they can be replayed.
- A defect in the pilot's threshold for hybrids, found by reading the code: a validation load was
  ranked among a validation set that contains it, a later load among a set that does not. With 20
  validation loads one rank is almost five points, so the hybrid threshold was too low. The pilot
  figures are kept; the replay reports them under the pilot rule and under the rule below.

## Arms

| Arm | Tables | Load size | Validation loads |
|---|---|---|---|
| replay | the 12 pilot clusters | rows // 100 (pilot) | 20 |
| original unit | long tables (below) | rows // 100 (pilot) | about 20 |
| short loads | the same long tables | 24 rows | 120 to 200 |

The short-load arm changes the scientific unit (a load covers less time, profiles are noisier,
consecutive loads depend more on each other). It is a different protocol and is never merged with
the other two. Smaller loads do not create independent evidence: the independent unit stays the
source cluster.

**Eligibility of long tables.** Every group of the batch eligibility audit that is (a) not reserved
(coverage matrix and reserve list), (b) recorded with an exploratory or pilot evaluation, and
(c) holds at least 600 loads of 24 rows after the harness cleaning. Groups excluded with evidence
stay excluded. The first 1,000 loads in time order are used (no outcome enters the rule).

**Partitions.** 40% reference, 20% validation, 40% test, in time order.

**Budget of validation loads.** For an alert rule at 5% under exchangeability, the realised
false-alert rate of a threshold set on n loads lies in [0.025, 0.10] with probability 0.48 at
n = 20, 0.90 at n = 119 and 0.97 at n = 199. Minimum: 120.

## Methods

The pilot's four stages and three hybrids. No new detector, stage or combination.

## Threshold rules

- `conformal` (registered): a load alerts when its pooled rank is at most the budget. The pool is
  the validation loads plus that load; every member, the load included, is scored the same way
  (for a hybrid, the smallest stage tail probability within the pool). Ties count against alerting,
  so under exchangeability the false-alert probability is at most the budget. No label enters.
- `pilot`: the pilot's rule, replay arm only.
- `matched` (retrospective, uses evaluation labels): recall read on the ROC curve of the test loads
  of one cell at a false-alert rate of 0.05, 0.10 and 0.20, with linear interpolation between
  points; and the standardised partial ROC area up to 0.10. Not a deployable policy.

**Target.** Nominal 0.05. A method is said to hold the budget in an arm when the mean clean
false-alert rate across clusters lies in [0.025, 0.075] and its 95% cluster interval ends below
0.10. If no method does, that is reported; the target is not changed.

## Faults, seeds, failures

The eight mechanisms and three second mechanisms at three severities. Seeds 42, 1, 2, 3, 4 in the
replay; 42, 1, 2 in the two long-table arms. A failed cluster stays in the denominator and is
listed. **Ineffective injection:** a selected load whose delivered content equals the clean load.
Every selected load records whether it was effective and which validator checks failed. Analyses:
`as_run` (the pilot's mixed labels), `effective` (an unchanged load is clean) and `intended` (every
selected load is faulty).

## Analysis

Each metric is averaged over seeds, mechanisms and severities within a cluster; differences are
paired by cluster with a 95% cluster bootstrap interval. No interval pools loads across clusters.

**Primary contrasts (nine):** each hybrid against the declared rules, short-load arm, `effective`
labels: average precision, recall at a matched false-alert rate of 0.05, and recall under
`conformal`. The third is interpretable as a gain only if both methods hold the budget. No
multiplicity correction; all nine are reported.

**Secondary:** hybrids against their other components; the other arms; partial ROC area; false
alerts and clean validation-against-test drift; by mechanism; share of faulty loads found by a
learned stage and not by the rules; stage seconds; lag-one correlation of clean rule scores.

**Budget and stop.** The three arms, once. No further variant is added after results are read.

## Ramp against step on real series (second level-shift injector)

On the long tables, the first 5,000 rows of each cluster: the first half fits, a segment of 48 rows
at a seeded place in the second half receives a step or a linear ramp of the same length and peak,
in the continuous column of largest reference spread, at 1, 2 and 4 reference standard deviations,
20 seeds. Detectors: z-score, seven-day residual (trailing 168 rows, at least 24), one-step linear forecast, as
in the synthetic pilot. Metric: ROC area over the rows of the second half; step and ramp paired by
cluster. A table with fewer than 2,000 rows or no varying column is listed as not eligible.
