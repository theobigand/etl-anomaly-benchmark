# Processing incidents of one producer: eligibility screening of Delphi COVIDcast (#521)

Registered before any value of a candidate below, other than the incident already evaluated, was queried. The owner
approved the design on 2026-12-29. Retrospective and exploratory.

## Producer and source

Carnegie Mellon's Delphi group collects and computes COVID-19 indicators and serves every publication ("issue") of
every value through a public API. Candidates come from its changelog, source pages and public issue trackers.
**Seen before this protocol:** those notices and the text of the tracker items; no candidate's values.

## An incident counts when

1. the producer states a fault in **its own** collection, computation or publication (a source's own error, a
   removed file without a corrected twin, or a method change does not count);
2. the public API still returns both a faulty publication and a later corrected one for the same cells;
3. it has its own cause: several signals or dates hit by one cause are one incident.

A **primary cell** is one (signal, region, reference day) that the notice's signals and dates cover and whose value in
a faulty issue differs by more than 0.1% from the value in the correcting issue.

## Candidates

| Candidate | Notice |
|---|---|
| "no" answers to the testing question treated as missing | changelog, November 2020 (already evaluated; counts) |
| duplicate survey weights | changelog, 3 June 2020 |
| state population counted twice in per-100,000 signals | indicators tracker 325, October 2020 |
| national per-100,000 values of the combined indicator | indicators tracker 756, February 2021 |
| combined cumulative rates dropped | indicators tracker 467, November 2020 |
| vaccine-barrier survey signals reissued | indicators trackers 1439 and 1442, December 2021 |
| published incidence inconsistent with the producer's own files (cache out of step) | indicators trackers 1685 and 1696, 2022 |
| duplicated input file in the antigen-test indicator | indicators tracker 729, January 2021 |

## Evaluability rule (unchanged from the earlier producers)

At least **5 incidents** with a primary cell, at least **30 primary cells**, and no incident above **60%** of them.
Otherwise a no-go is recorded and no comparison of detectors runs. A pass is an eligibility, not evidence of power or
external validity: one producer, one domain. Any detector comparison needs its own protocol, registered after this
count and before any detector is run.

API access is anonymous (60 requests an hour, at most two multi-valued parameters); queries are one region at a time.
