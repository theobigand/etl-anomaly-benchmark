# Temporal score quality on calendar splits (2026-12-23)

Exploratory, outcome-exposed data, protocol `docs/roadmap/TEMPORAL_QUALITY_HYBRID_PROTOCOL_2026-12-23.md`.
Operations telemetry, not ETL data. Full figures: `verification/evidence/temporal-quality-2026-12-23/report.json`.
Arms: IBM 40, MetroPT-3 24, PreDist 1,968; none failed. Raw scores are in the artifact store
(`temporal_quality_2026-12-23`).

Evaluated months: MetroPT-3 April to August 2020 (August has no positive row); IBM April and May
2024 only (41 and 359 positive rows), because the rule needs 28 days of fit rows and a threshold month.

## Primary comparisons (area under the ROC curve, no smoothing, 95% intervals)

| Detector | IBM: service signals minus raw | MetroPT-3: residual minus raw | PreDist: residual minus raw |
|---|---|---|---|
| z-score | -0.04 [-0.12, 0.08] | -0.18 [-0.32, -0.07] | -0.11 [-0.25, 0.04] |
| interquartile rule | -0.11 [-0.19, 0.06] | -0.11 [-0.19, -0.05] | -0.02 [-0.16, 0.15] |
| principal components | 0.02 [-0.19, 0.20] | -0.28 [-0.75, 0.01] | -0.09 [-0.16, -0.03] |
| nearest neighbours | -0.09 [-0.28, 0.14] | -0.15 [-0.30, -0.04] | -0.07 [-0.18, 0.04] |
| isolation forest | -0.08 [-0.17, 0.20] | -0.01 [-0.07, 0.05] | -0.05 [-0.12, 0.02] |
| linear forecast | -0.14 [-0.21, -0.01] | -0.18 [-0.23, -0.12] | -0.08 [-0.13, -0.01] |

**Neither predeclared improvement holds.** Removing the seven-day mean from each signal does not
help and usually hurts; aggregating all IBM columns into service signals does not help either.

## Secondary observations (descriptive, not selected for later use)

- IBM: the seven-day residual *of the service signals* ranks above raw for every detector
  (0.50 to 0.72 against 0.40 to 0.57, both smoothings). This cell was not a primary comparison, rests on two months,
  has average precision at most 0.07 and recall at the threshold near zero. It is a lead to register
  on other data, not a finding.
- MetroPT-3: raw features already rank well (0.91 to 0.98). With the seven-day rolling threshold the
  interquartile rule finds 0.15 of positive rows at 1.4% false alerts (0.27 at 1.7% with one-hour
  smoothing), against 0.05 at 1.3% with the month threshold, and still reaches at most two of the four
  failures. Ranking well does not give a usable
  operating point by itself.
- PreDist: the earlier temporal features raise the linear forecast from 0.77 to 0.87 and help most
  detectors. Smoothing over a day raises ranking and recall and raises false alerts, often severalfold.
- IBM: the temporal features make the linear forecast much worse (0.29).

## Causes: what is supported and what is not

Supported by these runs: the drift-removing transform discards information the MetroPT-3 and PreDist
detectors use; IBM's poor ranking is not repaired by using all columns in this aggregated form.
Hypotheses, untested: MetroPT-3 faults are sustained level changes that a trailing mean absorbs;
IBM's labelled incidents have little trace at five-minute resolution in request, error and latency
totals per data centre, or are tied to components that the aggregation hides.

## Limits

Few events (four MetroPT-3 failures, about two dozen IBM windows of which two months are evaluated),
no hyperparameter search, no neural detector on the new splits, no new independent dataset, and all
three datasets had visible outcomes before the protocol was written.
