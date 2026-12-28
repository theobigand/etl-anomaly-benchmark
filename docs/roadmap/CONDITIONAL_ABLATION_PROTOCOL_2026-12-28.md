# Conditional model: prevalence, fitting size, leakage and representation (#521)

Registered before the run. The owner approved the design on 2026-12-28. **Retrospective, exploratory, privileged
information.** Seen before: all results of [the controlled comparisons](../../verification/studies/conditional_failure_results_2026-12-27.md).
Their prevalence draws differed in size as well as share and changed the evaluated rows.

**Split.** For each of the six incidents, the matched rows are split in two by **entity** (the table key without its
date and year columns; five seeds): an evaluation half and a fitting half. No record of one entity is in both. The
evaluation set (at most 10,000 rows of the evaluation half, natural composition) is the same for every arm of a seed.

**Arms**, fitted on the fitting half only, same encoding, model and score as before:

| Arm | Faulty share of the fitting rows | Rows |
|---|---|---|
| natural | as found | 10,000 at most |
| clean | 0 (correct rows only) | N |
| 1%, 10%, 50% | as named, sampled | N |
| clean large, 1% large | 0, 1% | 10,000 at most |

N is the largest size at which all of clean, 1%, 10% and 50% can be drawn (at most 10,000). Measure: ROC area over the
evaluation rows, mean and range over seeds.

**Readings.**

1. **Prevalence at equal size:** on each incident, clean minus 50% at size N is at least 0.1.
2. **Size at equal prevalence:** clean large minus clean is below 0.05.
3. **Leakage:** corrected values of the *same* rows, cross-fitted with folds that keep an entity on one side, give an
   area within 0.05 of the earlier random folds. A larger drop means the earlier figure relied on related rows.
4. **Representation:** for each corrected column with more than 50 text values, which the model does not model, the
   best single other column of the correct fitting rows (value predicted by the commonest value per level) is reported
   with its predictability and separation on the evaluation faults. A column with separation at least 0.75 shows the
   miss is representation, not missing information.

These concern this model and this lookup. They do not show what other models can or cannot do.
