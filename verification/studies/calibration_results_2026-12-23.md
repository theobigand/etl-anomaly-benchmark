# Recalibration of stored scores (2026-12-23)

Exploratory reanalysis under `docs/roadmap/CALIBRATION_PROTOCOL_2026-12-24.md` (registered before the
computation). No detector was refitted. The data are outcome-exposed (IBM Cloud Console, MetroPT-3,
PreDist), the MetroPT-3 split was chosen with knowledge of the failures, and nothing here confirms
anything. Record: `verification/evidence/calibration-2026-12-23/report.json`. Target false-alert rate: 0.01.

## Why the fixed threshold missed the target

- **The scores moved.** On IBM the 99th percentile of normal evaluation scores is 1.5 to 33 times the
  highest score that did not alert (raw representation). On MetroPT-3 it is 0.4 to 1.1 times: there
  the failure also goes the other way, a threshold too high to alert at all (autoencoder, quartile rule).
- **Alerts cluster.** The lag-one correlation of alerts is 0.1 to 0.95.
- **Not the sample size.** Calibration blocks hold 287 to 10,837 rows.
- **Calibration contamination does not explain the excess.** IBM calibration blocks hold 3.7 to 5.9
  percent labelled rows, MetroPT-3 2.8 percent; anomalous calibration rows push a quantile up, which
  lowers the alert rate. PreDist calibration blocks hold none.
- **Seeds matter for one detector.** The IBM autoencoder varies by 0.006 to 0.008 across seeds, Deep
  SVDD by 0.09 to 0.16.

## Past-only recalibration

Means over detectors, representations and splits (single series; seeds averaged first).

| Method | IBM false alerts | IBM recall | MetroPT false alerts | MetroPT recall |
|---|---:|---:|---:|---:|
| fixed | 0.151 | 0.184 | 0.038 | 0.154 |
| rolling 7 days | 0.036 | 0.026 | 0.041 | 0.299 |
| rolling 30 days | 0.040 | 0.023 | 0.023 | 0.054 |
| exponential weights | 0.030 | 0.014 | 0.023 | 0.068 |
| on drift | 0.036 | 0.026 | 0.039 | 0.299 |
| alert feedback | 0.032 | 0.013 | 0.019 | 0.047 |
| rolling 7 days, censored | 0.338 | 0.409 | 0.289 | 0.823 |
| oracle (uses labels) | 0.010 | 0.054 | 0.010 | 0.185 |

- On IBM, every method except the censored one lowers the false-alert rate in 19 of 24
  configurations (95% day-block interval below zero), and the worst configuration falls from 0.42 to
  between 0.07 (feedback, exponential) and 0.15.
- **The recall falls with it on IBM.** The fixed threshold found more by alerting far more. Even the
  oracle, at 1 percent false alerts, recalls 0.054: the stored scores separate these events poorly,
  which recalibration cannot repair. The paired recall intervals mostly include zero (few events), so
  the size of the loss is uncertain; its direction in the means is not favourable.
- On MetroPT-3 the result is mixed: false alerts fall in 8 and rise in 7 of 24 configurations for the
  30-day, exponential and feedback methods. Where the fixed threshold never alerted, recalibration
  recovers recall (rolling 7 days: 0.15 to 0.30 overall).
- **No method holds the target.** Only 15 to 39 percent of weeks fall in 0.005 to 0.02 (oracle: 95
  percent or more).
- **Censoring past alerts from the calibration window is harmful**: the threshold can only move down,
  and the false-alert rate rises in all 48 configurations.
- Added time is at most 2.2 microseconds per row.

## PreDist (many substations)

On series with a fault, mean false alerts go from 0.121 (fixed) to 0.083 to 0.093 (adaptive) while
recall falls by 0.18 to 0.22. On normal series they go from 0.071 to between 0.062 and 0.070. The
oracle reaches only 0.04: a daily quantile of 24 hourly rows cannot resolve 1 percent. The censored
window is again worse (0.172).

## Recalibration is not retraining

The stored periodic-refit runs give, on IBM, false alerts 0.107 and recall 0.313, and on MetroPT-3
0.042 and 0.024. These are other runs (micro-batch protocol), not paired with the rows above, so they
are context and not a comparison.

## Not done

The outcome-independent calendar split needs refits and waits for the evidence backup. Extreme-value
thresholds were excluded because calibration scores were not stored. Conformal coverage is not claimed:
the rows are not exchangeable.
