# Conditional model: prevalence, fitting size, leakage and representation (#521, 2026-12-28)

Protocol `docs/roadmap/CONDITIONAL_ABLATION_PROTOCOL_2026-12-28.md`, committed before the run. Retrospective,
exploratory, privileged information. Output: `verification/evidence/conditional_ablation_2026-12-28/report.json`.
ROC area, mean over five seeds. The run was restarted as one process per incident (commit in the local store's
`conditional_ablation_2026-12-28.registering_commit.txt`): same seeds and computation, finished seeds kept.

Fit and evaluation rows come from **different entities**; the evaluation rows are the same for every arm of a seed.

| Incident | N | as found | correct rows only | 1% | 10% | 50% | same rows corrected: random folds | entity folds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| cash-flow metadata | 10,000 | 0.46 | 0.84 | 0.57 | 0.39 | 0.35 | 0.97 | 0.95 |
| metering column map | 10,000 | 0.50 | 0.72 | 0.52 | 0.58 | 0.37 | 0.77 | **0.39** |
| swapped balances | 5,886 | 0.54 | 0.76 | 0.77 | 0.71 | 0.60 | 0.66 | **0.36** |
| nulled linkage identifiers | 120 | 0.68 | 0.63 | 0.63 | 0.60 | 0.43 | 0.77 | 0.71 |
| owner replaced by operator | 10,000 | 0.63 | 0.70 | 0.69 | 0.65 | 0.52 | 0.67 | 0.66 |
| allocation to retired generators | 10,000 | 0.45 | 0.48 | 0.47 | 0.44 | 0.38 | 0.45 | 0.41 |

| Registered reading | Result |
|---|---|
| at equal size, correct rows only beat 50% faulty by 0.1 or more, on each incident | **not met** on allocation (0.098); met on the other five |
| at equal share, more correct rows add less than 0.05 | testable on the linkage incident only (elsewhere N is already the maximum): **not met**, 0.63 to 0.74 from 120 to 10,000 rows |
| entity folds change the corrected-values area by 0.05 or less | **not met** on metering (-0.38), swapped balances (-0.31) and linkage (-0.06) |
| a single-column lookup separates a skipped text column (0.75) | **not met**: the one column that could be tested, the owner's name, given the utility identifier: predictability 0.97, separation 0.64 |

**A correction to the [earlier comparisons](conditional_failure_results_2026-12-27.md).** Their folds were random, so
other rows of the same entity sat in the fitting data. For metering and swapped balances the gain from corrected values
(0.77, 0.66) does not survive entity folds (0.39, 0.36): it relied on related rows, not on the columns of the row. It
stands for cash-flow metadata, the one incident where the fault leaves a row internally inconsistent.

**Prevalence, at a fixed number of rows,** lowers the area on every incident; on cash flow and metering 1% of faulty
rows already removes most of the advantage of correct rows.

**Not explained.** On metering and swapped balances, fitting on correct rows of other entities reaches 0.72 and 0.76,
while fitting on corrected values of other entities reaches 0.39 and 0.36. The two differ in whether rows of the kind
the fault affected are in the fitting data at all. A model that has never seen that kind of row may find it
surprising for that reason alone; this is a hypothesis, not tested.

**Limits.** The linkage evaluation set holds about 22 faulty rows. Fitting on correct or corrected rows needs labels a
detector would not have. The lookup is one simple representation; columns with names that no other column determines
were not testable. Nothing here bounds what another model could do.

## Amendment, 2026-12-28 (later the same day)

The registered readings above are kept as first reported. Two statements are withdrawn:

* the entity-fold column and reading were produced by a defect (the fitting rows were the first 10,000 of the table).
  With the defect fixed, entity folds stay within 0.02 of random folds on all six incidents, so the correction to the
  earlier comparisons does not hold, and the "not explained" gap disappears on metering. See
  [known and unseen entities](entity_information_results_2026-12-28.md);
* "lowers the area on every incident" overstates the prevalence result. Half faulty rows give a lower area than
  correct rows only on all six (by 0.10 to 0.48), but the decline is not monotonic: at 10% metering is above its 1%
  value, and at 1% swapped balances is above its correct-rows value.
