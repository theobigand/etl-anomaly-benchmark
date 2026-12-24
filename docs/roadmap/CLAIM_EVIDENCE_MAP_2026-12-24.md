# Claim-to-evidence map (2026-12-24)

The key claims of the manuscript, with the record each rests on. All results are exploratory. Records
are under `verification/studies/` unless a path is given; figures in the manuscript are generated from
stored results (`paper/gen/`), and tests compare them.

| Claim | Where it is made | Record | What limits it |
|---|---|---|---|
| Which family is ahead changes with average against best member | abstract, first question | `exploratory_e5_results`, `exploratory_e6_neural_results`, `exploratory_e10_factorial_results` | chosen after seeing results; best member is optimistic |
| Domain rules lead by a wide margin when they read the clean table | abstract, first question | `rules_versus_models_results` | six tables; information no other method has, so an upper bound |
| Neural detectors are ahead on the tables of two studies; bounded tuning changes little | first question, answers table | `exploratory_e6_neural_results`, `exploratory_e10_factorial_results`, `exploratory_e7_tuning_results`, `exploratory_e9_tuned_neural_results` | those tables only; default or small label-free search |
| Selection from table descriptors and score combination show no gain | first question | `exploratory_x1_results`, `combination_results`, `exploratory_fusion_f1_results` | for the designs tried; no proof none works |
| The generator of a fault changes recall and can change the leading family | abstract, second question | `mechanism_sensitivity_results`, `robustness_extension_results` | injected faults, design severities |
| Ramps are harder than steps; structural constraints are exact for what they declare | second question | `structural_and_ramp_results`, `duplicate_detection_results` | exactness holds by construction |
| Time-ordered thresholds miss their nominal false-alert share; recalibration lowers false alerts and recall | third question | `calibration_results`, `temporal_quality_results`, `natural_temporal_results` | three telemetry and sensor sources, none annotated ETL data; kept separate |
| No hybrid pipeline is ahead at an equal false-alert rate | third question | `hybrid_batch_results`, `hybrid_followup_results` (corrects the pilot) | three datasets; separate alert channels untested |
| Rules and light detectors cost least | fourth question, cost table | `isolated_cost_results_2026-12-24` | one Apple M4 laptop, one thread; end-to-end seconds |
| 32 of 826 stored principal-component runs were rounding noise; headline contrasts hold none | limitations | `pca_degeneracy_2026-12-24`, `verification/evidence/pca-degeneracy-2026-12-24/` | studies that kept no scores cannot be checked |
| No detector family is shown superior; nothing is confirmed | abstract, conclusion | `docs/roadmap/EXPLORATORY_EVIDENCE_BASELINE_2026-12-24.md`, `docs/roadmap/CONFIRMATORY_DECISION_BRIEF_2026-12-24.md` | confirmatory reserve unopened |

The appendix "Study-by-Study Record" reports each study; this map covers the conclusions, not every
number. It was checked against the study notes by reading them, not by rerunning the studies.
