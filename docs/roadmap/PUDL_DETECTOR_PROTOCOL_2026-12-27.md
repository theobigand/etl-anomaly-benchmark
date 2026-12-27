# Can generic detectors find real processing faults? PUDL releases (#521)

Registered before any detector run. The owner approved the design on 2026-12-27. Retrospective and
**exploratory**: the marked-cell counts, the share of changed cells and the release notes, which describe each
fault, have been seen.

**Question.** Given only the faulty published table, as a consumer would receive it, can generic unsupervised
detectors rank its faulty rows above its correct ones?

## Units

The six clean incidents of the [eligibility count](../../verification/studies/pudl_eligibility_results_2026-12-27.md),
one table each. The table is the one from the release **before** the fix. Rows of report years up to 2023 with a
unique key, as in the count. A row is **faulty** if any of its named columns differs from the fixed release.

Per seed (13, 29, 47, 71, 101) at most 50,000 rows are drawn without replacement. Detectors are fitted on the
drawn rows and score the same rows: no clean history and no labels, the same information for every arm. A column
that is faulty everywhere cannot be learned as wrong; that is the situation being tested.

## Arms

Every arm sees every column of the faulty table, including any the fix left empty. Numbers, dates and booleans
are numeric; a missing value becomes the column median plus a missing indicator. Any other column becomes the
relative frequency of its value among the drawn rows.

1. **missing count**: number of missing values in the row;
2. **column profile**: the largest, over columns, of the robust deviation from the median (numbers) or the
   negative log frequency of the value (other columns), each ranked within its column;
3. **isolation forest** (200 trees) on the encoded, standardised columns;
4. **nearest-neighbour distance** (10th neighbour) on the same matrix, fitted on at most 10,000 of the rows.

## Measures and reading

- **ROC AUC** of faulty against correct rows, per incident and seed (chance 0.5, whatever the prevalence);
- **lift** of the precision in the top 1% of rows over the prevalence.

Reported per incident (mean over seeds) with its prevalence, then averaged over the six incidents. An arm
**finds** an incident when its mean AUC is at least 0.7. No interval and no ranking of arms is claimed: six
incidents from one producer do not support one. A negative result is reported as such.

## Not tested

No domain rule is written: every rule worth writing here would be written knowing the fault. A comparison of a
new release with the previous one is how several of these faults could be caught in production, and is a
different information condition, not examined here.
