# Pilot execution audit (study unit-pilot-2026-12-04)

Facts are taken from `experiments/results/unit_pilot_2026-12-04/attempts.jsonl` and the run directories. Raw run artifacts stay
untracked local evidence; this file is the tracked record.

## Timeout policy sequence

1. First launch: per-run timeout 1800 s. Two smoke runs (`ccin2p3_slurm`, P-TAB, copod and ecod) completed under the committed
   code, then the full schedule started and completed four further runs (hbos, iforest, knn, iqr) before a local outlier factor
   (LOF) run on `ccin2p3_slurm` had run for more than five minutes.
2. The runner was stopped and restarted with a 900 s timeout, registered in `pilot_protocol_v1.md` section 6 before any further
   run. The stopped LOF attempt left no result (the process was killed, so no log entry exists for it; this is an interrupted
   attempt, not a timeout).
3. Detector outcomes of the first completed runs (recall values) had been displayed when the change was made. The change did not
   depend on them: it was motivated by wall-clock time only.
4. Effect: none so far. After the restart the same LOF configuration completed in 56 s, so the earlier slowness was most likely CPU
   contention with other jobs in the session. No run has reached 900 s, so no detector-dependent censoring has occurred; this
   statement is re-checked at completion (see final counts below).

All runs share one configuration apart from the timeout, which did not bind. The first six runs are therefore comparable with the rest.

## Failures so far

`melbourne_pedestrian` / P-TS: `injection_effective` failed for every detector (copod, ecod, hbos, iforest, ...). The series has
about 52 percent missing cells; the registered injection draws (series, window) pairs uniformly, and a drawn window that is entirely
missing cannot be changed by a level shift. This is a deterministic property of the participation (the seed is shared by all
detectors), registered behaviour of the protocol check, and the participation is `incomplete` under protocol v1 section 2. It is
not repaired in the running pilot. A prospective rule (inject only into windows with observed values) is a candidate amendment for
later studies and would be applied to every P-TS group, not only this one.

## Registered follow-up for injection-ineffective participations (prospective, registered before any rerun)

Observation (no detector outcome involved): `injection_effective` fails whole participations when the seeded draw lands on a unit
where the operator is a no-op (a zero or missing value for the x10 scale; an entirely missing window for the level shift). By the
time of registration it had removed `melbourne_pedestrian`, `nasa_omni_near_earth_solar_wind` (P-TS) and `nih_research_grants`
(P-TAB) from the primary contrast, every detector of each, so the primary sample shrinks for a reason unrelated to detection.

Plan, to be implemented only after the running campaign exits (the engine is shared with live runs and is not modified meanwhile):
(1) rule v2, applied uniformly to every participation: draw as before; if every drawn unit is effective keep the draw (so every
participation that already succeeded is reproduced exactly), otherwise draw the same number of units, with the same seed, among the
units on which the operator takes effect; (2) rerun, into a separate output directory, only participations that failed with
`injection_effective`, all of their detectors; (3) keep the original failed attempts and label the rerun results
`rerun_rule_v2`; the primary analysis is reported with and without them. A participation is never rerun for any other reason.

## Final counts

Filled in when the runner exits.
