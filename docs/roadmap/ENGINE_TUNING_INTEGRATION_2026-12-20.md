# Tuning in the benchmark engine (2026-12-20)

Code: `research/engine_tuning.py` (selection), `research/detector_registry.py` (`tuned_table`), `research/unit_executor.py` (`make_detector` hands the run seed to a tuned detector),
`research/campaign_runner.py` (a study spec may name its own detectors). Registered study: `verification/studies/exploratory_e7_tuning_2026-12-20.md`. Mutation record:
`docs/thesis-remediation/evidence/focused-engine-integration-2026-12-20/measurement.json`.

## What a tuned detector is

A tuned detector is a normal detector whose `fit` first chooses its configuration on the training rows alone, without labels: a seeded 70/30 split of the training rows, three synthetic fault kinds
(broken correlation, displaced cluster, heavy-tailed noise) injected into a copy of the inner validation part, ROC area per configuration, best configuration refitted on all training rows.

| Requirement | How it is met | Evidence |
|---|---|---|
| Default and tuned configurations | Library default (`iforest`), tuned with budget 8 (`iforest_tuned`), extended with budget 32 (`iforest_extended`), for iforest, lof, knn, hbos; the default is always the first trial | `test_the_extended_budget_is_four_times_the_tuned_budget_and_names_match_the_registry` |
| Equal budgets, reproducible spaces and seeds | One budget per tier for every detector; spaces pinned in a test; draws seeded by the run seed; the extended budget exceeds the size of every space (10 to 12 configurations), so the extended tier is the full grid | `test_the_configuration_spaces_are_pinned`, `test_configurations_start_with_the_default_and_are_distinct_and_seeded` |
| Separation of training, validation, calibration and evaluation | Selection reads only the training rows of the run (inner split inside them); the threshold is calibrated on the unit protocol's validation part; evaluation uses the test part | `test_the_tuned_selection_sees_only_the_training_rows_of_the_run`, `test_the_inner_split_and_the_corrupted_validation_part_are_pinned` |
| Multi-objective selection (quality, time, memory) | Area, seconds and peak bytes recorded per trial; Pareto front reported; a tolerance option picks the cheapest configuration within it | `test_a_tolerance_picks_the_cheapest_configuration_within_it`, `test_pareto_keeps_only_non_dominated_valid_trials` |
| Checkpointing, timeouts, failures | JSONL checkpoint resumes; per-configuration limit; total time limit (later configurations recorded as not run); a failed configuration stays in the record and is never chosen; the campaign runner's 900 second timeout is the hard bound and a timed-out run is a failure in the denominator | `test_the_checkpoint_writes_one_json_line_per_trial_and_resumes`, `test_a_total_time_limit_stops_starting_configurations_but_always_runs_the_default`, `test_a_tolerance_never_selects_a_failed_configuration` |
| Provenance, manifests and campaign specs | The run's `result.json` carries the settings, the chosen configuration, every trial with its cost and the seed; the tuned names are executor-only and are not detectors of the applicability matrix; a study spec lists them in its own `detectors` | `test_a_synthetic_run_of_a_tuned_detector_records_every_configuration` |

## Result on real tables

`verification/studies/exploratory_e7_tuning_results_2026-12-20.md`: on 25 exposed tables tuning and the full grid change mean recall by no detectable amount on any arm (registered arm +0.008, interval -0.014 to +0.030); only isolation forest gains clearly; 35 local-outlier-factor runs on two large tables timed out and count as failures.

## Limits

The spaces are small (10 to 12 configurations), so the extended tier is exhaustive search of the grid and says nothing about larger budgets; selection is label-free and synthetic, so it can
transfer poorly to real faults (measured in the study); only four classical detectors are covered, the neural detectors run at library defaults; times and memory are measured under shared machine load.
