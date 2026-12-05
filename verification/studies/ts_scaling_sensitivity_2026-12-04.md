# Study S1: P-TS per-series scaling sensitivity (registered before execution, 2026-12-04)

Purpose `sensitivity`; evidence class exploratory. Not a confirmatory study.

## Question

The pilot builds P-TS window features (mean, std, min, max, slope, mean absolute difference) for every (series, window) and
pools them across series without scaling. A 6 SD level shift of a low-variance series can then sit inside the pooled spread of
a high-variance series, and pooled ZScore/IQR/ML scorers rank windows by raw magnitude. Does per-series scaling change the
detector-family contrast on the same data, the same seeds and the same operator?

## Design

- Populations: the four pilot P-TS clusters (`ea_hydrology`, `eia_petroleum_spot_prices`, `melbourne_pedestrian`,
  `nasa_omni_near_earth_solar_wind`), all already pilot-exposed; panel and exposure ledger in this directory's evidence folder.
- Arm: registered P-TS operator (6 SD level shift on whole windows, rule v2 fallback), preprocessing `series_scaled`: each
  series is centred and scaled with the mean and standard deviation of its own **training** partition only (constant or empty
  series get scale 1, missing values are ignored in the fit). Validation and test values never enter the fit.
- Seeds, budget (1 percent), positives rule and detectors are identical to the pilot, so each participation is paired with its
  pilot run. 4 participations x 9 detectors = 36 runs.
- Standing decision made before seeing S1 outcomes: `series_scaled` is the P-TS preprocessing of every later study, because
  fitting scale on training data only removes a cross-series scale confound by construction; S1 quantifies the effect on the
  pilot and is not used to choose between preprocessings.

## Analysis (descriptive; n = 4 clusters)

Per cluster and detector: recall pooled vs scaled and their difference; family means (rule {zscore, iqr}, classical ML) and
the family contrast D_c under both preprocessings; detectors whose recall changes by more than 0.1 are listed. No
test statistic is claimed at n = 4.

## Results (executed 2026-12-04, 36 of 36 runs completed, no failure or timeout)

Evidence: `experiments/results/ts_scaling_sensitivity_2026-12-04` (local run directories; not tracked) and
`verification/evidence/ts-scaling-sensitivity-2026-12-04/results_summary.json` (per-detector recall, pooled and scaled).
Contrast D_c = rule-family mean recall minus classical-ML-family mean recall, computed on the ML detectors present under both
preprocessings (all seven here).

| cluster | k | D pooled | D scaled | detectors with recall change above 0.1 |
|---|---|---|---|---|
| ea_hydrology | 10 | 0.257 | 0.257 | none |
| eia_petroleum_spot_prices | 17 | -0.143 | -0.114 | lof (0.35 to 0.55) |
| melbourne_pedestrian | 976 | 0.194 | 0.086 | 8 of 9 detectors, all falling |
| nasa_omni_near_earth_solar_wind | 512 | -0.090 | 0.190 | ecod, hbos, iqr, knn, lof, zscore, all rising |

Unweighted mean over the four clusters: 0.055 pooled, 0.105 scaled. This is descriptive with n = 4; no interval or test is
reported and the numbers are not a rule-versus-ML finding.

Observations that are supported by the run data:

- Per-series scaling changes individual detector recall substantially on the two large P-TS clusters, in opposite directions:
  on melbourne_pedestrian recall of almost every detector falls (for example zscore 0.459 to 0.163), on
  nasa_omni_near_earth_solar_wind it rises (hbos 0.078 to 0.574). The pooled representation is therefore not a neutral
  baseline: it favours or penalises detectors depending on how the series scales compare.
- The sign of the family contrast changes for nasa_omni_near_earth_solar_wind (from -0.090 to 0.190), so the P-TS part of the
  pilot contrast is sensitive to the preprocessing in at least one of four clusters.
- ea_hydrology (k = 10, positives 20) is unchanged, which is expected when the positive ceiling and a single series dominate.

Consequence for later studies (as registered before the run): `series_scaled` is the P-TS preprocessing. The pilot
pooled-scale results remain as reported and are not replaced.

## Pairing verification (2026-12-04)

For all 36 detector runs the pooled pilot run (original or rule-v2 rerun, whichever completed) and the scaled run carry the same
derived seed, the same `k` and positive count, the same number of scored units and an identical set of injected ground-truth
units; the only difference is the preprocessing. The contrast between arms is therefore a within-participation paired
difference on identical fault instances. The scaler is fitted on the training partition only (pinned by
`research/tests/test_operators.py`), so no validation or test value reaches the fit. Runtime and memory were not analysed here.
