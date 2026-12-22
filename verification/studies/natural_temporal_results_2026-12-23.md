# Multi-dataset chronological, micro-batch and streaming study: results (exploratory)

Registered before any run in `docs/roadmap/NATURAL_BATCH_PROTOCOL_2026-12-23.md` and its two companions; the owner approved the milestone on 2026-12-23. All 2,152 planned arms completed; none failed. Machine-readable results: `verification/evidence/natural-temporal-2026-12-23/report.json`; raw scores in the artifact store, `natural_temporal_2026-12-23/`. Evidence class: naturally annotated operations telemetry. None of the three datasets is ETL data, the datasets are never pooled, and no test or multiplicity adjustment was applied.

## What the results support

1. Performance depends far more on the dataset than on the detector. On MetroPT-3, with raw signals, IQR, the autoencoder and several others rank the failure windows well (ROC area up to 0.99); on IBM no detector's interval for ROC area excludes 0.5 in the primary split, and in the second split most detectors rank below chance; PreDist lies between.
2. The temporal representation has no general effect. It improves PreDist for the autoencoder, Deep SVDD and kNN (paired intervals above zero for average precision), and it lowers the MetroPT-3 ranking of every detector except isolation forest, several of them by a large margin. On IBM the changes are inside wide intervals. Adopting it from one dataset would have been wrong for another.
3. A threshold set on a past block does not keep its false-alert rate. The nominal rate is 0.01; observed shares reach 0.42 (IBM, autoencoder, frozen) and on MetroPT-3 the same rule is so conservative that a detector with ROC area 0.98 recalls 0.01. Periodic refits lower the IBM false alerts and degrade the MetroPT-3 ranking for kNN and the autoencoder.
4. A random split did not inflate results here: on IBM the chronological ROC area is higher than the random one. The two evaluate different rows and failures, so this is not an estimate of leakage.

Limits: IBM and MetroPT-3 are single series (intervals reflect day-to-day variation within them, not new systems); MetroPT-3 has three failures in the evaluation block and its split shares were chosen from failure positions; PreDist has 17 faults from one producer; labels mark windows, not rows.

## Batch, IBM and MetroPT-3

Intervals are 95% moving-block bootstrap over days. Recall / false alerts is at the registered threshold (primary split). The last column is recall when the top 0.5, 1 and 2% of rows are alerted (computed from stored scores).

| Dataset | Detector | Input | Split | AP / chance | ROC area | Recall / false alerts | Recall at 0.5 / 1 / 2% |
|---|---|---|---|---|---|---|---|
| IBM | Autoencoder | raw | primary | 2.12 [0.63, 3.96] | 0.76 [0.10, 0.85] | 0.94 / 0.417 | 0.00 / 0.00 / 0.02 |
| IBM | Autoencoder | raw | second | 0.70 [0.61, 1.01] | 0.35 [0.24, 0.53] |  | 0.00 / 0.00 / 0.00 |
| IBM | Autoencoder | temporal | primary | 1.25 [0.88, 2.64] | 0.63 [0.40, 0.76] | 0.27 / 0.336 | 0.00 / 0.01 / 0.02 |
| IBM | Autoencoder | temporal | second | 0.60 [0.53, 0.90] | 0.25 [0.11, 0.49] |  | 0.00 / 0.00 / 0.00 |
| IBM | Deep SVDD | raw | primary | 3.89 [0.77, 10.57] | 0.78 [0.26, 0.90] | 0.67 / 0.245 | 0.02 / 0.04 / 0.07 |
| IBM | Deep SVDD | raw | second | 0.91 [0.62, 2.49] | 0.43 [0.25, 0.74] |  | 0.00 / 0.00 / 0.00 |
| IBM | Deep SVDD | temporal | primary | 1.55 [0.90, 3.08] | 0.67 [0.36, 0.79] | 0.13 / 0.101 | 0.00 / 0.01 / 0.01 |
| IBM | Deep SVDD | temporal | second | 0.95 [0.65, 3.68] | 0.45 [0.26, 0.79] |  | 0.00 / 0.01 / 0.01 |
| IBM | Isolation forest | raw | primary | 1.43 [0.68, 3.59] | 0.65 [0.17, 0.75] | 0.17 / 0.146 | 0.00 / 0.01 / 0.03 |
| IBM | Isolation forest | raw | second | 0.81 [0.65, 1.33] | 0.40 [0.29, 0.58] |  | 0.00 / 0.01 / 0.01 |
| IBM | Isolation forest | temporal | primary | 1.64 [0.81, 2.98] | 0.70 [0.31, 0.79] | 0.45 / 0.282 | 0.00 / 0.00 / 0.01 |
| IBM | Isolation forest | temporal | second | 0.87 [0.63, 1.90] | 0.43 [0.27, 0.67] |  | 0.00 / 0.01 / 0.01 |
| IBM | IQR | raw | primary | 1.37 [0.67, 2.61] | 0.54 [0.19, 0.62] | 0.15 / 0.041 | 0.00 / 0.00 / 0.06 |
| IBM | IQR | raw | second | 0.89 [0.76, 1.55] | 0.42 [0.38, 0.47] |  | 0.00 / 0.01 / 0.04 |
| IBM | IQR | temporal | primary | 0.97 [0.76, 1.44] | 0.52 [0.26, 0.64] | 0.00 / 0.007 | 0.00 / 0.00 / 0.00 |
| IBM | IQR | temporal | second | 0.80 [0.62, 4.23] | 0.39 [0.24, 0.72] |  | 0.00 / 0.00 / 0.00 |
| IBM | kNN | raw | primary | 1.70 [0.72, 3.34] | 0.72 [0.23, 0.82] | 0.64 / 0.310 | 0.00 / 0.00 / 0.01 |
| IBM | kNN | raw | second | 0.82 [0.66, 1.24] | 0.42 [0.30, 0.63] |  | 0.00 / 0.00 / 0.00 |
| IBM | kNN | temporal | primary | 1.17 [0.82, 2.38] | 0.61 [0.34, 0.74] | 0.14 / 0.237 | 0.00 / 0.00 / 0.02 |
| IBM | kNN | temporal | second | 0.78 [0.62, 1.14] | 0.42 [0.26, 0.59] |  | 0.00 / 0.00 / 0.01 |
| IBM | z-score | raw | primary | 1.02 [0.85, 1.45] | 0.56 [0.29, 0.63] | 0.00 / 0.040 | 0.00 / 0.00 / 0.00 |
| IBM | z-score | raw | second | 0.86 [0.72, 1.41] | 0.41 [0.32, 0.53] |  | 0.00 / 0.00 / 0.01 |
| IBM | z-score | temporal | primary | 1.00 [0.79, 2.20] | 0.52 [0.34, 0.64] | 0.07 / 0.097 | 0.00 / 0.01 / 0.02 |
| IBM | z-score | temporal | second | 0.86 [0.68, 1.43] | 0.46 [0.32, 0.62] |  | 0.00 / 0.01 / 0.01 |
| MetroPT-3 | Autoencoder | raw | primary | 24.25 [10.22, 75.75] | 0.98 [0.93, 1.00] | 0.00 / 0.001 | 0.15 / 0.31 / 0.53 |
| MetroPT-3 | Autoencoder | raw | second | 19.48 [9.67, 47.38] | 0.98 [0.94, 0.99] |  | 0.01 / 0.18 / 0.48 |
| MetroPT-3 | Autoencoder | temporal | primary | 1.61 [1.25, 2.14] | 0.71 [0.62, 0.79] | 0.00 / 0.061 | 0.00 / 0.00 / 0.00 |
| MetroPT-3 | Autoencoder | temporal | second | 2.09 [1.47, 3.08] | 0.78 [0.68, 0.85] |  | 0.00 / 0.00 / 0.00 |
| MetroPT-3 | Deep SVDD | raw | primary | 4.56 [2.52, 9.35] | 0.85 [0.77, 0.90] | 0.00 / 0.002 | 0.01 / 0.01 / 0.05 |
| MetroPT-3 | Deep SVDD | raw | second | 8.39 [4.73, 15.83] | 0.92 [0.86, 0.95] |  | 0.01 / 0.05 / 0.14 |
| MetroPT-3 | Deep SVDD | temporal | primary | 1.54 [1.22, 2.04] | 0.70 [0.61, 0.77] | 0.00 / 0.126 | 0.00 / 0.00 / 0.00 |
| MetroPT-3 | Deep SVDD | temporal | second | 2.11 [1.38, 3.05] | 0.78 [0.65, 0.85] |  | 0.00 / 0.00 / 0.00 |
| MetroPT-3 | Isolation forest | raw | primary | 7.95 [5.15, 18.05] | 0.95 [0.92, 0.98] | 0.11 / 0.032 | 0.03 / 0.05 / 0.07 |
| MetroPT-3 | Isolation forest | raw | second | 14.32 [8.88, 30.31] | 0.97 [0.95, 0.99] |  | 0.05 / 0.11 / 0.24 |
| MetroPT-3 | Isolation forest | temporal | primary | 12.19 [6.64, 29.17] | 0.97 [0.94, 0.99] | 0.23 / 0.015 | 0.06 / 0.13 / 0.25 |
| MetroPT-3 | Isolation forest | temporal | second | 21.14 [11.60, 50.38] | 0.99 [0.97, 1.00] |  | 0.08 / 0.21 / 0.46 |
| MetroPT-3 | IQR | raw | primary | 26.49 [11.09, 84.27] | 0.99 [0.95, 1.00] | 0.00 / 0.000 | 0.16 / 0.33 / 0.55 |
| MetroPT-3 | IQR | raw | second | 21.85 [10.64, 59.18] | 0.99 [0.95, 1.00] |  | 0.01 / 0.22 / 0.53 |
| MetroPT-3 | IQR | temporal | primary | 0.92 [0.81, 1.07] | 0.47 [0.40, 0.51] | 0.00 / 0.005 | 0.00 / 0.00 / 0.00 |
| MetroPT-3 | IQR | temporal | second | 0.97 [0.84, 1.08] | 0.50 [0.42, 0.54] |  | 0.00 / 0.00 / 0.00 |
| MetroPT-3 | kNN | raw | primary | 7.25 [4.66, 14.05] | 0.95 [0.91, 0.98] | 0.01 / 0.014 | 0.01 / 0.01 / 0.04 |
| MetroPT-3 | kNN | raw | second | 15.78 [8.29, 33.07] | 0.98 [0.94, 0.99] |  | 0.01 / 0.12 / 0.43 |
| MetroPT-3 | kNN | temporal | primary | 1.53 [1.20, 2.01] | 0.69 [0.60, 0.77] | 0.00 / 0.029 | 0.00 / 0.00 / 0.00 |
| MetroPT-3 | kNN | temporal | second | 2.14 [1.55, 3.20] | 0.79 [0.70, 0.86] |  | 0.00 / 0.00 / 0.00 |
| MetroPT-3 | z-score | raw | primary | 2.24 [1.68, 7.42] | 0.78 [0.70, 0.85] | 0.03 / 0.007 | 0.03 / 0.03 / 0.03 |
| MetroPT-3 | z-score | raw | second | 16.01 [10.10, 30.43] | 0.97 [0.90, 0.99] |  | 0.03 / 0.03 / 0.36 |
| MetroPT-3 | z-score | temporal | primary | 1.44 [1.13, 1.88] | 0.67 [0.58, 0.75] | 0.00 / 0.181 | 0.00 / 0.00 / 0.00 |
| MetroPT-3 | z-score | temporal | second | 1.99 [1.44, 2.89] | 0.77 [0.68, 0.84] |  | 0.00 / 0.00 / 0.00 |

Temporal minus raw, ROC area, primary split (single series, no interval):

| Dataset | Detector | Metric | Difference |
|---|---|---|---|
| IBM | Autoencoder | auroc | -0.07 |
| IBM | Deep SVDD | auroc | -0.02 |
| IBM | Isolation forest | auroc | +0.01 |
| IBM | IQR | auroc | -0.01 |
| IBM | kNN | auroc | -0.04 |
| IBM | z-score | auroc | +0.01 |
| MetroPT-3 | Autoencoder | auroc | -0.14 |
| MetroPT-3 | Deep SVDD | auroc | -0.12 |
| MetroPT-3 | Isolation forest | auroc | +0.02 |
| MetroPT-3 | IQR | auroc | -0.34 |
| MetroPT-3 | kNN | auroc | -0.22 |
| MetroPT-3 | z-score | auroc | -0.12 |

## Batch, PreDist (mean over 17 substations, bootstrap over substations)

| Detector | Input | AP / chance | ROC area | Recall | False-alert share | Faults with an alert |
|---|---|---|---|---|---|---|
| Autoencoder | raw | 4.43 [3.00, 5.98] | 0.81 [0.73, 0.89] | 0.60 | 0.11 | 1.00 |
| Autoencoder | temporal | 5.22 [3.62, 6.84] | 0.89 [0.83, 0.95] | 0.68 | 0.04 | 1.00 |
| Deep SVDD | raw | 3.61 [2.53, 4.88] | 0.74 [0.66, 0.83] | 0.49 | 0.20 | 1.00 |
| Deep SVDD | temporal | 4.45 [3.04, 5.94] | 0.83 [0.74, 0.91] | 0.60 | 0.08 | 0.88 |
| Isolation forest | raw | 3.72 [2.68, 4.93] | 0.77 [0.71, 0.83] | 0.25 | 0.04 | 0.94 |
| Isolation forest | temporal | 3.69 [2.63, 4.97] | 0.79 [0.72, 0.86] | 0.25 | 0.04 | 1.00 |
| IQR | raw | 4.07 [2.61, 5.63] | 0.75 [0.61, 0.88] | 0.41 | 0.13 | 0.71 |
| IQR | temporal | 4.38 [2.81, 6.05] | 0.80 [0.69, 0.90] | 0.42 | 0.04 | 0.82 |
| kNN | raw | 4.52 [3.08, 6.11] | 0.84 [0.77, 0.91] | 0.64 | 0.25 | 0.94 |
| kNN | temporal | 5.32 [3.71, 6.90] | 0.89 [0.84, 0.94] | 0.64 | 0.14 | 1.00 |
| z-score | raw | 4.77 [3.26, 6.33] | 0.84 [0.71, 0.95] | 0.47 | 0.26 | 0.82 |
| z-score | temporal | 5.08 [3.48, 6.69] | 0.88 [0.78, 0.96] | 0.55 | 0.12 | 0.94 |

A share of faults with at least one alert means little beside a high false-alert share.

False-alert share on the 65 normal periods (42 substations):

| Detector | Input | False-alert share |
|---|---|---|
| Autoencoder | raw | 0.06 [0.04, 0.09] |
| Autoencoder | temporal | 0.06 [0.03, 0.08] |
| Deep SVDD | raw | 0.13 [0.09, 0.17] |
| Deep SVDD | temporal | 0.09 [0.05, 0.13] |
| Isolation forest | raw | 0.02 [0.01, 0.03] |
| Isolation forest | temporal | 0.02 [0.01, 0.03] |
| IQR | raw | 0.07 [0.01, 0.14] |
| IQR | temporal | 0.01 [0.01, 0.02] |
| kNN | raw | 0.11 [0.07, 0.16] |
| kNN | temporal | 0.04 [0.03, 0.07] |
| z-score | raw | 0.23 [0.13, 0.34] |
| z-score | temporal | 0.01 [0.01, 0.02] |

Temporal minus raw, paired by substation:

| Detector | Metric | Difference |
|---|---|---|
| Autoencoder | auroc | 0.08 [0.00, 0.15] |
| Deep SVDD | auroc | 0.08 [0.01, 0.16] |
| Isolation forest | auroc | 0.02 [-0.03, 0.07] |
| IQR | auroc | 0.05 [-0.02, 0.12] |
| kNN | auroc | 0.05 [-0.00, 0.12] |
| z-score | auroc | 0.04 [-0.03, 0.12] |
| Autoencoder | lift | 0.79 [0.36, 1.31] |
| Deep SVDD | lift | 0.84 [0.19, 1.56] |
| Isolation forest | lift | -0.03 [-0.58, 0.48] |
| IQR | lift | 0.31 [-0.25, 0.98] |
| kNN | lift | 0.79 [0.27, 1.42] |
| z-score | lift | 0.30 [-0.04, 0.64] |

## Chronological minus random split (ROC area, raw input)

| Dataset | Detector | Difference |
|---|---|---|
| IBM | Autoencoder | +0.29 |
| IBM | Deep SVDD | +0.26 |
| IBM | Isolation forest | +0.30 |
| IBM | IQR | +0.12 |
| IBM | kNN | +0.26 |
| IBM | z-score | +0.12 |
| MetroPT-3 | Autoencoder | -0.03 |
| MetroPT-3 | Deep SVDD | -0.05 |
| MetroPT-3 | Isolation forest | +0.00 |
| MetroPT-3 | IQR | -0.25 |
| MetroPT-3 | kNN | +0.19 |
| MetroPT-3 | z-score | -0.23 |

## Micro-batch

| Dataset | Detector | State | Recall | False-alert share | ROC area | AP / chance | Refits | p50 ms | p99 ms |
|---|---|---|---|---|---|---|---|---|---|
| IBM | z-score | frozen | 0.00 | 0.040 | 0.56 | 1.02 | 0 | 0.0826 | 0.872 |
| IBM | z-score | periodic | 0.07 | 0.031 | 0.59 | 1.22 | 3 | 0.0658 | 0.161 |
| IBM | Isolation forest | frozen | 0.19 | 0.175 | 0.64 | 1.35 | 0 | 0.0913 | 0.185 |
| IBM | Isolation forest | periodic | 0.21 | 0.095 | 0.72 | 1.91 | 3 | 0.0787 | 0.173 |
| IBM | kNN | frozen | 0.64 | 0.310 | 0.72 | 1.70 | 0 | 0.181 | 0.267 |
| IBM | kNN | periodic | 0.19 | 0.092 | 0.72 | 1.72 | 3 | 0.2 | 0.704 |
| IBM | Autoencoder | frozen | 0.94 | 0.424 | 0.76 | 2.11 | 0 | 0.0617 | 0.16 |
| IBM | Autoencoder | periodic | 0.79 | 0.211 | 0.76 | 2.15 | 3 | 0.05 | 0.116 |
| IBM | running z-score | frozen | 0.00 | 0.040 | 0.56 | 1.02 | 0 | 0.041 | 0.0932 |
| IBM | running z-score | incremental | 0.00 | 0.041 | 0.42 | 0.85 | 0 | 0.0509 | 0.0989 |
| MetroPT-3 | z-score | frozen | 0.03 | 0.007 | 0.78 | 2.24 | 0 | 0.013 | 0.0255 |
| MetroPT-3 | z-score | periodic | 0.03 | 0.008 | 0.79 | 2.21 | 12 | 0.0126 | 0.027 |
| MetroPT-3 | Isolation forest | frozen | 0.13 | 0.017 | 0.95 | 8.45 | 0 | 0.0377 | 0.0777 |
| MetroPT-3 | Isolation forest | periodic | 0.01 | 0.009 | 0.93 | 5.69 | 12 | 0.0346 | 0.0692 |
| MetroPT-3 | kNN | frozen | 0.01 | 0.014 | 0.95 | 7.25 | 0 | 0.0614 | 0.0994 |
| MetroPT-3 | kNN | periodic | 0.02 | 0.069 | 0.77 | 1.99 | 12 | 0.0612 | 0.114 |
| MetroPT-3 | Autoencoder | frozen | 0.01 | 0.000 | 0.98 | 24.96 | 0 | 0.0119 | 0.0253 |
| MetroPT-3 | Autoencoder | periodic | 0.03 | 0.080 | 0.77 | 1.99 | 12 | 0.0133 | 0.0391 |
| MetroPT-3 | running z-score | frozen | 0.03 | 0.007 | 0.78 | 2.24 | 0 | 0.0134 | 0.108 |
| MetroPT-3 | running z-score | incremental | 0.00 | 0.001 | 0.91 | 4.63 | 0 | 0.0084 | 0.0215 |

## Row-by-row streaming

A frozen detector gives the same scores as in micro-batch mode; only latency differs. Latencies were measured on a loaded machine with several runs in parallel and are indicative only.

| Dataset | Detector | State | Recall | False-alert share | ROC area | AP / chance | Refits | p50 ms | p99 ms |
|---|---|---|---|---|---|---|---|---|---|
| IBM | z-score | frozen | 0.00 | 0.040 | 0.56 | 1.02 | 0 | 16.5 | 44.9 |
| IBM | z-score | periodic | 0.07 | 0.031 | 0.59 | 1.22 | 3 | 14.1 | 41.5 |
| IBM | Isolation forest | frozen | 0.19 | 0.175 | 0.64 | 1.35 | 0 | 13 | 23.3 |
| IBM | Isolation forest | periodic | 0.21 | 0.095 | 0.72 | 1.91 | 3 | 12.8 | 22 |
| IBM | kNN | frozen | 0.64 | 0.310 | 0.72 | 1.70 | 0 | 10.1 | 17.9 |
| IBM | kNN | periodic | 0.19 | 0.092 | 0.72 | 1.72 | 3 | 9.88 | 17.1 |
| IBM | Autoencoder | frozen | 0.94 | 0.424 | 0.76 | 2.11 | 0 | 9.95 | 18.8 |
| IBM | Autoencoder | periodic | 0.79 | 0.211 | 0.76 | 2.15 | 3 | 8.55 | 19.3 |
| IBM | running z-score | frozen | 0.00 | 0.040 | 0.56 | 1.02 | 0 | 6.38 | 9.19 |
| IBM | running z-score | incremental | 0.00 | 0.040 | 0.42 | 0.85 | 0 | 6.61 | 11.7 |
| MetroPT-3 | z-score | frozen | 0.03 | 0.007 | 0.78 | 2.24 | 0 | 3.4 | 6.15 |
| MetroPT-3 | z-score | periodic | 0.03 | 0.008 | 0.79 | 2.21 | 12 | 3.02 | 6.69 |
| MetroPT-3 | Isolation forest | frozen | 0.13 | 0.017 | 0.95 | 8.45 | 0 | 9.41 | 22.8 |
| MetroPT-3 | Isolation forest | periodic | 0.01 | 0.009 | 0.93 | 5.69 | 12 | 12.6 | 32.8 |
| MetroPT-3 | kNN | frozen | 0.01 | 0.014 | 0.95 | 7.25 | 0 | 6.21 | 21.5 |
| MetroPT-3 | kNN | periodic | 0.02 | 0.069 | 0.77 | 1.99 | 12 | 5.35 | 16 |
| MetroPT-3 | Autoencoder | frozen | 0.01 | 0.000 | 0.98 | 24.96 | 0 | 4.53 | 13.9 |
| MetroPT-3 | Autoencoder | periodic | 0.03 | 0.080 | 0.77 | 1.99 | 12 | 3.81 | 7.34 |
| MetroPT-3 | running z-score | frozen | 0.03 | 0.007 | 0.78 | 2.24 | 0 | 1.64 | 4.61 |
| MetroPT-3 | running z-score | incremental | 0.00 | 0.001 | 0.91 | 4.45 | 0 | 1.41 | 3.37 |
