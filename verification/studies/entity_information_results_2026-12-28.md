# Known and unseen entities, corrected fitting values, and a defect in the entity folds (#521, 2026-12-28)

Protocol `docs/roadmap/ENTITY_INFORMATION_PROTOCOL_2026-12-28.md`, committed before the run. Retrospective and
exploratory. Output: `verification/evidence/entity_information_2026-12-28/`. ROC area, mean over five seeds.

## A defect found on the way, and the conclusion it reverses

The entity-fold comparison of [the ablations](conditional_ablation_results_2026-12-28.md) passed each fold's record
positions in table order, and the model then kept the first 10,000: it was fitted on the start of the table, not on a
draw of the other entities. Fixed, with a test that failed before the fix (`folds_fixed.json`):

| Same records corrected | random folds | entity folds, as published | entity folds, fixed |
|---|---:|---:|---:|
| metering column map | 0.77 | ~~0.39~~ | 0.76 |
| swapped balances | 0.66 | ~~0.36~~ | 0.66 |
| nulled linkage identifiers | 0.77 | ~~0.71~~ | 0.76 |
| cash-flow metadata | 0.97 | 0.95 | 0.97 |
| owner replaced by operator | 0.67 | 0.66 | 0.67 |
| allocation to retired generators | 0.45 | 0.41 | 0.44 |

**The withdrawal of 2026-12-28 is itself withdrawn.** The gains from corrected values on metering and swapped balances
do not come from rows of the same entity. The comparisons of 2026-12-27 stand under entity folds: corrected values
help on three of six incidents. The third registered ablation reading (entity folds change the area by 0.05 or less),
reported as not met, is met. The other ablation arms drew their fitting rows at random and are not affected.

## A. History of the same entity, earlier records only

| Incident | known | unseen | known, correct records only | unseen, correct only |
|---|---:|---:|---:|---:|
| metering column map | 0.38 | 0.40 | every earlier record is faulty | |
| owner replaced by operator | 0.63 | 0.63 | 0.72 | 0.71 |
| cash-flow metadata | 0.41 | 0.42 | 0.82 | 0.81 |
| swapped balances | 0.50 | 0.51 | 0.64 | 0.60 |
| allocation to retired generators | 0.42 | 0.43 | 0.44 | 0.45 |

**Reading (history of the same entity helps by 0.1 or more): not met on any incident.** For this model, which does not
read the entity's identity as such, earlier records of the evaluated entity are no better than those of other
entities. It says nothing about a method that compares a record with the same entity's past value. The linkage incident
has no time column. On metering the cut could not separate faulty from correct history: the fault covers all earlier
records, and fitted on them the model treats the fault as normal. The earlier records are those of one published
release, not an archive of what was visible then.

## B. Correct records against corrected values

| Incident | correct records | draw with faulty records corrected | Reading |
|---|---:|---:|---|
| metering column map | 0.72 | 0.76 | within 0.05: the gap came from the design (the defect above) |
| swapped balances | 0.76 | 0.67 | 0.09 lower: between the registered thresholds, **undecided** |
| cash-flow metadata (contrast) | 0.84 | 0.97 | corrected values higher; no reading fixed this direction |

Fitting on corrected values uses labels and repairs a detector does not have.
