# Incident correlation and deduplication (#181)

`research/incident_correlation.py` is read-only: it groups the failure events a detector may read into incident records and
scores the grouping against the injected-incident manifest. It suppresses nothing and remediates nothing.

## Rules (in order, recorded on each incident as `basis`)

1. **retry**: every failed attempt and failed stage of one run is one failure episode of that run, however many log lines and
   attempts it has and whether or not the run recovered.
2. **dependency**: an episode whose failed stage names an upstream run joins that run's incident. A downstream effect is not a
   second incident.
3. **component**: episodes of different runs with the same failure class and the same failing stage, each starting within
   `gap_s` (default 30 s) of the previous one, join. Class and stage must both match; closeness alone never merges two
   failures. This is circumstantial, so the incident is marked `ambiguous`.

An incident record has a stable id derived from its sorted runs and first event time (reprocessing the same evidence gives the
same ids), its runs, time window, failure classes, components, recovery state, `basis`, `ambiguous` and the evidence
references (run, time, event) behind it. A run that never failed is not an incident; a slow run needs a duration detector
(`OPERATIONAL_BASELINES.md`).

## Evaluation against the catalog

`score(incidents, manifest)` reports the number of injected and predicted incidents, which injected incidents were found or
not, records that merge several injected incidents, records matching none, and injected incidents split over several records.
On the synthetic catalog (every fault kind, twice) the tests check that the six failing kinds are each one record (so many more
failed events than incidents), none merged or split, and that the slow-run kind is not found, which is reported rather than
hidden. These are synthetic scenarios with one fault at a time and a 30 s gap tuned by hand: no claim about real operations,
and the cost of a wrong merge or a missed grouping is not measured beyond these counts.
