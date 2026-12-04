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
