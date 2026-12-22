# Natural-class evaluation on IBM Cloud Console telemetry (exploratory protocol, not run)

Follows the chronological protocol of `EVIDENCE_CLASSES_AND_TEMPORAL_PROTOCOLS_2026-12-20.md`, section 3. Nothing was downloaded beyond the label file and the record metadata. A run needs the dataset registered with its digests and licence, unit approval, a bound authorization record, the lifted freeze and an independent backup.

- Data: `pivoted_data_all.parquet` of [Zenodo record 14062900](https://zenodo.org/records/14062900) v1.0 (CC BY 4.0), 39,365 five-minute intervals.
- Labels: the 25 producer windows of `anomaly_windows.csv`, used as given; an interval is positive if it overlaps a window. The authors note imprecise times and unlabelled abnormalities, so false alerts are an upper bound.
- Split by time: first 60% fit, next 20% threshold (0.99 quantile of validation scores), last 20% evaluation. By the window dates, 7 of 25 windows fall after 2024-05-01; the exact block limits must be computed from the data before the run.
- Features: 117,448 columns are too many for this engine. Select before reading labels: columns with less than 50% missing in the fit block, then the 500 with the largest variance of the standardized fit block. The selection uses the fit block only.
- Detectors: z-score, IQR, isolation forest, k-nearest neighbours, autoencoder.
- Metrics: windows detected, time to first alert per window, false alerts at the budget, average precision. One dataset, so no interval over datasets and no family claim.
- Claim limit: detection of this producer's marked operational anomalies on this one system. Not an ETL data fault, not evidence about other pipelines.

## Amendment of 2026-12-22, before any run

Registered with `research/unit_telemetry.py`; no detector had been fitted and no result existed. The files had been downloaded and their digests checked; the schema and the time column had been read.

- **Time semantics.** `interval_start` is epoch seconds in UTC, strictly increasing from 2024-01-22 to 2024-06-07, with 13 gaps longer than five minutes. Window times carry their own offsets and are converted to UTC. An interval `[t, t+300 s)` is positive when it overlaps a window.
- **Features.** The first rule (largest variance of the standardized fit block) was meaningless, since standardized columns all have variance 1. Replaced by: the 500 non-constant columns observed most often in the first half of the record, which lies inside the fit block of every partition, ties by name. No label is used. (Wording corrected after the run: it first said "the fit block"; the code always read the first half.)
- **Arms** (65): z-score, IQR, isolation forest, k-nearest neighbours and autoencoder (three seeds for the two seeded ones): one-batch frozen scoring on three chronological partitions (60/20/20, 50/20/30, 70/15/15) and on a random split of the same rows; daily micro-batches frozen, refit weekly, and refit on a drift alarm. A running z-score, frozen and incremental, is the only incremental detector.
- **Threshold.** 0.99 quantile of the validation block's scores.
- **Events** are contiguous runs of positive intervals, so overlapping producer windows count once.
- **Reading.** One system: no interval over datasets and no detector ranking claim. Failed arms stay listed.
