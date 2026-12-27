# Would comparing releases have shown the PUDL faults? (#521)

Registered before any earlier release was opened. The owner approved the design on 2026-12-27. Retrospective,
exploratory, no detector.

**Question.** A producer can compare a new release with the previous one before publishing. For each of the six
[evaluable incidents](../../verification/studies/pudl_eligibility_results_2026-12-27.md), would that comparison
have touched the faulty rows?

**Method.** Take the faulty table from the release before the fix and the same table from the release before
that. Match rows on the same key, report years up to 2023. A row **changed** if any named column of the incident
differs between the two, or if its key is new.

**Measures, per incident:** share of faulty rows that changed (**reached**); share of correct rows that changed
(**noise**).

**Reading, fixed in advance.** An incident is **visible in the diff** if reached is at least 0.5 and noise is
below 0.05. It is **inherited** if reached is below 0.1: the fault was already published and no comparison with
the previous release could show it. Otherwise **mixed**. A visible change is not a detected fault: someone still
has to judge it wrong.
