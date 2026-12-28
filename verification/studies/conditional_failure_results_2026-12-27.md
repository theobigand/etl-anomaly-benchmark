# Why the conditional model misses natural faults (#521, 2026-12-27)

Protocol `docs/roadmap/CONDITIONAL_FAILURE_PROTOCOL_2026-12-27.md`, committed before the run. Retrospective,
exploratory, privileged information. Output: `verification/evidence/conditional_failure_2026-12-27/report.json`.
ROC area, mean over five seeds.

| Incident | A: faulty draw | B: same rows, corrected values | C: other corrected rows (earlier) | D: 1% / 10% / 50% faulty rows |
|---|---:|---:|---:|---|
| cash-flow row metadata | 0.52 | 0.97 | 0.96 | 0.78 / 0.41 / 0.26 |
| metering column map | 0.50 | 0.77 | 0.76 | 0.61 / 0.61 / 0.28 |
| swapped balances | 0.55 | 0.66 | 0.58 (flawed, below) | 0.86 / 0.74 / 0.62 |
| record linkage nulled identifiers | 0.69 | 0.76 | 0.76 | 0.60 / 0.45 / 0.35 |
| owner replaced by operator | 0.63 | 0.67 | 0.67 | 0.75 / 0.66 / 0.48 |
| allocation to retired generators | 0.45 | 0.45 | 0.44 | 0.47 / 0.42 / 0.35 |

**Contamination, isolated.** B changes only the faulty values in the fitting data. It gains at least 0.1 on three
incidents (cash flow 0.44, metering 0.27, swapped balances 0.12). The reading that it would do so on at most the two
incidents that gained before is **not met**. C minus B is within 0.01 on five incidents: there, changing the fitting
rows added nothing, so the earlier gain was contamination.

**A flaw in the earlier refit.** For swapped balances the draw already held every matched row, so the "corrected rows
outside the draw" were only the 3,788 rows whose key is duplicated in the corrected release, a different population.
Its 0.58 should not be read as the effect of removing contamination; B (0.66) is the like-for-like figure. The
registered reading of the [earlier check](pudl_reconciliation_results_2026-12-27.md) was stated on C and stays as
recorded.

**Prevalence.** With the same model fitted on the faulty draw, the area falls as the faulty share rises on every
incident; at 50% most are below chance, the model having learnt the fault as the normal case. At 1% three incidents
pass 0.7. The draws differ in size as well as share (the linkage draw at 50% holds 244 rows), so these are not a
pure dose effect.

## Columns: can the other columns tell right from wrong?

Model fitted on other corrected rows. Separation is the share of faulty rows where the faulty value is more
surprising than the corrected one, same inputs; 0.5 is no separation, below 0.5 the fault looks *more* normal.

| Incident, changed column | Predictability | Separation |
|---|---:|---:|
| cash flow: balance, row type | 0.50, 0.15 | 0.93, 0.90 |
| metering: entity type | about 0 | 0.55 |
| owner: utility identifier | 0.69 | 0.20 |
| allocation: fuel for electricity | 0.79 | 0.54 |
| linkage: utility, plant identifiers, capacity, years | 0.67 to 1.00 | 0.00 to 0.13 |

**Reading.** Where the fault leaves the row internally inconsistent (cash flow), the model sees it once it is not
fitted on the fault. In the owner and linkage incidents the faulty row is *more* consistent than the correct one:
the operator written in place of the owner agrees with the rest of the row, and a record whose linked attributes are
all empty together is what an unlinked record looks like. Seeing those takes information from outside the row. On
the two incidents below 0.7 where separation could be measured (owner, allocation) no changed column is both
predictable (0.5) and separated (0.75): that reading is **met** for them and **not evaluable** for swapped balances,
which has no clean fitting rows. Several changed columns (names, record identifiers) have more than 50 values and are
**not modelled at all** by this method.

This concerns one model with these columns. It does not show that another model, or more information, could not
detect these faults.

**Correction, 2026-12-28.** These folds were random. With no entity in both fitting and evaluation, the gains on
metering and swapped balances disappear: see [the ablations](conditional_ablation_results_2026-12-28.md).

**Second correction, 2026-12-28.** The entity-fold result behind the correction above came from a defect. With it fixed,
the gains hold under entity folds: see [known and unseen entities](entity_information_results_2026-12-28.md).
