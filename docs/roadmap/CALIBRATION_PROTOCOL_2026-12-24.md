# Threshold calibration under temporal drift: protocol (exploratory, registered 2026-12-23 before any new value was computed)

**Status.** Development study on outcome-exposed data. IBM Cloud Console, MetroPT-3 and PreDist have all been evaluated before, so nothing here is confirmatory. The owner approved the milestone on 2026-12-22.

## Question

Can a threshold that uses only past scores keep the share of false alerts near its target of 0.01, and what does it cost in detection?

## Data

Stored future-block scores of the frozen batch arms of `natural_temporal_2026-12-23` (every detector, representation, seed, split and PreDist series). No detector is refitted except in the calendar-split arm below.

## Methods

Thresholds are updated once per day of rows; the threshold of a day uses scores from earlier rows only. Until 100 past scores exist, every method uses the stored fixed threshold. No label enters any method.

| Name | Threshold of the next day |
|---|---|
| fixed | the stored threshold (0.99 quantile of the past calibration block) |
| rolling 7 days, rolling 30 days | 0.99 quantile of the last 7 or 30 days of scores |
| exponential | weighted 0.99 quantile of past scores, half-life 7 days (weighted quantiles as in Barber et al., arXiv 2202.13415; their coverage bound is not claimed, since the drift it depends on is unknown) |
| rolling 7 days, censored | as rolling 7 days, leaving out past rows that raised an alert (contamination sensitivity) |
| on drift | the fixed threshold until the Kolmogorov-Smirnov distance of the last day of scores from the reference (at first the first 7 days of scored rows, since calibration scores are not stored) exceeds its own 0.99 resampled distance; then the 0.99 quantile of the last 7 days, which become the new reference |
| alert feedback | 0.99 replaced by 1 - a(t) over the last 30 days, with a(t+1) = a(t) + 0.005 (0.01 - share of alerts in the day). This is the update of Gibbs and Candes (arXiv 2106.00170) with the alert indicator in place of the coverage error: it steers the alert share, not the false-alert share, because labels are not available |
| oracle (not deployable) | per day, the 0.99 quantile of that day's normal rows; an upper reference that reads labels |

Extreme-value thresholds (Siffer et al., KDD 2017) are not included: they need the calibration scores, which the stored runs do not hold.

## Measures, per series

False-alert share on normal rows and its ratio to 0.01; share of weeks whose false-alert share lies in [0.005, 0.02]; recall; events detected and delay; weeks to return to at most 0.02 after exceeding it; time per row of the threshold update. Paired differences from fixed: IBM and MetroPT-3 by a moving-block bootstrap over days, PreDist by a bootstrap over substations (95%). Datasets are never pooled; no test and no multiplicity adjustment.

## Retraining against recalibration

On IBM and MetroPT-3 the stored micro-batch arms with weekly refits (model and threshold) are compared on the same rows with the frozen model under each recalibration.

## Outcome-independent split

The MetroPT-3 splits of 2026-12-23 were chosen from the failure positions. A calendar rule is added: the first 30 days of a series are fit (first three quarters) and calibration (last quarter), everything later is evaluation. It applies to IBM and MetroPT-3, raw signals, frozen, the six detectors and their seeds; it needs refits and runs after the pending evidence is backed up.

## Diagnosis of the fixed-threshold failures

For each arm: weekly false-alert share; 0.99 quantile of normal evaluation scores against the threshold; calibration rows and labelled share in the calibration block; lag-1 autocorrelation of alerts; raw against temporal input; spread over seeds; ROC area beside false-alert share. These describe associations; they do not identify causes.
