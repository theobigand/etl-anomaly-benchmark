# Isolated computational cost: results (2026-12-21)

Exploratory measurement of seconds and memory per detector and table, run under the registered protocol
`docs/roadmap/ISOLATED_COST_PROTOCOL_2026-12-21.md` (specification digest in the evidence folder). It
answers how much each detector costs on this machine, not how well it detects. Recall appears in the raw
record only to match a measurement to its evaluation and is not read here.

## What was run

- 560 scheduled runs in one seeded random order: 108 first-of-cell warm-ups (discarded) and 452 measured,
  six real tables (5,864 to 73,617 training rows, 6 to 179 columns), 20 cells (rule baseline, two statistical
  rules, isolation forest, k-nearest neighbours, HBOS, PCA, the six neural detectors at defaults and capped
  at 5,000 training rows, and the tuned variants). Classical cells took five repetitions, neural cells three.
- Every run was a fresh process with one thread (the numerical libraries and torch pinned), calibrated before
  and after by a fixed single-thread workload. All 560 runs completed; no timeout and no failure.
- Machine: Apple M4, 10 cores, 16 GB, macOS 27.3; Python 3.11.17, numpy 2.4.6, pandas 3.0.6,
  scikit-learn 1.9.1, PyOD 3.6.7, torch 2.14.1.
- Uncapped neural runs were limited to tables of at most 25,000 training rows, and the tuned variants to
  40,000, so those cells are missing ("n/a") on the two largest tables. That is a measurement limit, not a
  detector limit.

## Quiet-machine check, stated plainly

The protocol required a five-minute load average of at most 0.5 per core (5.0), at least 2 GB of free memory
and 20 GB of free disk before every run; the orchestrator waited when these were not met and never started a
run outside them. The machine was not idle in the usual sense: other desktop applications kept the ambient
load average between 3.3 and 5.0 (median 4.3 before a run), well under the registered limit but not near
zero. The calibration probe flagged 152 of 560 individual runs (27 percent) as drifting by more than 15
percent between its start and end or ending above the load limit; 8 of 108 cells have a relative
interquartile range above 30 percent after discarding nothing. Read absolute seconds as indicative within
tens of percent and trust ratios and orders of magnitude. Isolated here means the protocol was enforced, not
that the machine was empty. Earlier studies (E8, E9, E10) ran several workers at once and report
loaded-machine timings; none of them is mixed into this table.

## Median end-to-end seconds per run (partition, injection, preprocessing, fit and scoring)

Relative interquartile range is shown where it exceeds 30 percent.

| Cell | 47059 (7,847 rows) | 40536 (5,864 rows) | 45580 (8,327 rows) | 574 (15,949 rows) | 46939 (35,000 rows) | 46340 (73,617 rows) | Peak memory, median over tables (MB) | Scoring ms per 1,000 units, median |
|---|---|---|---|---|---|---|---|---|
| rule_baseline | 0.02 | 0.22 | 0.28 | 0.05 | 0.70 | 0.18 | 380 | 21.3 |
| zscore | 0.03 | 0.64 | 0.93 | 0.13 | 2.45 | 0.56 | 419 | 0.7 |
| iqr | 0.03 | 0.61 | 0.97 | 0.13 | 2.41 | 0.57 | 414 | 1.1 |
| iforest | 0.34 | 1.07 (61% IQR) | 1.32 | 0.60 | 3.45 | 1.09 | 484 | 4.4 |
| iforest_cap5000 | 0.34 | 1.04 | 1.30 | 0.42 | 2.64 | 0.85 | 462 | 4.6 |
| iforest_tuned | 15.32 | 15.80 | 16.96 | 18.04 | 28.71 | n/a | 550 | 14.0 |
| knn | 0.26 (32% IQR) | 0.94 | 1.54 | 0.83 | 5.75 | 12.81 | 474 | 28.8 |
| knn_cap5000 | 0.18 | 1.00 | 1.28 | 0.36 | 2.74 | 0.88 | 446 | 11.0 |
| knn_tuned | 1.07 | 2.74 | 4.65 | 4.47 | 25.04 (37% IQR) | n/a | 512 | 27.2 |
| hbos | 1.21 | 2.10 | 2.33 | 1.37 | 4.17 | 1.98 (47% IQR) | 530 | 2.0 |
| pca | 0.04 | 0.80 (45% IQR) | 1.05 | 0.15 | 2.84 | 0.64 | 439 | 1.0 |
| autoencoder | 0.37 | 3.23 (33% IQR) | 21.01 (36% IQR) | 1.96 | n/a | n/a | 398 | 2.1 |
| autoencoder_cap5000 | 0.33 | 4.71 | 12.85 | 0.81 | 3.97 | 1.29 | 421 | 1.0 |
| autoencoder_lean | 1.84 | 17.14 | 53.12 | 8.56 | n/a | n/a | 418 | 2.0 |
| vae | 6.54 | 6.13 | 8.31 | 11.76 | n/a | n/a | 553 | 7.6 |
| vae_cap5000 | 4.75 | 6.49 | 5.58 | 4.68 | 7.78 | 5.73 | 594 | 7.1 |
| deep_svdd | 5.24 (33% IQR) | 5.30 | 7.73 | 9.53 | n/a | n/a | 515 | 1.3 |
| deep_svdd_cap5000 | 3.35 | 4.62 | 5.09 | 3.63 | 6.35 | 4.13 | 536 | 0.8 |
| lunar | 9.62 | 11.83 | 13.88 | 24.45 | n/a | n/a | 618 | 53.3 |
| lunar_cap5000 | 7.09 | 7.79 | 8.59 | 5.38 | 12.13 | 8.46 | 600 | 26.0 |

## Findings

- Cost spans three orders of magnitude. On the same table, the z-score and the interquartile-range rules
  cost a median 12.7 times (autoencoder) to 40 times (Deep SVDD), 49 times (VAE) and 101 times (LUNAR) less
  than the learned neural detectors; isolation forest costs a median 1.8 times and k-nearest neighbours 4.3
  times the z-score rule.
- Capping the training rows at 5,000 cut the cost of the neural detectors by about 25 to 36 percent (median
  ratios: autoencoder 0.76, Deep SVDD 0.65, LUNAR 0.64, VAE 0.70) and k-nearest neighbours by 42 percent
  (median; the largest table 0.07), but barely moved isolation forest (0.88). The autoencoder on the wide
  table 40536 was slower capped (ratio 1.46): per-run variation exceeded the saving there.
- Label-free tuning is the expensive step: tuned isolation forest cost a median 14.7 times its default (8.3 to
  45.0), tuned k-nearest neighbours 4.2 times, the lean tuned autoencoder 4.7 times. A tuned isolation forest
  is therefore slower than an uncapped k-nearest neighbours run on every table here except the largest
  measured, a fact that matters for any equal-resource claim: equal numbers of configurations are not equal
  seconds.
- Neural detectors need 450 to 620 MB peak resident memory and rule and classical cells 380 to 550 MB, a
  small fraction of the machine; memory is not the limiting resource at these sizes.
- Scoring is cheap for statistical rules and the autoencoders (1 to 2 ms per 1,000 units) and dearer for
  LUNAR (26 to 53 ms) and k-nearest neighbours (11 to 29 ms): LUNAR's graph-based scoring is a latency
  concern for streaming use, which this study does not measure.
- Convergence: only the autoencoder exposes a convergence indicator and an iteration count; it converged in
  every measured run (76 iterations on the wide table 40536). The variational autoencoder, Deep SVDD and LUNAR
  report neither, so their training length and convergence cannot be read from this cost record; that gap
  is carried by the neural reliability study.

## Not measured, not claimed

Training under a wall-clock budget, graphics processors, more than one thread, per-library profiling,
streaming latency, and any protocol other than the tabular unit. Timings from one machine do not transfer to
other hardware; only the ordering and the order of magnitude are expected to.

## Files

Analysis: `verification/evidence/isolated-cost-2026-12-21/analysis/cost_report.json`. Raw run log and
manifest: the durable store `scientific-artifacts/isolated_cost_2026-12-21/` (a hashed manifest is kept
there).
