# Natural-class evaluation on IBM Cloud Console telemetry (exploratory protocol, not run)

Follows the chronological protocol of `EVIDENCE_CLASSES_AND_TEMPORAL_PROTOCOLS_2026-12-20.md`, section 3. Nothing was downloaded beyond the label file and the record metadata. A run needs the dataset registered with its digests and licence, unit approval, a bound authorization record, the lifted freeze and an independent backup.

- Data: `pivoted_data_all.parquet` of [Zenodo record 14062900](https://zenodo.org/records/14062900) v1.0 (CC BY 4.0), 39,365 five-minute intervals.
- Labels: the 25 producer windows of `anomaly_windows.csv`, used as given; an interval is positive if it overlaps a window. The authors note imprecise times and unlabelled abnormalities, so false alerts are an upper bound.
- Split by time: first 60% fit, next 20% threshold (0.99 quantile of validation scores), last 20% evaluation. By the window dates, 7 of 25 windows fall after 2024-05-01; the exact block limits must be computed from the data before the run.
- Features: 117,448 columns are too many for this engine. Select before reading labels: columns with less than 50% missing in the fit block, then the 500 with the largest variance of the standardized fit block. The selection uses the fit block only.
- Detectors: z-score, IQR, isolation forest, k-nearest neighbours, autoencoder.
- Metrics: windows detected, time to first alert per window, false alerts at the budget, average precision. One dataset, so no interval over datasets and no family claim.
- Claim limit: detection of this producer's marked operational anomalies on this one system. Not an ETL data fault, not evidence about other pipelines.
