# Does a faulty fitting table hide the natural faults from a conditional model? (#521)

Registered before the run. The owner approved the design on 2026-12-27. **Retrospective and exploratory**, with
privileged information. Seen before: the conditional model's results on these six incidents when fitted on the
faulty table (mean ROC area 0.556), and the explanation offered for them, that systematic faults are learned as
part of the relationship between columns. That explanation was not tested.

**Question.** Does the same model rank the faulty rows better when it is fitted on corrected rows?

Same incidents, draws, seeds, targets, model and score as part C of the
[reconciliation protocol](PUDL_RECONCILIATION_PROTOCOL_2026-12-27.md). One change: each target is fitted on at most
10,000 rows of the **corrected** release whose key is not in the scored draw, and surprises are computed on the
faulty draw. A detector in use has no corrected table; this reads what contamination costs, not what a method
achieves.

**Reading fixed in advance.** Contamination explains part of the failure if the ROC area rises by at least 0.1 on
at least three of the six incidents. Otherwise the explanation is not supported, whatever single incidents do.
