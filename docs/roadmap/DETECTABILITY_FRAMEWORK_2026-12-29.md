# When can an ETL data-quality fault be detected? (synthesis, 2026-12-29)

A way of ordering questions, not a predictive model: it has not been fitted to, or tested against, unseen faults.
Status of each statement: **D** follows from definitions; **R** recurs across datasets or producers; **S** seen in one
study or producer; **H** untested. Evidence files are under `verification/studies/`.

| Link | Statement | Status | Where it comes from | What cuts against it |
|---|---|---|---|---|
| Fault mechanism | the leading detector family changes with the mechanism | R | benchmark panel; repetition; external error generator | the generator used for one mechanism can reverse the leader |
| Magnitude | a change below a comparison's tolerance is not seen | D | reconciliation | |
| | larger changes are easier for a detector | H | | on ONS faults the difference was small; injected results depend on the generator |
| Prevalence | when most of a reference population is affected, a comparison within it fails | D under a median reference | peer comparison, injected | a relation with an unaffected term still sees it |
| Persistence | history that already holds the fault absorbs it | R | four producers' replays; Federal Reserve; ONS | the same history helps on new faults (ONS), so "history helps" has no sign without the fault's age |
| Information | a method cannot separate states that give it identical inputs | D | theory section | says nothing about success when inputs differ |
| | stated domain rules read from clean data lead by a wide margin on injected faults | S | benchmark panel | on natural ONS faults documented relations saw two incidents; the injected margin does not transfer |
| Constraint coverage | a relation sees only faults that move some of its terms and not the others | D | | |
| | few natural faults of one statistics office broke a documented relation | S | ONS relations (titles and producer tables) | the published tables show only part of each release; weighted aggregations are not available |
| | evaluated relations were preserved or absent for almost all wrong values; 1.6% broke a relation that held once corrected | S, exploratory | ONS table mapping | tables of the current vintage, obtained retrospectively; says nothing about metadata not evaluated; incidents read before |
| | on unread incidents, relations covered too few wrong values to decide the question (35%; 1.5% specific) | inconclusive | frozen study of eight unread ONS datasets | identity rules from titles, several wrong |
| | the same alerts score very differently as event, onset and state detection; event recall of long episodes is high by chance | S, exploratory | three annotated telemetry datasets, 25 episodes | not ETL data; order by objective not shown at matched alert rates, and inconclusive with past-only thresholds (rates not comparable) |
| Applicability | a documented relation attached to the wrong series raises false alerts | S | ONS relations (titles) | no second producer to compare |
| | screening relations on the previous release removes most of them | S, post hoc | ONS relations | the same screen removes checks on faults already present |
| Reference | what passed through the faulty step is not independent of it | D | | |
| | a separately measured reference finds large errors and misses small ones | S | one exchange-rate day | one day, one fault |
| Revisions | a strict comparison alerts on every load holding a disagreement | D | | |
| | no single threshold rule serves all producers | R | four producers | |
| Representation and detector | generic detectors are weak on natural wrong values | R (two producers) | PUDL; ONS | missing values were found by simple counts (PUDL) |
| | wrong values can look more ordinary than correct ones | R (two producers) | PUDL; ONS areas below 0.5 | |
| | which family leads depends on the member standing for it | R | benchmark; ONS | |
| | a feature that encodes a relation can decide a family comparison | S | ONS ablation | absent on the stricter subset |
| Calibration | a nominal false-alert level set on quieter data is not held | R | batch loads; chronological pilot; ONS | a fixed number of alerts holds by construction, at the price of no alarm semantics |
| Objective | state, event and localisation results are not evidence for one another | D, shown in injected data | step detector | |
| | a violated identity does not say which term is wrong | D | | hierarchies with several identities per term could narrow it (H) |

## Checks of the load-bearing counts

The statistics-office counts behind the persistence statement were recounted by a second implementation and hold, with series and periods fixed, at
difference thresholds from zero to 5% (`verification/studies/ons_recount_results_2026-12-30.md`). This tests the
counting, not the labels: the cells are still unverified differences from one producer.

## Recurrence

- **Across producers:** history carrying the fault; weakness of generic detectors on natural wrong values; dependence
  of family ranking on choices; calibration not transferring.
- **One producer or study only:** everything about documented relations; independent reference; screening.
- **Read once, one producer:** relations assigned from published tables cover much less than titles and raise fewer false alerts (`verification/studies/ons_mapping_results_2026-12-30.md`).
- **Open:** whether a complete declared hierarchy, with weights, would cover the unreached values; how often
  natural faults preserve the relations in other pipelines; co-occurrence of faults and revisions.

## Results that the ordering does not explain

Deep detectors failing on some tables; dataset mattering more than detector on operations telemetry; the large
differences between sources within one mechanism.
