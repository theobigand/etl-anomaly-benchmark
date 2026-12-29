# Documented accounting relations against detectors (issue #563)

The owner approved the design on 2026-12-29. Committed before any relation was evaluated on any value.

## Status of the evidence

Retrospective and exploratory. The incidents, their wrong values and the detectors' results on them have all been read
before (`ONS_DETECTOR_PROTOCOL_2026-12-29.md`). Nothing here validates anything on unseen data.

## Question

Does stating how published values must relate add to detection, separately from the choice of detection algorithm?

## Relations, from documentation and titles only

| Kind | Relation | Official basis | Where applied |
|---|---|---|---|
| Quarters sum to the year | annual = sum of four quarters | ONS chain-linking methods: annual values obtained by summing quarters; volumes benchmarked to annual data | flow series in `ct`, `cxnv`, `qna`, `ukea` whose title says current price or chained volume; stocks, rates, indices, levels and balance-sheet positions excluded by title |
| Months average to the year | annual = mean of twelve months | Consumer price indices technical manual: annual averages of unrounded monthly indices | CPI and CPIH index series in `mm23`; the retail prices index and producer prices are excluded |
| Implied deflator | deflator = 100 × current price / volume | ONS glossary and Blue Book | `ct`, same item, same seasonal adjustment |
| Classification | current-price item = sum of its sub-items | Consumer trends quality and methodology: COICOP estimates aggregate; only current prices, since volumes are not additive before the last base year | `ct` |
| Labour force | economically active = employed + unemployed | ONS guide to labour market statistics | `lms`, same age, sex and adjustment |

No relation is defined for `diop`, `ios` or `mm22`: no official statement of their temporal or aggregation rule was
read. No relation is chosen or changed according to whether the published values satisfy it. Rounding allowance: half
a unit in the last published decimal place of every term, taken from the figures' own precision; a residual is
|difference| divided by that allowance, and above 1 is a violation. A relation with a missing term is not evaluated.

## Methods, all on the same cells

Cells: those taking part in at least one evaluable relation. Coverage is the share of wrong values among them.
Faults, controls, sample of 20,000 unchanged cells, fit on 5,000 cells of the previous release and calibration on
20,000 others are as in the detector study.

| Method | Reads |
|---|---|
| Constraint check | the faulty file and the relations; score = largest violation, flag above the rounding allowance, nothing fitted |
| Generic rules, classical detectors | the faulty file's own features (step, next step, season, local, quarters), previous release for fitting and calibration only |
| The same, given the residuals | those features plus one residual per relation kind |
| Comparison with history | relative change against the previous release at the same period |

The five features already include the summed annual-quarter gap, so the first family is not free of that one relation.

## Measures, unit and analysis

Per incident (32 clusters as before): coverage; AUC; recall, false-alert rate on unchanged cells and precision at each
method's own operating point (nominal 1% per-value rate from the calibration cells; the constraint check at its
rounding allowance); paired share with the corrected file; and, **retrospectively**, each detector's recall at the
false-alert rate the constraint check achieved on that incident. Family values are the mean of members. Contrasts:
constraint check minus generic classical; classical given residuals minus generic classical; classical given residuals
minus the constraint check; 10,000 cluster bootstrap resamples, seed 20261229. Repeated for the stricter subset.
For every incident and kind: wrong values in a violated relation, wrong values in any evaluated relation, and violations
on the same cells in the corrected file. A fault "preserves" the relations when its covered wrong values break none.

## Expectations, written before running

1. The check breaks on faults that move one side of a relation and not on whole series moved consistently.
2. Its false alerts on corrected files are near zero.
3. Coverage is well under half of all wrong values.
4. Detectors given the residuals rank better than without them.

## Transfer

A second producer must supply as-issued versioned files, documented relations and recoverable processing corrections.
It is searched for once, with a bounded public search; if none qualifies, that is recorded and no substitute is run.
The relations and operating points above are frozen for any such use.
