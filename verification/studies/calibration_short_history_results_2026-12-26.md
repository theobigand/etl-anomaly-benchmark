# Calibration under short history and drift: results (issue #523, 2026-12-26)

Protocol `docs/roadmap/CALIBRATION_STUDY_PROTOCOL_2026-12-26.md` (committed at `c5935a54`, before
computation). Full table: `verification/evidence/calibration_study_2026-12-26/report.json`.
Exploratory, injected faults, exposed data, retained scores, no detector refitted.
`noaa_ncei_storm_events` failed in the source study and stays listed.

Cells are recall / false-alert rate, mean over 22 clusters, `short` arm, history of 20 loads,
level 0.05. "Matched" reads the test labels and is **not deployable**.

| Method | Rules | Nearest neighbours | Isolation forest | Distance |
|---|---|---|---|---|
| matched (diagnostic) | 0.590 / 0.026 | 0.234 / 0.050 | 0.105 / 0.050 | 0.208 / 0.044 |
| frozen linear | 0.645 / 0.121 | 0.463 / 0.275 | 0.315 / 0.235 | 0.367 / 0.212 |
| frozen rank | 0.642 / 0.117 | 0.404 / 0.220 | 0.245 / 0.178 | 0.311 / 0.157 |
| rolling rank | 0.047 / 0.014 | 0.099 / 0.044 | 0.073 / 0.053 | 0.077 / 0.040 |
| rolling rank, censored | 0.647 / 0.124 | 0.726 / 0.555 | 0.639 / 0.552 | 0.677 / 0.546 |
| weighted | 0.034 / 0.011 | 0.057 / 0.023 | 0.038 / 0.027 | 0.042 / 0.020 |
| adaptive | 0.114 / 0.014 | 0.074 / 0.036 | 0.059 / 0.043 | 0.070 / 0.034 |
| adaptive, adjudicated (needs later labels) | 0.494 / 0.025 | 0.160 / 0.044 | 0.085 / 0.047 | 0.157 / 0.040 |

## Readings

- **No method here holds the level and keeps recall without labels.** Frozen cutoffs keep recall and
  alert on 11 to 28% of unchanged loads. Rolling and weighted cutoffs hold about 5% or less and lose
  most recall, because the 20% of faulted loads enter the history and become the cutoff.
  Censoring alerted loads instead shrinks the history to quiet loads and the false alerts climb past
  50% for the three continuous detectors.
- **Later adjudication helps the rules.** Updating the level only on loads confirmed unchanged gives
  0.494 recall at 2.5% for rules, against 0.590 at 2.6% for the diagnostic. It abstains on part of
  the loads (18% at n = 20) and assumes labels that a deployment may not have. It helps the learned
  detectors far less.
- **Short histories.** Below 19 loads the rank cutoff does not exist: abstention is 100% at n = 16 to
  18. The linear quantile returns a number there but its false-alert rate is no better (0.121 for
  rules at n = 16). From 19 to 21 loads results barely move.
- **Longer histories help, not enough.** Frozen rank false alerts with 80 loads: rules 0.102, nearest
  neighbours 0.139, isolation forest 0.108, distance 0.109.
- **Drift.** The calibration period itself is flagged as drifting for 1 to 9 of 22 clusters depending
  on the detector; against untouched test scores, 5 to 16. Frozen false alerts are higher in the
  drifting group (nearest neighbours 0.341 against 0.136 stable). The test is one Kolmogorov-Smirnov
  split, so the grouping is coarse.
- **About 20 loads** (`original` and `replay` arms): the same ordering, with higher frozen false
  alerts for rules (0.207 and 0.159).

No distribution-free statement is made under drift. Not covered: a frozen calibration set that already
contains faults; other levels than 0.05; real faults.
