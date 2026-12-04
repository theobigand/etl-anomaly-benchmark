# Injection rule v2: verification and separate analyses (2026-12-04)

Evidence class: pilot, exploratory. Amended results are **not** prospectively registered under the original protocol; they are a
post-launch, structurally motivated amendment, reported as a separate stratum.

## Verified facts (from attempt records, result artifacts and Git chronology)

| Question | Finding |
|---|---|
| Chronology | Original campaign launched about 14:37 (launch exposure registered `799b811c`); rule registered `d8c6c8ed` 15:01 while that campaign was still running; original campaign finished 15:40; executor change `c3eb8d18` 15:41:15; rerun 15:41 to 16:04. Registration precedes all rerun execution. |
| Basis of the amendment | Structural. In every qualifying cell all detectors failed `injection_effective` (5 participations, 44 attempts); no cell had mixed outcomes. The check depends on the seeded draw, shared by all detectors, not on any score. |
| Disclosure | Recall values of early runs had been printed to the operator before registration; no design choice used them. |
| Uniform rule | Yes: one engine change for P-TAB, P-TS and P-SEQ. A draw whose units are all effective is kept unchanged; otherwise the same number of units is redrawn with the same seed among effective units. |
| Inclusion | All 5 `injection_effective` participations were rerun, all detectors. No participation was rerun for another reason. Two additional participations that had succeeded (`ccin2p3_slurm` P-TAB, `ea_hydrology` P-TS) were rerun as a consistency check. |
| Fault semantics | The operator is unchanged (x10 on one column; 6 SD level shift; adjacent swap). v1 could draw a zero or missing cell, where x10 is not a fault; v2 restricts labelled units to units on which the operator acts. For cells that v1 completed the draw is identical by construction. |
| Positive prevalence and budget | Unchanged rule: k = floor(0.01 x units scored), positives = max(20, k). Rerun cells: positives = k in the 4 P-TAB/P-TS cells (e.g. 976/976, 125/125) and 20 with k = 14 for `fin_institute_nl` P-SEQ. Alert budget k per participation as before. |
| Same estimand? | Same operator and metric. The amended cells condition on units where the operator has effect, which is the stated meaning of the operator; they are a different stratum (datasets with many zero or missing cells), so the combined mean is a mixture of strata, not one homogeneous campaign. |
| Original attempts kept | Yes: 223 original attempts and the rerun's 62 attempts are separate `attempts.jsonl` files; the merged view is symlinks. |
| Consistency reruns | 18 runs of `ccin2p3_slurm` P-TAB and `ea_hydrology` P-TS: recall and ground truth identical to the originals (checked file by file). Only two cells were rechecked; for the other cells identity follows from the rule (all drawn units effective), not from a rerun. |

## Separate analyses (independent reproduction from `result.json`, no import of `pilot_analysis.py`)

| Analysis | Clusters | Mean difference (rule - ML) | SD | t 95% CI | Sign-flip p |
|---|---:|---:|---:|---:|---:|
| 1. Original rule only | 11 | 0.0779 | 0.171 | -0.037 to 0.193 | 0.166 |
| 2. Amended rule only (4 recovered clusters) | 4 | -0.049 | descriptive only | n too small | n/a |
| 3. Combined (original + amended) | 15 | 0.0441 | 0.181 | -0.056 to 0.145 | 0.364 |
| 4. Combined, fixed ML membership | 15 | 0.0441 | 0.181 | -0.056 to 0.145 | 0.364 |

Cluster-bootstrap 95% CI of the combined estimate (-0.043, 0.134), leave-one-curator-out range 0.0075 to 0.0682, 13 curators.
Fixed membership equals the free analysis because the same seven ML detectors completed in every primary participation.

The four recovered clusters (`melbourne_pedestrian` +0.194, `nasa_omni_near_earth_solar_wind` -0.090, `nih_research_grants`
-0.293, `us_treasury_dts` -0.007) are the datasets with many zero or missing cells; they pull the mean down and widen the SD
(0.171 to 0.181). Combination is defensible only as exploratory description; the sample size for D-15 uses the combined 15
clusters because it is the larger sample; the original-only SD (0.171, n = 11) is a smaller sample with a larger planning ratio and
was not used for sizing.
