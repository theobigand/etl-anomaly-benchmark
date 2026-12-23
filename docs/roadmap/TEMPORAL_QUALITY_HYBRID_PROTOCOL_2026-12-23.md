# Registered protocols: temporal score quality, hybrid pipelines, alternative injectors

Registered 2026-12-23, before any computation of these studies. All are exploratory. Every dataset
below was already used with its outcomes visible, so nothing here is independent confirmation. The
confirmatory reserve is not read. Decisions: `APPROVED_DECISIONS_2026-12-23_TEMPORAL_QUALITY.md`.

## Diagnosis that motivates the choices (from stored scores, before registration)

- IBM: every stored ranking is near chance (area under the ROC curve 0.39 to 0.67 across splits,
  average precision about the positive share); events last about five rows (25 minutes); the study
  read 100 of 117,448 columns, chosen for completeness.
- MetroPT-3: raw interquartile and autoencoder scores rank well (0.98); the earlier temporal features
  made several detectors worse.
- PreDist: the temporal features help slightly (0.81 to 0.86 on average).

The IBM oracle figure (recall 0.05) is one operating point, a threshold per day at the 99th
percentile of that day's normal rows. It does not by itself show that no configuration could work.
The ranking measures above say that none of the stored ones does.

## 1. Temporal score quality

**Eligibility and splits.** Calendar rule, independent of anomaly positions, for the continuous
single series (IBM, MetroPT-3): for every calendar month `m`, fit on all rows before month `m-1`,
set the threshold on month `m-1`, score month `m`. A month is evaluated when the fit rows span at
least 28 days and the month holds at least 7 days of rows. Every such month is reported, including
months without a positive row (they count for false alerts only). PreDist is not eligible: its
series are windows the producer built around fault reports, so no calendar rule is independent of
the outcomes. PreDist keeps the producer's chronological split and is reported apart.

**Representations.**
- `raw`: the signals as in the earlier study (IBM columns chosen on rows before the first threshold
  month only).
- `temporal`: the earlier features (change, past hour and day level and spread, hour of day).
- `residual`: each signal minus the mean of the previous seven days, divided by their standard
  deviation, clipped to 20. Motivation: the measured cause of the alert failures is drift.
- `signals` (IBM only): over all columns, per data centre, the request count by status class and the
  count-weighted mean and the maximum of latency, plus the server-error share. Motivation: errors,
  traffic and latency are the usual service health signals; the 100 most complete columns need not
  carry them.
- `signals_residual` (IBM only): `residual` applied to `signals`.

**Detectors.** z-score, interquartile rule, principal-component subspace, nearest neighbours,
isolation forest (three owner seeds) and a one-step linear forecast from all signals at the previous
row (largest standardised forecast error). Stored defaults; no search. Deep SVDD is not rerun.
**Score smoothing:** none, and the mean of the last hour (IBM, MetroPT-3) or day (PreDist) of scores.

**Operating rule.** Alerts above the 99th percentile of the threshold month (`fixed`), and the
seven-day rolling recalibration of the earlier study (`rolling7`).

**Metrics.** Per evaluated month: area under the ROC curve, average precision, positive share;
dataset summaries weight months by positive rows. Recall, false-alert rate, events detected, median
delay, fit and score seconds, failures. **Analysis.** Primary comparisons, fixed now: IBM `signals`
against `raw`; MetroPT-3 and PreDist `residual` against `raw`; same detector, without smoothing.
95% intervals by resampling days within months (series within producer units for PreDist). All
other cells are secondary and descriptive. Datasets are never pooled. No configuration is selected
as best for later use. A failed arm stays in the denominator.

**Permitted sensitivity analyses:** smoothing and the two operating rules listed above; nothing else.

## 2. Hybrid batch pipelines and alternative batch injectors

**Units.** Loads of the 12 provenance clusters of the batch variance pilot (already exposed), same
cleaning, batches and 40/20/40 reference, validation and test split as `pipeline_batch`.

**Stages (same reference batches, same profiles).** Declared constraint rules; distribution
distance; nearest neighbours; isolation forest.
**Hybrids:** `rules+knn`, `rules+iforest`, `rules+distance+knn`. A stage's score is turned into its
tail probability among the validation batches; the hybrid score is the smallest of its stages. A
hybrid therefore gets the same information and the same single alert budget as each component: it
alerts above the validation quantile of the hybrid score itself at 5% (10% as sensitivity).

**Faults.** The eight registered mechanisms at three severities and the three new second mechanisms
(null block, stuck value, spread change) at three severities. Seeds 42, 1, 2, 3, 4.

**Metrics and analysis.** Area under the ROC curve, average precision, recall and clean false-alert
rate at the budget, share of faulty loads found by one stage only, seconds per stage. Primary: each
hybrid against each of its components, mean over mechanisms and severities per cluster, paired
difference with a cluster bootstrap 95% interval. Secondary: per mechanism, and each second mechanism
against its first at the same level.

Threshold adaptation is not a stage here: about 40 test loads per table are below its warm-up.

## 3. Second series injector (gradual ramp)

Synthetic seeded series only (autoregressive with a daily cycle), 20 seeds: a step and a linear ramp
of equal length and peak, at three heights. Detectors: z-score, seven-day residual, linear forecast.
Metric: area under the ROC curve per seed. Synthetic evidence, reported as such.

## 4. Detail and aggregate unit

Synthetic tables only, 20 seeds of 400 groups, 5% faulty units, three operators at severities 0.1
and 0.5. Information levels, kept apart: aggregate table only; detail table only; declared
constraints. Value detectors (z-score, isolation forest, nearest neighbours) are fitted on a clean
table of another seed. The constraint check finds these faults by construction and is reported as a
validation of the unit, not as a detector result.
