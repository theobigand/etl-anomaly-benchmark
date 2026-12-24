# Hybrid pipelines: design and pilot prerequisites (#346)

Written 2026-12-23. Design only: nothing here has been run, and no result is claimed.

## Question

Does a pipeline of stages find more faulty units, or raise fewer false alerts, than each of its
components alone, when both receive the same alert budget and the same information?

## Stages

All stages see the fitting and calibration rows only. No stage reads an evaluation label.

| Stage | Role | Input | Share of the alert budget | Cost | Expected benefit | Failure or abstention |
|---|---|---|---|---|---|---|
| Structural validation | refuse or flag a batch that breaks the schema (columns, types, keys) | the batch and the declared schema | none: a refusal is reported apart, not as a detection | one pass over the batch | schema faults never reach a detector | refuses when no schema is declared |
| Declared rules | flag units that break a declared constraint (cross-column, aggregate, reference) | units and constraints | used first, up to the whole budget | one pass | exact on the constraint, blind outside it | abstains when no constraint applies |
| Duplicate matching | flag exact and near duplicates | rows | taken from what the rules left | pairwise within blocks | covers a fault that value detectors miss | abstains on tables without a candidate key or block |
| Statistical rule | robust z-score or quartile rule per column | numeric columns | part of the remainder | one pass | cheap, no training | abstains without numeric columns |
| Learned detector | score the units left | encoded features | the remainder | fit and score | joint patterns across columns | refuses below its minimum training rows |
| Threshold adaptation | move the learned threshold from past scores | stored past scores | changes no budget: it targets it | one quantile per day | keeps the alert volume near the budget under drift | keeps the fixed threshold during warm-up |

Budget rule: the pipeline raises at most the number of alerts that each compared component may
raise. Units flagged by an earlier stage take their place first (ordered by identifier when a stage
gives no score); the next stage fills what is left. If the earlier stages exceed the budget, the
overflow is reported and truncated in the same way for every comparison.

Information rule: a pipeline that uses declared constraints is compared with components that may
use them too. A learned detector without constraints and a pipeline with them is not a fair pair;
the rule stage alone is then the comparison that carries the gain.

## Comparisons

Pipeline against: each stage alone, the best fixed detector chosen on other curators, and the
in-batch rank combinations of `COMBINATION_PROTOCOL_2026-12-24.md`. Paired by block, clustered by
source, with recall, false alerts at the budget, average precision, and summed seconds.

## Pilot

No hybrid can be examined from stored evidence. The combination study was meant to include the
two-stage case "declared rules, then nearest neighbours", but its blocks hold no matching stored rule
scores (`verification/studies/combination_results_2026-12-23.md`).

A pilot therefore needs new runs (rules, duplicate matching and the learned detectors on the same
units) and, for the aggregate constraints, a registered use of `research/aggregate_unit.py`. It is not
started: it needs its own registration and an independent backup of pending evidence, and the gain
would have to be shown under the budget and information rules above before any pipeline is called better.

## Pilot run (2026-12-23)

The load-level pilot was registered and run: `verification/studies/hybrid_batch_results_2026-12-23.md`.
It compares rule-plus-learned pipelines with their components under one budget per method.

## Follow-up at comparable operating points (2026-12-24)

`verification/studies/hybrid_followup_results_2026-12-24.md`: no pipeline is shown to beat the rules
at equal false alerts, no method holds the 5% budget, and the pilot's higher pipeline recall came
mostly from a threshold set too low. A separately budgeted channel per stage is an untested
hypothesis; no further search over combinations is planned.
