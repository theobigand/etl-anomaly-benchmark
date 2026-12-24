# Isolated computational cost, second campaign: results (2026-12-24)

Exploratory measurement of seconds, latency and memory on one machine, run under
`docs/roadmap/ISOLATED_COST_PROTOCOL_2026-12-24.md`. It says what each detector costs, not how well it detects.
Full figures (medians, quartiles, per-phase memory): `verification/evidence/isolated-cost-2026-12-24/report.json`.
The campaign of 2026-12-21 and its report are kept unchanged.

## What was run

612 scheduled runs, all completed; no timeout and no failure. One fresh process per run, one thread, warm-ups
discarded. Apple M4, 10 cores, 16 GB, macOS 27.3. Six real tables (5,864 to 73,617 training rows), identified
below by their OpenML number. Added to the earlier design: memory per phase, serving latency by batch size, the
seeded Deep SVDD as its own configuration, and the cost of threshold recalibration and of the hybrid stages.

## Machine state

The five-minute load average before a run was 2.8 to 4.9 (median 3.1), under the registered limit of 5.0 but not
zero: desktop applications stayed open. No other test, build or experiment job ran. The calibration probe flagged
7 of 612 runs (152 of 560 in the campaign of 2026-12-21), and no cell has a relative interquartile range of
end-to-end time above 30% (8 cells then). Ratios between the two campaigns agree for most pairs; the ratio of
LUNAR to nearest neighbours is 15 against 21 and to the z-score 74 against 101.

## Median end-to-end seconds, added peak memory and scoring time

"Added peak memory" is the peak physical footprint of the process minus its footprint after the libraries are
imported (about 243 MiB), over the tables. `n/a` marks cells not run by design (uncapped neural above 25,000
training rows, tuned above 40,000).

| Cell | 574 | 40536 | 45580 | 46340 | 46939 | 47059 | Added peak memory, MiB (min to max) | Scoring ms per 1,000 units |
|---|---|---|---|---|---|---|---|---|
| autoencoder | 1.65 | 2.80 | 13.25 | n/a | n/a | 0.36 | 17 to 182 | 2.0 |
| autoencoder_cap5000 | 0.74 | 3.37 | 8.13 | 1.10 | 3.31 | 0.31 | 17 to 236 | 1.2 |
| autoencoder_lean | 7.10 | 12.51 | 37.24 | n/a | n/a | 1.62 | 17 to 236 | 2.1 |
| deep_svdd | 8.50 | 4.56 | 6.47 | n/a | n/a | 4.37 | 118 to 273 | 1.7 |
| deep_svdd_cap5000 | 3.13 | 3.95 | 4.27 | 3.58 | 5.28 | 2.95 | 115 to 316 | 1.2 |
| deep_svdd_seeded | 8.52 | 4.60 | 6.40 | n/a | n/a | 4.50 | 117 to 273 | 1.8 |
| deep_svdd_seeded_cap5000 | 3.11 | 4.02 | 4.37 | 3.65 | 5.28 | 2.96 | 115 to 316 | 1.0 |
| hbos | 1.14 | 1.65 | 2.02 | 1.58 | 3.34 | 1.02 | 86 to 408 | 2.1 |
| iforest | 0.42 | 0.86 | 1.19 | 0.94 | 2.57 | 0.29 | 46 to 384 | 4.4 |
| iforest_cap5000 | 0.37 | 0.86 | 1.12 | 0.77 | 2.27 | 0.28 | 46 to 251 | 4.5 |
| iforest_tuned | 14.47 | 13.31 | 13.47 | n/a | 24.41 | 13.27 | 142 to 602 | 12.8 |
| iqr | 0.12 | 0.59 | 0.85 | 0.50 | 2.04 | 0.03 | 17 to 263 | 1.3 |
| knn | 0.76 | 0.84 | 1.29 | 11.05 | 5.41 | 0.17 | 42 to 363 | 25.0 |
| knn_cap5000 | 0.33 | 0.79 | 1.10 | 0.80 | 2.30 | 0.16 | 41 to 245 | 10.3 |
| knn_tuned | 3.92 | 2.17 | 3.54 | n/a | 21.91 | 0.94 | 66 to 546 | 23.3 |
| lunar | 16.40 | 6.53 | 9.51 | n/a | n/a | 6.97 | 200 to 384 | 40.0 |
| lunar_cap5000 | 4.93 | 5.64 | 5.86 | 5.49 | 7.07 | 4.43 | 174 to 366 | 20.9 |
| pca | 0.14 | 0.62 | 0.96 | 0.56 | 2.29 | 0.03 | 17 to 369 | 1.1 |
| rule_baseline | 0.05 | 0.19 | 0.25 | 0.17 | 0.59 | 0.02 | 10 to 140 | 19.2 |
| vae | 9.54 | 5.38 | 7.31 | n/a | n/a | 5.31 | 162 to 318 | 7.5 |
| vae_cap5000 | 4.08 | 4.77 | 4.99 | 4.57 | 6.34 | 3.91 | 162 to 364 | 6.7 |
| zscore | 0.12 | 0.58 | 0.83 | 0.49 | 2.05 | 0.03 | 17 to 281 | 0.9 |

## Serving latency and memory by phase (table 47059)

Latency of one call that scores a batch, on an already fitted detector. A small negative or zero added peak means
the allocator reused memory it already held.

| Cell | 1 row: median / p95 ms | 100 rows | 1,000 rows | fit-phase added peak, MiB | score-phase added peak, MiB |
|---|---|---|---|---|---|
| autoencoder | 0.29 / 0.32 | 0.31 / 0.32 | 0.38 / 0.40 | 1 | 0 |
| autoencoder_cap5000 | 0.29 / 0.33 | 0.30 / 0.32 | 0.38 / 0.39 | 0 | 0 |
| deep_svdd | 0.29 / 0.34 | 0.30 / 0.33 | 0.36 / 0.38 | 102 | 0 |
| deep_svdd_cap5000 | 0.29 / 0.33 | 0.30 / 0.33 | 0.34 / 0.37 | 99 | 0 |
| deep_svdd_seeded | 0.29 / 0.34 | 0.30 / 0.34 | 0.36 / 0.39 | 102 | 0 |
| deep_svdd_seeded_cap5000 | 0.29 / 0.35 | 0.30 / 0.32 | 0.35 / 0.37 | 99 | 0 |
| hbos | 0.29 / 0.35 | 0.31 / 0.33 | 0.47 / 0.48 | 70 | 0 |
| iforest | 2.36 / 2.42 | 2.70 / 2.77 | 5.78 / 5.91 | 31 | 0 |
| iforest_cap5000 | 2.32 / 2.40 | 2.71 / 2.78 | 5.78 / 5.85 | 30 | 0 |
| iqr | 0.58 / 0.64 | 0.59 / 0.63 | 0.66 / 0.69 | 0 | 0 |
| knn | 0.41 / 0.47 | 0.65 / 0.75 | 2.87 / 2.97 | 26 | 0 |
| knn_cap5000 | 0.40 / 0.47 | 0.60 / 0.70 | 2.57 / 2.65 | 26 | 0 |
| lunar | 0.48 / 0.54 | 0.95 / 1.24 | 5.51 / 5.94 | 185 | 0 |
| lunar_cap5000 | 0.49 / 0.54 | 0.92 / 1.21 | 5.10 / 5.25 | 157 | 1 |
| pca | 0.32 / 0.35 | 0.33 / 0.35 | 0.39 / 0.42 | 1 | 0 |
| rule_baseline | 0.53 / 0.58 | 0.67 / 0.70 | 1.84 / 1.89 | 0 | 0 |
| vae | 0.45 / 0.50 | 0.96 / 1.00 | 5.58 / 5.72 | 146 | 0 |
| vae_cap5000 | 0.46 / 0.52 | 0.98 / 1.01 | 5.80 / 6.11 | 146 | 0 |
| zscore | 0.28 / 0.33 | 0.29 / 0.31 | 0.35 / 0.37 | 0 | 0 |

## Overheads

- Threshold recalibration on 100,000 stored scores: exponential weighting 1.19 s; every other rule 0.04 s or less.
- Hybrid stages per load (Seoul bike): profile 6.7 ms, isolation forest 2.6 ms, nearest neighbours 0.57 ms,
  constraint rules 0.46 ms, distribution distance 0.29 ms; combining stage outputs about 0.02 ms. The profile is
  computed once and shared, so adding a learned stage to the rules costs at most a few milliseconds per load.

## Reading

- The statistical and classical detectors finish in seconds on every table. At 100 rows per call, isolation forest
  is the slowest classical scorer (2.7 ms); single-row calls are 0.3 to 0.6 ms for all but it.
- Fitting dominates the neural cost; capping the training rows at 5,000 lowers the median end-to-end time of LUNAR
  to 0.63 of its uncapped value. A cap changes the model, so cost and quality must be read together.
- A capped autoencoder can be slower than the uncapped one (table 40536) because it runs more iterations before
  stopping.
- Tuning by the label-free search costs about 15 times the default isolation forest, and the earlier tuning study
  found small or no gains for most detectors.

## Limits

One machine, one thread, six tables, CPU only. Memory is the operating system's physical footprint of the whole
process, so it includes native libraries but cannot attribute memory the allocator keeps. Seconds are not portable
to other hardware. Recall is not read from these runs.
