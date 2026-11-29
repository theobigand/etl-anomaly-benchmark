# Root-cause candidates and their evaluation (#182)

`research/root_cause.py` ranks candidate causes for an incident record (`INCIDENT_CORRELATION.md`). It reads the record and
the events it came from, never the manifest.

## What a diagnosis is

Each diagnosis lists every cause in `CAUSES` (`failure`, `timeout`, `retry_storm`, `unavailability`, `resource_pressure`,
`dependency_failure`) ranked by a transparent rule score in [0, 1], with the rule's description and the evidence references
(run, time, event) of the incident; the component is that of the earliest failed stage. Status is `diagnosed` when the best
score is at least 0.5 and leads the second by at least 0.1, and `insufficient_evidence` otherwise (the ranking is still
returned). Evidence levels stay separate: the evidence is observed, the ranking is a set of candidate explanations, a
`diagnosed` status is an inference from the rules, and **nothing here is a confirmed cause or a causal claim**. A slow run
without failures has no incident record, so it has no diagnosis.

| Cause | Rule on the telemetry |
|---|---|
| `dependency_failure` | a failed stage names its upstream run (grouped by the dependency rule) |
| `retry_storm` | four or more failed attempts of one run |
| `unavailability` | several runs failed in the same stage with the same class, no dependency link |
| `timeout` | one run, a slow transient failure, then a recovery |
| `resource_pressure` | one run, a slow transient failure, no recovery |
| `failure` | one run, a permanent processing failure |

## Evaluation

`evaluate(diagnoses, incidents, manifest)` is the only function that reads the manifest. The unit is the injected incident;
the several events of one incident are one case. It reports top-1, top-k and mean reciprocal rank of the injected cause, the
component, the share of unsupported diagnoses (cited evidence not among the incident's evidence) and the coverage:
incidents with a record, and records diagnosed rather than abstained. Accuracy over diagnosed records is always shown next to
coverage, and an incident with no record or an abstention counts as a miss in the "all injected" figures, never dropped.

## Limits

The rules were written from what each synthetic fault does to the telemetry and the catalog is built by the same author, so a
high score on the catalog is a consistency check, not evidence of diagnostic skill; the tests do show that the slow-run kind is
not covered and that two candidates closer than the margin abstain. Real operations, unmodelled faults and several
simultaneous faults are not evaluated. The results are exploratory and need the approved protocol (`AIOPS_PROTOCOL.md`) for any
stronger claim.
