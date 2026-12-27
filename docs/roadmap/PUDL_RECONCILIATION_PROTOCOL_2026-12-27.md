# Lost records and source-to-target reconciliation on PUDL releases (#521)

Registered before any check or model was run. The owner approved the design on 2026-12-27. **Retrospective and
exploratory**: the release notes, which describe each fault, and the counts of the
[eligibility study](../../verification/studies/pudl_eligibility_results_2026-12-27.md) had been seen, as had the column
and category names of the tables. No table had been compared with its source.

**Question.** For natural processing faults that a row-scoring detector cannot find, or cannot see at all, would a
check against the pipeline's own inputs or a constraint of the source form have found them?

## Rule for writing checks

A check is taken from the form that collects the data, or from the declared inputs of a table, and applied to every
unit. It may not use a correction, a later release or a column chosen because it was faulty. The author knew the
faults all the same, so these remain case studies. Each check is also run on the **fixed** release: the share of
units it flags there is its false-alert rate.

## A. Lost records

A row-scoring detector has no row to score and is not run. Report years up to 2023.

| Incident | Unit | Faulty / fixed / previous release | Affected unit (from the fixed release) |
|---|---|---|---|
| non-utility property, RUS 7 and RUS 12 balance sheets | one borrower's report for one year | v2026.10.0 / v2026.11.0 / v2026.9.0 | has a record, with a nonzero balance, absent from the faulty release |
| FERC rate base dropped | one utility-year | v2025.2.0 / v2025.5.0 / v2024.11.0 | has a record absent from the faulty release |
| generation lost in allocation to generators | one plant-year | v2026.9.0 / v2026.10.0 / v2026.8.0 | annual net generation differs between releases by more than 1% and 1 MWh |

The third incident is new here: its release note names no column, so the eligibility rule had left it out.

Checks, per unit:

1. **release comparison**: fewer rows than in the previous release (third incident: total differs by more than 1%
   and 1 MWh);
2. **volume**: fewer rows than the most common number of rows per unit in the table;
3. **key coverage**: the input has a nonzero record for the unit and the table has no row;
4. **line coverage** (rate base): a record of the two detailed balance-sheet tables flagged `in_rate_base`, with a
   nonzero balance, has no rate-base row for the same utility, year and `xbrl_factoid`;
5. **conservation** (generation): the plant-year total of the allocated table differs from that of
   `core_eia923__monthly_generation_fuel` by more than 1% and 1 MWh;
6. **form identities** (balance sheets): utility plant in service plus construction in progress is total utility
   plant; total less depreciation is net plant; the other property and investment lines add to their total; the
   current asset lines add to their total; net plant, the two totals and the deferred items add to total assets.
   An identity fails when the difference exceeds 2 dollars. A missing line counts as zero.

For the balance sheets only, a **column-level check against the raw filing** (the public
[RUS Form 7](https://doi.org/10.5281/zenodo.18793102) and [Form 12](https://doi.org/10.5281/zenodo.18315223)
archives): for each numeric column of the raw balance sheet, the share of its nonzero values that appear, within 1
dollar, among the balances of the same borrower and year in the published asset and liability tables. A column
below one half is flagged as not carried through. Truth: columns flagged in the faulty release and not in the
fixed one. Other flagged columns are reported as this check's false alerts.

## B. Cell faults, checked against inputs or constraints

Only three of the six have a constraint that can be written without knowing the fault. The others are recorded as
having none here.

- **owner replaced by operator**: a row's `utility_name_eia` must be the name that `core_eia__entity_utilities`
  gives its `utility_id_eia`;
- **swapped balances**: the schedule's roll-forward, starting balance plus increase minus decrease equals ending
  balance, within 2 dollars, a missing movement counting as zero;
- **allocation to retired generators**: conservation as above, per plant-year. Predicted in advance to find
  nothing, because moving generation between generators keeps the total.

Measured per row (per plant-year for conservation): recall of faulty units, precision, and the flagged share on the
fixed release.

## C. Conditional relationships between columns

The method of the [value-swap study](VALID_VALUE_SWAP_PROTOCOL_2026-12-27.md), adapted to a table with no clean
history, on the six cell incidents. Same seeds and 50,000-row draws as the
[detector study](PUDL_DETECTOR_PROTOCOL_2026-12-27.md). Targets: numeric columns, and other columns with 2 to 50
values. Each target is predicted from the other encoded columns by histogram gradient boosting, fitted on at most
10,000 rows of the other half of the draw. A row's surprise is minus the log probability of its value, or for a
number the absolute residual divided by the median absolute residual; surprises are ranked within their column and
the row takes the largest. Reported as before: ROC AUC, found at 0.7 or more.

## Reading

A check **finds** an incident when it flags at least half of the affected units and at most 5% of units of the fixed
release. Recall, precision and both flagged shares are reported whatever the reading. No method is ranked.

## Prospective use

The checks of A and B are frozen as written. Applied unchanged to releases published after 2026-12-27, their alerts
and the faults the producer later reports would give a prospective evaluation. None exists yet.
