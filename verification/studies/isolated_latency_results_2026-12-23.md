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
