# IBM Cloud Console telemetry: chronological evaluation (exploratory, 2026-12-22)

Protocol and amendment: `docs/roadmap/NATURAL_TELEMETRY_PROTOCOL_2026-12-22.md`, registered before any fit. Evidence class: naturally annotated operations telemetry from one system; not ETL data, not data-quality faults. Data: `verification/evidence/ibm-telemetry-2026-12-22/results.json`; scores in `scientific-artifacts/ibm_telemetry_2026-12-22/`. 65 of 65 arms completed. The run was stopped once and resumed at a later commit that only computes the drift distance faster (identical values, tested); finished arms were kept.

## Data as evaluated

39,365 five-minute intervals, 500 columns chosen from the fit block without labels. Registered split: 7,873 evaluation intervals, 107 positive (1.36%), 5 events (contiguous positive runs).

## Result: the producer's anomalies are barely separable with these features

| Reading (registered 60/20/20 split, one batch) | Value |
|---|---|
| Average precision, all detectors | at most 0.035 against a positive share of 0.014 |
| Best ROC area | 0.78 (autoencoder) |
| Recall / false-alert share | autoencoder 0.15 / 0.12; isolation forest 0.12 / 0.13; k-nearest neighbours 0.06 / 0.09; z-score 0.03 / 0.09 |
| Events with at least one alert | 2 of 5 for most detectors |

- Recall is close to the false-alert share: most alerts and most hits would be expected from alerting at that rate.
- The false-alert share is several times the 1% the threshold was set for, because the evaluation block differs from the validation block.
- The partition matters: with 50/20/30 the ROC area of isolation forest, the z-score and k-nearest neighbours falls below 0.5.
- A random split reports about 1% recall at 1% false alerts: here it does not flatter the detectors, it shows nothing to flatter.
- Weekly refits lower false alerts (autoencoder 0.12 to 0.03) and recall with them (0.15 to 0.03). The drift monitor raised no alarm in any arm, so the drift-triggered arms equal the frozen ones: with 500 columns, the largest distance over columns has a very high baseline.
- The incremental running z-score lowers false alerts (0.09 to 0.03) at equal recall.

## What this does and does not show

It shows that the chronological, micro-batch and adaptation paths run on naturally annotated data with honest denominators, and that this feature selection with these unsupervised detectors does not find the producer's marked windows. It does not show that the anomalies are undetectable: features chosen by coverage, five-minute rows without history features and one threshold rule are all strong restrictions. The producers note imprecise window times and unlabelled abnormalities. No detector ranking is claimed from one system.
