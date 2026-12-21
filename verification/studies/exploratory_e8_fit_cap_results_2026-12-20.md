# Results: training-size limits on the eight largest exposed tables (2026-12-20)

Registration: `verification/studies/exploratory_e8_fit_cap_2026-12-20.md` (analysis fixed before any capped outcome was read; the analysis tool was written after registration and before any capped result was inspected). Analysis:
`verification/evidence/exploratory-e8-fit-cap-2026-12-20/analysis/fit_cap_report.json` (`tools/fit_cap_analysis.py`). Raw runs and attempt logs: durable store `scientific-artifacts/exploratory_e8_2026-12-20_{main,seed2,seed3}/`.
Exploratory; eight exposed tables with more than 20,000 training rows (largest 139,991); the protected reserve was not opened. A first run of the analysis tool stopped on a call-site error in the learning-curve step (a table was passed where records were
expected); the call was corrected and the tool re-run on the same data, with no change to any criterion.

## Completeness and failures

Main series 624 planned runs, 622 stored; two runs of LUNAR without a cap (the largest tables) timed out at 900 seconds and count as recall 0 (complete-pairs sensitivity beside). Replicates (two further owner seeds, registered arm, 312 planned runs each) all completed. The
machine was shared with three other campaigns, so seconds and memory are loaded-machine values. Nothing was re-run with other settings. Cap levels above a table's training size are not planned (non-binding), so the 50,000-row level covers five tables and the others eight.

## Does a cap change recall? (capped minus uncapped, recall at the 1 percent budget, 90 percent cluster bootstrap over 8 tables; registered fault)

| Cap | classical mean of five | neural mean of four |
|---|---|---|
| 2,000 | -0.036, capped is lower | -0.001, no detectable change |
| 5,000 | -0.014, capped is lower | -0.002, no detectable change |
| 20,000 | -0.004, no detectable change | +0.015, no detectable change |
| 50,000 (5 tables) | -0.003, capped is lower | +0.035, no detectable change |

Per detector (registered arm, cap 5,000): the neighbour-based methods lose (kNN -0.034, LOF -0.021 not detectable, LUNAR -0.044), the autoencoder loses (-0.039), VAE shows no detectable change (-0.005), histogram-based and isolation forest are flat (about 0.00), and deep SVDD
gains with caps (+0.08, no detectable change; see the stability note below). On the shift-by-2-SD arm the losses are larger: classical -0.077 (2,000 rows), -0.053 (5,000), -0.027 (20,000); neural -0.130 (2,000), -0.064 (5,000), no detectable change at 20,000. The complete-pairs
reading agrees. Area under the ROC curve moves little (classical -0.012 at 2,000 rows, otherwise not detectable); the false-alert share rises for classical detectors under small caps (+0.036 at 2,000, +0.014 at 5,000; capped is higher), not for neural ones.

## Learning curves, variance and rankings (registered arm)

- Slope of recall on log10(training rows), per table: positive for the neighbour methods (kNN +0.037, LOF +0.046, LUNAR +0.063 per decade), the autoencoder (+0.029) and VAE (+0.030); about zero for isolation forest and HBOS; deep SVDD -0.064 with an interval from -0.166 to +0.047.
- Variance shares (table effect removed): detector 79 percent (61 to 93), cap 0.1 percent (0 to 0.4), detector-by-cap interaction 0.7 percent, residual 21 percent. The choice of detector matters far more than the cap on these tables; the cap matters per detector, not on average.
- Ranking agreement with the uncapped ranking (Kendall's tau): 0.50 at 2,000 rows, 0.93 at 5,000, 1.00 at 20,000 (the 50,000 level is on five tables, 0.79, and not directly comparable). The best family is neural in the uncapped, 2,000, 5,000 and 20,000 rankings (LUNAR first); on the five tables with at least
  50,000 rows the best classical detector (LOF) leads. Which family "wins" depends on the cap level and the table subset.
- Cost: median seconds uncapped against 5,000 rows: kNN 25 against 3.4, LOF 30 against 4.8, LUNAR 301 against 24, VAE 166 against 20, deep SVDD 172 against 13, autoencoder 16 against 5.7, isolation forest 5.4 against 3.6; median peak memory of LUNAR 1.16 GB uncapped against 0.67 GB capped. Neighbour methods completed up to 139,991 training rows (no timeout);
  only uncapped LUNAR reached the limit.
- Convergence: the autoencoder reports a convergence flag and converged in all runs; the library's other neural detectors report none, so convergence cannot be assessed for them (a limitation, not a result).

## Seed stability and reproduction

Between-seed standard deviation of recall (cells over eight tables): below 0.015 for isolation forest and HBOS, 0.02 to 0.04 for the neighbour methods and the autoencoder, 0.025 to 0.107 for deep SVDD; the sign of the cap effect agrees between seeds in 64 percent of table-detector cells at 5,000 rows,
so the sign of one cell is close to chance while family means are stable. Uncapped runs reproduce the earlier neural and classical studies exactly for every detector except deep SVDD (4 of 16 identical, largest difference 0.44): a rerun with the same configuration does not reproduce deep SVDD
scores, which is a property of that detector under this software stack, and every deep SVDD statement here is correspondingly weak.

## What this supports, and what it does not

- Training-size limits cost classical neighbour methods and some neural detectors measurable recall at 2,000 to 5,000 rows, especially for subtle faults, and are harmless at 20,000 and above on these tables; histogram and isolation-based detectors do not need the rows.
- The data-size effect (a cap) and the design of the detector (family, objective) are separated by the variance shares: design dominates, and the size effect is detector-specific. The study does not claim that any detector would behave the same on tables from other domains.
- Eight convenience tables, one registered fault and one shift arm, defaults only; no claim about the best achievable quality of a neural detector. Hypothesis-generating; nothing here changes the confirmatory protocol, sizing or reserve.
