# Multi-dataset chronological study: batch protocol (exploratory, registered 2026-12-23 before any run)

Companions: `NATURAL_MICRO_BATCH_PROTOCOL_2026-12-23.md`, `NATURAL_STREAMING_PROTOCOL_2026-12-23.md`. Code: `research/unit_natural.py`. Evidence class: **naturally annotated operations telemetry**; none of the three datasets is ETL data or a data-quality fault set. They are never pooled into one estimate.

## Datasets and eligibility

| Dataset | Producer, licence | Labels | Sampling used | Series and independent units |
|---|---|---|---|---|
| IBM Cloud Console v1.0 | TMU and IBM, CC BY 4.0 | 25 producer windows | 5 min; 100 columns chosen as before (first half of the record, no labels) | 1 series |
| MetroPT-3 ([UCI 791](https://archive.ics.uci.edu/dataset/791/metropt+3+dataset)) | Porto metro operator, CC BY 4.0 | 4 air-leak intervals of the company failure reports | 5-minute means of 15 signals (the file records every 10 s; its page says 1 Hz) | 1 series |
| PreDist ([Zenodo 17522255](https://zenodo.org/records/17522255)) | enercity and Fraunhofer IEE, CC BY 4.0 | service reports; windows marked by the authors | hourly means of numeric columns | one series per eligible fault or normal event; the unit is the substation |

PreDist eligibility, fixed from the label files before any run: a fault needs a marked anomaly start and end and a recommended training period, the anomaly must start no earlier than the end of that period, the period needs at least 1,000 hourly rows and the evaluation block at least 5 positive rows. Normal events use the same training rule. 17 fault series (17 substations) and 65 normal series qualify. Timestamps are shifted by one constant; order and daily patterns are kept.

The files are pinned by digest. Rejected or pending candidates are in `verification/literature/dataset_search_2026-12-23.md`.

## Splits

- IBM: fit, threshold, evaluation at 60/20/20 (primary) and 30/20/50.
- MetroPT-3: **30/20/50 (primary) and 20/20/60.** The usual 60/20/20 leaves no reported failure in the evaluation block. These shares were chosen from the positions of the failures, before any detector was run; both evaluation blocks contain the same three failures.
- PreDist: fit on the first 75% of the recommended training period, threshold on its last 25%, evaluate from its end to the end of the marked window (or of the normal event).
- A random split of the same rows (IBM, MetroPT-3) is the non-ordered reference.

## Representations

- `raw`: the signals.
- `temporal`: each signal plus its last change, past-hour mean and spread, past-day mean and distance from it, and the hour of day. Every window ends at the current row. No cross-signal features.

## Detectors and configurations

z-score, IQR (no seed); isolation forest, k-nearest neighbours, autoencoder, seeded Deep SVDD, library defaults. Isolation forest, autoencoder and Deep SVDD get three seeds passed to the detector. Features are imputed and standardized on the fit block. Threshold: 0.99 quantile of the threshold block's scores.

## Metrics, failures, analysis

Per series: average precision, its ratio to the positive share (1 is chance), ROC area, recall and false-alert share at the threshold, events detected and delay. A failed arm is listed and counts as no alert. IBM and MetroPT-3: 95% moving-block bootstrap over days (seeds averaged) for average precision ratio and ROC area. PreDist: mean over substations with a bootstrap over substations. Temporal minus raw and chronological minus random are paired within series. No test, no multiplicity adjustment, no ranking across datasets.

## Permitted sensitivity analyses

The second split, the seeds, and alert budgets of 0.5% and 2% recomputed from stored scores.
