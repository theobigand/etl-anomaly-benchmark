# Why does the conditional model miss natural faults? (#521)

Registered before the run. The owner approved the design on 2026-12-27. **Retrospective, exploratory, privileged
information** (corrected values and fault labels). Seen before: the model's ROC area on the six incidents when fitted
on the faulty draw (mean 0.556) and on corrected rows outside the draw (0.697). The second comparison changed two
things at once: the faulty values left the fitting data, and the fitting rows changed.

Same incidents, draws (at most 50,000 rows, at most 10,000 per fit), seeds, encoding, model and score as the
[contamination check](CONDITIONAL_CONTAMINATION_PROTOCOL_2026-12-27.md).

| Comparison | Fitted on | Isolates |
|---|---|---|
| A | the faulty draw, cross-fitted (as before) | |
| B | the **same rows with corrected values**, same folds | contamination alone: B minus A |
| C | corrected rows outside the draw (as before) | the change of rows: C minus B |
| D | the faulty draw with faulty rows re-sampled to 1%, 10% and 50% of it (capped by availability), cross-fitted | prevalence |

And for each column that the correction changed (at least 30 rows in the draw), from fit C:

* **predictability**: on correct rows of the draw, 1 minus the median absolute error over the median absolute
  deviation (numbers), or accuracy minus the share of the commonest class (categories);
* **separation**: over the faulty rows, the share where the faulty value is more surprising than the corrected value
  of the same row under the same model and inputs, ties counting half (0.5 is no separation);
* **inputs**: whether other columns of the same row were also changed.

## Readings fixed in advance

1. Contamination alone (B minus A at least 0.1) accounts for the gain on at most the two incidents that gained.
2. On each incident with B below 0.7, no changed column has both predictability of at least 0.5 and separation of at
   least 0.75: the given columns do not determine the value well enough.

A failed reading is reported as such. No result shows that a fault cannot be detected by another model or with other
information.
