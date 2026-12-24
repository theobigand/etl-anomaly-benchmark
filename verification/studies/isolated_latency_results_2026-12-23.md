# Isolated latency campaign: results (2026-12-23)

Protocol: `docs/roadmap/ISOLATED_LATENCY_PROTOCOL_2026-12-23.md`. All 80 planned runs completed; none failed. **32 of 80 runs (20 of the 60 measured ones) are flagged unstable**: the calibration time moved or the load afterwards exceeded the limit, with the owner's desktop applications running. Several cells show two latency levels about four times apart; the cause was not established. Read these figures as orders of magnitude, not as detector rankings.

| Dataset | Mode | Detector | Unstable | Fit s | p50 ms per row [range] | p99 ms | Rows per second |
|---|---|---|---|---|---|---|---|
| ibm | micro_batch | autoencoder | 0 of 3 | 4.93 | 0.0175 [0.0174, 0.018] | 0.0184 | 56,602 |
| ibm | micro_batch | iforest | 1 of 3 | 0.70 | 0.0269 [0.0265, 0.105] | 0.0281 | 36,733 |
| ibm | micro_batch | knn | 0 of 3 | 1.98 | 0.0682 [0.0675, 0.0714] | 0.0697 | 14,606 |
| ibm | micro_batch | running_zscore | 1 of 3 | 0.07 | 0.0141 [0.014, 0.058] | 0.0148 | 71,051 |
| ibm | micro_batch | zscore | 1 of 3 | 0.05 | 0.0204 [0.0197, 0.112] | 0.0209 | 49,269 |
| ibm | stream | autoencoder | 0 of 3 | 4.92 | 4.43 [4.4, 4.45] | 5.46 | 213 |
| ibm | stream | iforest | 2 of 3 | 1.54 | 23.5 [6.57, 25] | 49.3 | 38 |
| ibm | stream | knn | 2 of 3 | 4.79 | 18.8 [5.4, 19.9] | 40.2 | 48 |
| ibm | stream | running_zscore | 2 of 3 | 0.16 | 13.2 [3.74, 13.7] | 32.8 | 68 |
| ibm | stream | zscore | 2 of 3 | 0.20 | 20.5 [5.41, 22.7] | 89.6 | 43 |
| metropt3 | micro_batch | autoencoder | 1 of 3 | 0.76 | 0.0042 [0.004, 0.0144] | 0.0044 | 241,553 |
| metropt3 | micro_batch | iforest | 1 of 3 | 0.34 | 0.0138 [0.0136, 0.0468] | 0.0152 | 72,685 |
| metropt3 | micro_batch | knn | 1 of 3 | 1.94 | 0.0729 [0.0265, 0.109] | 0.075 | 16,113 |
| metropt3 | micro_batch | running_zscore | 1 of 3 | 0.08 | 0.0095 [0.0026, 0.0278] | 0.0149 | 86,740 |
| metropt3 | micro_batch | zscore | 0 of 3 | 0.01 | 0.0047 [0.0044, 0.0169] | 0.0056 | 212,568 |
| metropt3 | stream | autoencoder | 2 of 3 | 2.28 | 3.84 [1.02, 3.86] | 7.35 | 244 |
| metropt3 | stream | iforest | 0 of 3 | 0.35 | 3.12 [3.11, 3.13] | 3.58 | 318 |
| metropt3 | stream | knn | 1 of 3 | 0.78 | 1.18 [1.17, 4.15] | 1.35 | 840 |
| metropt3 | stream | running_zscore | 1 of 3 | 0.07 | 2.4 [0.695, 2.43] | 5 | 392 |
| metropt3 | stream | zscore | 1 of 3 | 0.03 | 4.22 [1.18, 4.31] | 8.79 | 224 |

What holds despite the instability: scoring in daily micro-batches costs well under 0.2 ms per row for every detector; scoring one row at a time costs from about 1 to about 25 ms per row, because each call pays the fixed overhead. Both are far below the five-minute arrival interval of these datasets.

Peak resident memory is recorded in `verification/evidence/isolated-latency-2026-12-23/summary.json`. It includes loading the dataset file, so it is not the detector's memory and is not tabulated. Separate fit and score memory, queueing delay and more than one thread were not measured.

## Repeat on a quieter machine (2026-12-23, second campaign)

Same protocol and plan, other agent sessions holding their heavy work. 80 runs, none failed,
7 flagged unstable (32 before). The first campaign above is kept. Figures:
`verification/evidence/isolated-latency-2026-12-23b/summary.json`.

| Dataset | Mode | Detector | Unstable | Fit s | p50 ms per row [range] | p99 ms | Rows per second |
|---|---|---|---|---|---|---|---|
| ibm | micro_batch | autoencoder | 0 of 3 | 4.94 | 0.0195 [0.0178, 0.0204] | 0.0202 | 51,605 |
| ibm | micro_batch | iforest | 0 of 3 | 0.64 | 0.027 [0.0262, 0.0296] | 0.0286 | 37,036 |
| ibm | micro_batch | knn | 0 of 3 | 1.99 | 0.0681 [0.0676, 0.0682] | 0.069 | 14,668 |
| ibm | micro_batch | running_zscore | 1 of 3 | 0.07 | 0.0146 [0.0137, 0.0149] | 0.0154 | 67,977 |
| ibm | micro_batch | zscore | 0 of 3 | 0.05 | 0.0211 [0.0196, 0.0219] | 0.0214 | 47,902 |
| ibm | stream | autoencoder | 0 of 3 | 4.93 | 4.4 [4.38, 4.45] | 5.27 | 214 |
| ibm | stream | iforest | 1 of 3 | 0.66 | 6.69 [6.67, 6.92] | 9.05 | 142 |
| ibm | stream | knn | 0 of 3 | 1.97 | 5.33 [5.32, 5.73] | 6.97 | 178 |
| ibm | stream | running_zscore | 1 of 3 | 0.08 | 3.83 [3.82, 4.04] | 4.72 | 241 |
| ibm | stream | zscore | 0 of 3 | 0.05 | 5.47 [5.43, 5.47] | 36.7 | 169 |
| metropt3 | micro_batch | autoencoder | 0 of 3 | 0.75 | 0.004 [0.004, 0.0041] | 0.0043 | 243,773 |
| metropt3 | micro_batch | iforest | 0 of 3 | 0.34 | 0.0132 [0.0132, 0.014] | 0.0142 | 75,812 |
| metropt3 | micro_batch | knn | 0 of 3 | 0.81 | 0.0264 [0.0261, 0.0276] | 0.028 | 45,480 |
| metropt3 | micro_batch | running_zscore | 0 of 3 | 0.03 | 0.0028 [0.0026, 0.0029] | 0.0029 | 358,528 |
| metropt3 | micro_batch | zscore | 0 of 3 | 0.01 | 0.0045 [0.0044, 0.0047] | 0.0048 | 220,521 |
| metropt3 | stream | autoencoder | 0 of 3 | 0.77 | 1.05 [1.03, 1.06] | 1.23 | 928 |
| metropt3 | stream | iforest | 0 of 3 | 0.34 | 3.04 [3.03, 3.12] | 3.43 | 326 |
| metropt3 | stream | knn | 0 of 3 | 0.66 | 1.17 [1.16, 1.21] | 1.25 | 853 |
| metropt3 | stream | running_zscore | 0 of 3 | 0.02 | 0.697 [0.677, 0.706] | 0.764 | 1,402 |
| metropt3 | stream | zscore | 0 of 3 | 0.01 | 1.16 [1.16, 1.19] | 1.39 | 842 |

Scoring in daily micro-batches costs under 0.1 ms per row for every detector; one row at a time
costs about 0.7 to 7 ms at the median (99th percentile up to about 37 ms for the z-score on IBM, in
all three repetitions, cause not established). This is one machine and one thread. Separate fit and
score memory, queueing delay, and the overhead of calibration rules and hybrid pipelines in
isolation were not measured.
