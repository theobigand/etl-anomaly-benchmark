# Exploratory evidence baseline (2026-12-24)

The fixed reference for what the thesis rests on. It is **not** the confirmatory freeze: it gives no
permission to open reserved evidence, and every study below is exploratory. It indexes the existing
registrations, reports, ledger and manifests and copies no result. Built at commit `20e5fbd1`.

A later change to any figure needs a new dated baseline that says what changed; this file is not
edited in place.

## How to read the counts

- An **attempt** is one logged execution. A **run** is one distinct configuration. A **stored
  result** is a result file; **used** runs exclude superseded ones.
- A **cluster** is a group of sources treated as one independent unit. A **curator** is the
  publisher; clusters of one curator are not fully independent (the newly acquired tables are 25
  clusters from one curator).
- Seeds, faults, severities, detectors, loads, rows and tables are never added to one another.
  There is no total number of "experiments".

## Sources

| Measure | Value |
|---|---:|
| groups in the registered coverage matrix | 235 (231 clusters) |
| reserved groups, never evaluated | 23 |
| reserved groups whose outcomes were already exposed | 9 |
| clusters with a stored run | 207: 182 from the matrix, 25 newly acquired tables |
| curators among them | 72 |

Dispositions of every registered group: `verification/evidence/coverage/group_coverage_matrix_2026-12-23.json`.

## Studies with stored per-row results

Counts from `scientific-artifacts/evidence_ledger_2026-12-23/summary.json` (reconciliation:
`verification/studies/run_count_reconciliation_2026-12-23.md`). One row per run directory.

| Run directory | Attempts | Runs | Completed | Not completed (last outcome) | Stored | Superseded | Clusters | Curators |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| `exploratory_e10_2026-12-20_main` | 1,080 | 1,080 | 1,080 | - | 1,080 | 0 | 12 | 1 |
| `exploratory_e10_2026-12-20_seed2` | 180 | 180 | 180 | - | 180 | 0 | 5 | 1 |
| `exploratory_e1_2026-12-04` | 1,963 | 1,530 | 1,098 | 432 error | 1,098 | 0 | 25 | 16 |
| `exploratory_e1b_2026-12-04` | 405 | 405 | 405 | - | 405 | 0 | 9 | 4 |
| `exploratory_e2_2026-12-04` | 296 | 296 | 272 | 16 error, 8 timeout | 272 | 0 | 23 | 12 |
| `exploratory_e3_2026-12-05` | 675 | 675 | 675 | - | 675 | 0 | 15 | 1 |
| `exploratory_e4_2026-12-06` | 3,508 | 3,363 | 3,240 | 115 error, 8 timeout | 3,243 | 0 | 89 | 39 |
| `exploratory_e5_2026-12-19` | 1,125 | 1,125 | 1,125 | - | 1,125 | 0 | 25 | 1 |
| `exploratory_e6_2026-12-20` | 752 | 750 | 747 | 3 timeout | 748 | 0 | 25 | 1 |
| `exploratory_e7_2026-12-20_main` | 1,510 | 1,500 | 1,481 | 19 timeout | 1,483 | 0 | 25 | 1 |
| `exploratory_e7_2026-12-20_seed2` | 609 | 600 | 592 | 8 timeout | 592 | 0 | 25 | 1 |
| `exploratory_e7_2026-12-20_seed3` | 609 | 600 | 592 | 8 timeout | 592 | 0 | 25 | 1 |
| `exploratory_e8_2026-12-20_main` | 624 | 624 | 622 | 2 timeout | 622 | 0 | 8 | 1 |
| `exploratory_e8_2026-12-20_seed2` | 312 | 312 | 312 | - | 312 | 0 | 8 | 1 |
| `exploratory_e8_2026-12-20_seed3` | 312 | 312 | 312 | - | 312 | 0 | 8 | 1 |
| `exploratory_e9_2026-12-20_main` | 576 | 576 | 576 | - | 576 | 0 | 16 | 1 |
| `exploratory_e9_2026-12-20_seed2` | 192 | 192 | 192 | - | 192 | 0 | 8 | 1 |
| `exploratory_e9_2026-12-20_seed3` | 192 | 192 | 192 | - | 192 | 0 | 8 | 1 |
| `exploratory_s1_2026-12-04` | 36 | 36 | 36 | - | 36 | 0 | 4 | 4 |
| `mechanism_sensitivity_2026-12-21_primary` | 600 | 600 | 585 | 5 ineffective injection, 10 validator rejected | 585 | 0 | 6 | 1 |
| `mechanism_sensitivity_2026-12-21_replicate` | 600 | 600 | 590 | 10 ineffective injection | 590 | 0 | 6 | 1 |
| `pilot_rule_v1_2026-12-04` | 223 | 223 | 153 | 24 error, 44 ineffective injection, 2 timeout | 153 | 0 | 17 | 14 |
| `pilot_rule_v2_rerun_2026-12-04` | 62 | 62 | 62 | - | 62 | 18 | 7 | 7 |
| `robustness_extension_2026-12-22_primary` | 510 | 510 | 510 | - | 510 | 0 | 6 | 1 |
| `robustness_extension_2026-12-22_replicate` | 510 | 510 | 510 | - | 510 | 0 | 6 | 1 |
| `rules_versus_models_2026-12-21_equal` | 324 | 324 | 306 | 18 ineffective injection | 306 | 0 | 6 | 1 |
| `rules_versus_models_2026-12-21_seed2` | 324 | 324 | 306 | 18 ineffective injection | 306 | 0 | 6 | 1 |
| `rules_versus_models_2026-12-21_tuned` | 240 | 240 | 232 | 8 ineffective injection | 232 | 0 | 5 | 1 |

Totals: 18,349 attempts, 17,741 runs, 16,989 stored results, 16,971 used. Three directories hold
one or two more stored results than completed runs (a result file exists and the last logged line is
not "completed").

## Every study

Unit is the unit of inference. "Cluster interval" means a bootstrap over source clusters unless said
otherwise. Registrations are in `verification/studies/` (studies of 2026-12-04 to 2026-12-20) or
`docs/roadmap/` (protocols); reports are in `verification/studies/`; machine-readable figures are in
`verification/evidence/<folder>/`.

| Study | Question | Data and class | Unit; main comparison; measure; uncertainty | Deviations, corrections, status | Report |
|---|---|---|---|---|---|
| Plumbing pilot and replay | does the unit executor work; first rules-minus-learned contrast | real sources, injected | cluster; recall at budget; t, bootstrap, sign flips | first rule version failed, replaced; 18 runs superseded; one principal-component run is noise | `verification/evidence/pilot_2026-12-04/` |
| First multi-mechanism study and its type amendment | does rules against learned depend on mechanism and severity | 34 clusters (table, series), injected | cluster; rules minus learned recall per arm; cluster interval, Holm over arms | 405 series runs failed on integer columns and were rerun as the amendment; 27 failures on one table | `exploratory_e1_results_2026-12-04.md` |
| Per-series scaling sensitivity | does pooling unscaled series drive the series contrast | the pilot series sources | cluster; same contrast | sensitivity only | `ts_scaling_sensitivity_2026-12-04.md` |
| Structural study | the contrast on sequences, links, nested paths | 23 clusters, injected | cluster; per arm; cluster interval | 16 failures, timeouts kept in denominators; 3 principal-component noise runs | `exploratory_e2_results_2026-12-05.md` |
| Repetition on new clusters | does the first study recur | 15 clusters, one curator | cluster; same contrast, pooled with the first | one curator, so no curator check | `exploratory_e3_results_2026-12-05.md` |
| Rank fusion | does combining alerts help at one budget | stored scores of the first two tabular and series studies | cluster; fusion minus best member | no detector run; plumbing amendment recorded | `exploratory_fusion_f1_results_2026-12-05.md` |
| Small-source study | evaluate groups below the size floors | 89 clusters, separate profile (10% budget) | cluster; per arm; Holm per protocol | execution erratum; 18 principal-component noise runs; one arm changes reading without them | `exploratory_e4_results_2026-12-06.md` |
| Descriptor stability | do table descriptors predict the contrast | committed contrasts | cluster; meta-regression | post hoc; first report superseded by the amended one | `exploratory_x1_results_a1_2026-12-11.md` |
| Newly acquired tables | the contrast on a non-UCI source | 25 tables, one curator | cluster; per arm; equivalence margin | 9 principal-component noise runs | `exploratory_e5_results_2026-12-19.md` |
| Batch variance pilot | variance for confirmatory sizing | 12 clusters, batch loads | cluster; no detector ranking | sizing input only | `batch_pilot_results_2026-12-19.md` |
| Relational and event-window calibrations | false-alert rate of load rules and windows | 15 relational keys (3 families), 13 event logs | load or window; false-alert rate | calibration only, no detection claim | `relational_real_calibration_2026-12-20.md`, `event_window_real_2026-12-20.md` |
| Neural detectors at unit level | six neural detectors at defaults | the 25 newly acquired tables | cluster; family means; cluster interval | 3 timeouts; partial results viewed once to test the tool | `exploratory_e6_neural_results_2026-12-20.md` |
| Classical tuning | default, tuned, extended budget | 25 tables, three seeds | table; tuned minus default | timeouts count as recall 0 | `exploratory_e7_tuning_results_2026-12-20.md` |
| Training-size cap | effect of a fit cap | 8 largest tables | table; capped minus uncapped | 2 timeouts; deep SVDD not reproducible | `exploratory_e8_fit_cap_results_2026-12-20.md` |
| Neural tuning | label-free tuning of four neural detectors | 16 tables, three seeds | table; tuned minus default | search limit cut 4 searches | `exploratory_e9_tuned_neural_results_2026-12-20.md` |
| Factorial pilot | families under equal and best resources | 12 small tables | table; family contrasts | pilot of the design | `exploratory_e10_factorial_results_2026-12-20.md` |
| Rules against models | four conditions of domain knowledge | 6 tables | table; recall at 1%; descriptive interval | the domain-oracle condition reads the clean table and is an upper bound | `rules_versus_models_results_2026-12-21.md` |
| Neural reliability | reproducibility and convergence | 3 tables, 168 probe runs | run pairs; no detection claim | descriptive | `neural_reliability_results_2026-12-21.md` |
| Isolated cost, first campaign | seconds and memory alone on the machine | 6 tables, 560 scheduled runs | run; medians | 152 runs flagged; superseded by the second for cost figures | `isolated_cost_results_2026-12-21.md` |
| Mechanism sensitivity | per-mechanism profile, representation | 6 tables, two seeds | table; paired recall differences | 15 and 10 runs not applicable | `mechanism_sensitivity_results_2026-12-21.md` |
| Stored-score metrics | threshold-free metrics, label validity | stored mechanism runs | table | post hoc, not registered | `stored_score_metrics_2026-12-22.md` |
| Robustness extension | prevalence, contamination, label definition | 6 tables, two seeds, 510 runs each | table; paired differences | first attempt aborted on a runner defect and kept | `robustness_extension_results_2026-12-22.md` |
| Synthetic temporal pilot | engine behaviour under drift | synthetic series, 357 arms | seed; no detector claim | synthetic only | `temporal_pilot_results_2026-12-22.md` |
| IBM telemetry | ordered evaluation on annotated operations data | 1 system, 5 events, 65 arms | one dataset; ROC area, average precision; block-level intervals | stopped and resumed once | `ibm_telemetry_results_2026-12-22.md` |
| Multi-dataset ordered study | batch, micro-batch, streaming | IBM, MetroPT-3, PreDist, 2,152 arms | dataset, never pooled; no tests | outcome-exposed | `natural_temporal_results_2026-12-23.md` |
| Isolated latency | serving latency | IBM and tables, 80 runs | run; medians | 32 runs unstable; repeat campaign beside it | `isolated_latency_results_2026-12-23.md` |
| Duplicate baseline | within-batch duplicate matching | 6 tables, two seeds | table; bootstrap over tables | registered before runs | `duplicate_detection_results_2026-12-23.md` |
| Performance maps and selection | which method where; can it be selected | 12,017 stored runs | cluster; 90% bootstrap | post hoc; specification registered first | `performance_maps_results_2026-12-23.md` |
| Recalibration | why fixed thresholds miss their rate | stored scores, three annotated datasets | dataset; false alerts and recall | reanalysis, outcome-exposed | `calibration_results_2026-12-23.md` |
| Score combination | nine classical members | 313 blocks, 72 clusters, 21 curators | cluster; 90% bootstrap | post hoc; 282 blocks lack a member | `combination_results_2026-12-23.md` |
| Calendar splits and structural/ramp pilots | temporal representations; ramp against step | annotated telemetry (2,032 arms); synthetic | dataset; 95% intervals | outcome-exposed; synthetic pilots | `temporal_quality_results_2026-12-23.md`, `structural_and_ramp_results_2026-12-23.md` |
| Hybrid load pipelines, pilot | rules plus learned stages | 12 clusters | cluster; 95% interval | threshold defect found later; recall claim withdrawn, ranking results stand | `hybrid_batch_results_2026-12-23.md` |
| Hybrid follow-up (current) | the same at comparable operating points | 22 of 23 long tables, three seeds | cluster; average precision, matched-rate recall | one dataset failed in two arms; nine contrasts, no correction | `hybrid_followup_results_2026-12-24.md` |
| Isolated cost, second campaign (current) | seconds, memory, latency | 6 tables, 612 runs, one Apple M4, one thread | run; medians and quartiles | 7 runs flagged | `isolated_cost_results_2026-12-24.md` |
| Principal-component noise (current) | which stored runs carry no signal | 826 stored runs | run | 32 noise runs; defaults unchanged | `pca_degeneracy_2026-12-24.md` |
| Archived development studies | method development | synthetic generators, a 152-table pool | varies | not on the registered corpus; no per-row scores kept | `05_appendix.tex`, `verification/evidence/` |

Software validation (the unit executor on synthetic fixtures, platform tests) is engineering
evidence and is not listed here.

## Superseded readings and the current one

| Earlier reading | Current authoritative reading |
|---|---|
| hybrid pilot: higher recall for hybrid pipelines | hybrid follow-up: mostly a threshold defect; no advantage at matched 5% false alerts |
| isolated cost of 2026-12-21 and loaded-machine timings | second isolated campaign; earlier figures indicative |
| first descriptor-stability report | amended report |
| pilot rule version 1 | rule version 2 rerun and merged replay |

The earlier documents are kept unchanged.

## Raw evidence

`scientific-artifacts/` beside the repository, with `MANIFEST*.sha256` files; verify with
`make-manifest.sh verify`. It is private and is not in the repository.
