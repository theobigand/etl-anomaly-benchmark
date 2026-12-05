# Pilot run reconciliation (study unit-pilot-2026-12-04)

Counts are recomputed from `attempts.jsonl` of the original and the rule-v2 rerun directories (untracked local evidence). The terms
below are not interchangeable: a run is one detector on one participation, a participation is one (group, protocol) cell, a
cluster is one provenance cluster.

## Original schedule: 223 attempts, one log line each, no digest attempted twice

| outcome | runs | participations | groups | clusters |
|---|---|---|---|---|
| completed | 153 | 18 | 18 | 15 primary-eligible, see pilot results |
| failed: `injection_effective` (rule v1) | 44 | 5 | 5 | 5 |
| failed: structural (P-REL 16 runs over 2 participations, P-NEST 8 over 1) | 24 | 3 | 3 | 3 |
| timeout (900 s, `clinicaltrials_gov` P-NEST, knn and lof) | 2 | 1 | 1 | 1 |

The 44 injection failures are `fin_institute_nl` P-SEQ (8 runs, eight detectors in that family), `melbourne_pedestrian` P-TS,
`nasa_omni_near_earth_solar_wind` P-TS, `nih_research_grants` P-TAB and `us_treasury_dts` P-TAB (9 runs each). The earlier figure
"44 failed participations" mixed the 44 failed runs with the 5 affected participations.

## Rule-v2 rerun: 62 runs, all completed

- 44 replacement runs: the same five participations, re-executed under injection rule v2 (fallback to units where the operator
  acts). Original failed attempts are kept; the replacements are separate evidence.
- 18 consistency runs: `ccin2p3_slurm` P-TAB and `ea_hydrology` P-TS, which had completed under rule v1, re-executed under v2 to
  check that the amendment leaves their draw unchanged.
- Seven participations, seven clusters.

## Chronology

1. Smoke: two `ccin2p3_slurm` P-TAB runs (copod, ecod) under the committed code.
2. First launch of the full schedule with a 1800 s per-run timeout; four further runs completed; a `ccin2p3_slurm` LOF run was
   running longer than five minutes.
3. The runner was stopped and restarted with the 900 s timeout registered in `pilot_protocol_v1.md` section 6, before any further
   run. The interrupted LOF attempt left no log line (it was killed, not timed out). Detector recall of the first runs had been
   displayed, but the change was motivated by wall-clock time only; no run has since reached the limit except the two P-NEST runs
   above, which are recorded as timeouts.
4. Completion of the 223 attempts, then the rule-v2 amendment and the 62-run rerun (a distinct output directory and a distinct study
   label). The statement that the runner was "never restarted" in a later checkpoint is wrong; this file and
   `pilot_execution_audit.md` are the record.
