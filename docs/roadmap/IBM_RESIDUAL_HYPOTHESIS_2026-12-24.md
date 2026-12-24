# Record of one unconfirmed hypothesis: residuals of service signals on IBM telemetry

Recorded on 2026-12-24. This is a record, not a study: nothing was run for it and nothing was tuned.

## Where it comes from

A secondary, descriptive cell of the calendar-split study
(`verification/studies/temporal_quality_results_2026-12-23.md`). It was not a primary comparison and was noticed
after the outcomes were read, so it is outcome-exposed. The primary comparison of that study (service signals
against raw columns) found no improvement, and that result stands.

Observation: with the seven-day residual applied to the service signals, the area under the ROC curve was above
the raw representation for every detector (0.50 to 0.72 against 0.40 to 0.57). It rests on two evaluated months
(April and May 2024, 41 and 359 positive rows), average precision was at most 0.07 and recall at the registered
threshold was near zero.

## Configuration, frozen as observed

- Signals: per data centre, request count by status class, count-weighted mean and maximum latency, and the
  server-error share, built from all columns.
- Residual: each signal minus the mean of the previous seven days, divided by their standard deviation, clipped
  to 20.
- Detectors: z-score, interquartile rule, principal-component subspace, nearest neighbours, isolation forest
  (three seeds) and the one-step linear forecast, stored defaults, no smoothing as the reference setting.
- Splits: for month `m`, fit on rows before month `m-1`, threshold on month `m-1`, score month `m`.

## Hypothesis

On operations telemetry with drifting load, ranking seven-day residuals of service signals separates incident
rows better than ranking the raw columns with the same detector.

It is a hypothesis about ranking only. It says nothing about a usable alert threshold, and nothing about ETL data.

## What an independent evaluation would need

- A source with incident labels made independently of the detectors, not used in any earlier study of this
  project, not in the sealed reserve, with a documented licence, and carrying request, status and latency signals.
- Enough incidents and evaluated months that months, not rows, can be resampled: at least six evaluated months,
  fixed before outcomes are read.
- A protocol registered before the labels are opened, with the configuration above unchanged.

## Comparisons and metrics

- Primary: residual of service signals against raw columns, same detector, area under the ROC curve, months
  weighted equally, 95% interval by resampling days within months and then months.
- Controls, to tell the two parts apart: service signals without the residual, and the residual of the raw
  columns.
- Reported beside it: average precision with the positive share, recall and false-alert rate at a threshold set
  on the previous month, incidents reached and delay.
- The hypothesis is dropped if the primary interval includes zero or if the gain appears on the control without
  the service signals only.

No such source is currently identified (`verification/literature/candidate_reviews_2026-12-24.md`), so it stays
untested.
