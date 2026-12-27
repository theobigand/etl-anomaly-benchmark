# Lost records and source-to-target checks on the PUDL faults (#521, 2026-12-27)

Protocol `docs/roadmap/PUDL_RECONCILIATION_PROTOCOL_2026-12-27.md`, committed before any run. Retrospective and
exploratory: every check was written knowing the faults, so these are case studies. Output:
`verification/evidence/pudl_reconciliation_2026-12-27/report.json`.

A check **finds** an incident when it flags at least half of the affected units and at most 5% of units of the fixed
release.

## Lost records

A row-scoring detector has no row to score and was not run.

| Incident (unit, affected) | Check | Recall | Precision | Flagged on the fixed release | Finds |
|---|---|---:|---:|---:|---|
| balance-sheet line never loaded (report, 1,999) | release comparison | 0.00 | none | 0% | no |
| | volume within the table | 0.00 | none | 0% | no |
| | key coverage | 0.00 | none | 0% | no |
| | **form identities** | **1.00** | **1.00** | **0%** | **yes** |
| rate-base values dropped (utility-year, 6,355) | release comparison | 0.999 | 1.00 | 0.7% | yes |
| | volume within the table | 0.00 | none | 40.7% | no |
| | key coverage | 0.005 | 1.00 | 0% | no |
| | **line coverage** | **0.999** | **1.00** | **0%** | **yes** |
| generation lost in allocation (plant-year, 45) | release comparison | 0.00 | 0.00 | 0.03% | no |
| | volume within the table | 0.00 | 0.00 | 0% | no |
| | key coverage | 0.53 | 0.07 | 0.2% | yes |
| | conservation | 1.00 | 0.013 | 2.0% | yes |

**Against the raw filing**, column by column: of 121 raw balance-sheet columns, the check flags two in the faulty
release, the two mistyped non-utility property columns of RUS 7 and RUS 12, and none in the fixed one.

## Wrong values

| Incident | Check | Recall | Precision | Flagged on the fixed release | Finds |
|---|---|---:|---:|---:|---|
| owner replaced by operator | entity table gives the name | 0.97 | 1.00 | 1.7% | yes |
| swapped balances | roll-forward identity | 0.55 | 0.96 | 6.5% | no (limit 5%) |
| allocation to retired generators | conservation | 0.001 | 0.002 | 2.1% | no, as predicted |

The other three wrong-value faults have no constraint that could be written without knowing the fault.

## Conditional relationships between columns, no external reference

| Incident | ROC area | Best generic detector, same draws |
|---|---:|---:|
| record linkage nulled identifiers | 0.69 | 0.78 |
| owner replaced by operator | 0.63 | 0.63 |
| swapped balances | 0.55 | 0.50 |
| cash-flow row metadata | 0.52 | 0.99 |
| metering column map | 0.50 | 0.77 |
| allocation to retired generators | 0.45 | 0.47 |
| **mean** | **0.556** | |

It finds none of the six. The "best generic" column picks the best arm after the fact and is only a yardstick. The
gain seen on [swapped categories injected at random](value_swap_results_2026-12-27.md) does not carry over.

### Is the faulty fitting table the reason?

The first explanation offered, that systematic faults are learned as part of the relationship between columns, was
tested under its own [protocol](../../docs/roadmap/CONDITIONAL_CONTAMINATION_PROTOCOL_2026-12-27.md): the same model
fitted on rows of the corrected release outside the draw, which a detector in use would not have.

| Incident | Fitted on the faulty table | Fitted on corrected rows |
|---|---:|---:|
| cash-flow row metadata | 0.52 | 0.96 |
| metering column map | 0.50 | 0.76 |
| record linkage nulled identifiers | 0.69 | 0.76 |
| owner replaced by operator | 0.63 | 0.67 |
| swapped balances | 0.55 | 0.58 |
| allocation to retired generators | 0.45 | 0.44 |

**The registered reading is not met**: the area rises by 0.1 or more on two incidents, and three were required.
Contamination is why the model misses the cash-flow and metering faults; it is not a general explanation. For the
other four, why the model fails is not established. Without clean rows the changed code reproduces the stored
figure exactly (0.5033, cash flow, seed 13). Output:
`verification/evidence/conditional_contamination_2026-12-27/report.json`.

**Later correction.** The swapped-balances row above was fitted on rows with duplicated keys, the only ones left
outside the draw. The [controlled comparisons](conditional_failure_results_2026-12-27.md) fit on the same rows with
corrected values instead: contamination alone then gains 0.1 or more on three incidents (cash flow, metering,
swapped balances).

## Reading

- **What finds a fault is the reference it is compared with.** A newly introduced loss shows against the previous
  release or the input lines. A loss present from the first release shows only against the form or the raw filing.
  A wrong copy shows against the table it was copied from. A redistribution that keeps totals shows against none of
  these.
- **A reconciliation check is not precise by itself.** Conservation finds every lost plant-year but one alert in
  eighty is real, because the two tables differ for other reasons far more often than for this one.
- **Counting rows inside the table found none of the three losses.** Key coverage is not such a count: it reads the
  input table. It found neither balance-sheet loss (0.00 and 0.005 recall), and it did find the generation loss by
  the registered rule, with 53% of the affected plant-years and 0.2% of corrected units flagged, at a precision of
  0.07 (13 of 14 alerts false). The plant-years it misses kept at least one row.

## Corrections made during the run

Three code errors, each fixed before the figures above: a column of booleans with missing values stopped the rate
base checks; the RUS 12 raw files end each row with a delimiter, which shifted every column and made 1,296 units of
the first run's key-coverage check spurious; and the conditional model failed on an infinite value, then on a column
empty in one half. The first two changed no check's definition. The conditional figures for the first incident were
computed before the last two fixes, which do not touch a table without such values.

## Limits

One producer. Checks written after the faults were known. The fixed release is taken as correct, and the flagged
share on it may include real faults nobody has reported. The raw-filing check uses the current public archive of the
filings, not a copy dated with the release. The check set is frozen for releases published after 2026-12-27; no such
result exists yet.
