# Aggregate and cross-column faults, and the non-tabular second injectors (#340, #339)

Written 2026-12-23. Tested on synthetic tables only. No registered study uses these operators and no
detector performance is reported.

## Experimental unit

A detail table (`group`, `quantity`, `price`, `amount`) and its aggregate (`lines`, `total` per
group), in `research/aggregate_unit.py`. Amounts are integers so that every constraint is exact.

Declared constraints:

- cross-column, per line: `amount = quantity * price`;
- aggregation level, per group: `lines` and `total` equal the count and sum of the group's lines.

## Operators

| Operator | Unit of truth | Change | Intensity | Breaks |
|---|---|---|---|---|
| `aggregate_drift` | group | the aggregate total moves | relative error (default 0.1) | aggregation constraint |
| `stale_aggregate` | group | one line of a group with at least two is removed | none | aggregation constraint |
| `derived_mismatch` | line | a line amount moves and the aggregate follows it | relative error (default 0.1) | cross-column constraint only |

Prevalence is the number of faulty units requested. Refusals: non-integer or missing values,
repeated identifiers, a clean pair that already breaks a constraint, more faults than eligible
units, a non-positive severity.

Validation: `aggregate_unit.validate` recomputes every constraint row by row, without the
detector's code, and requires that exactly the labelled units break it. Negative controls: the clean
pair has no violation; an unchanged pair and wrong labels are rejected.

## Detector applicability

| Detector | `aggregate_drift`, `stale_aggregate` | `derived_mismatch` |
|---|---|---|
| Declared constraint check (`violations`) | finds them by construction | finds them by construction |
| Value detectors on the aggregate table | only a large error relative to the spread of totals | not applicable: the aggregate is consistent |
| Value detectors on the detail table | not applicable to a removed line or a changed total | only an amount unusual on its own or with its factors |
| Schema, type and missing-value rules | cannot see it | cannot see it |

Finding these faults with the constraint that defines them is a validation of the unit, not a
detector result.

## Second injectors outside tabular data (#339)

A second injector is useful when it changes what a detector can see, not only an intensity.

| Mechanism | Second injector | Reason |
|---|---|---|
| level shift (series) | worth building: gradual ramp | a step and a ramp differ for change and window detectors |
| null spike (batch) | worth building: one contiguous block of nulls | position in the load can matter to a windowed check |
| silent corruption (batch) | worth building: a second corrupting process | the current one fixes a single value pattern |
| distribution shift (batch) | worth building: change of spread at equal mean | mean checks and distribution checks then disagree |
| spike (series) | not built: a longer spike is a level shift | covered by intensity and by level shift |
| duplicated load, wrong parent, event reorder | not built: a partial duplication or another choice of rows is an intensity | no new question |
| partial load, stale batch, schema drop, unit change, type change, dropped event | not built | reasons recorded in the fault inventory |

The four "worth building" entries are not implemented. #339 stays open for them.

## Update 2026-12-23: the four second injectors and a first evaluation

`research/alternative_injectors.py` implements the null block, the stuck value, the change of spread
and the gradual ramp, each with refusals, a validator and tests; the historical operators are
unchanged. They are in the fault inventory. Results:
`verification/studies/hybrid_batch_results_2026-12-23.md` and
`verification/studies/structural_and_ramp_results_2026-12-23.md`. The detail and aggregate unit was
evaluated on synthetic tables in the second file.

The gradual ramp was then compared with a step on 23 exposed real series:
`verification/studies/hybrid_followup_results_2026-12-24.md`.
