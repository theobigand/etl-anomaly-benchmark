# Clean history, false alerts and time order: results (issue #539, 2026-12-27)

Protocol `docs/roadmap/HISTORY_LENGTH_PROTOCOL_2026-12-27.md`, registered before computation. Report:
`verification/evidence/history_length_2026-12-27/report.json`. Exploratory, injected faults, exposed data,
retained scores, no detector refitted. 22 clusters; `noaa_ncei_storm_events` had failed in the source study.
The untouched false-alert rates of the recent condition equal those of the #523 study in all 264 comparisons.

## Level 0.05, a limit of 0.10 for one history

False-alert rate (share of histories at or below 0.10):

| Detector | Condition | 20 loads | 40 loads | 80 loads | 140 loads |
|---|---|---|---|---|---|
| Nearest neighbours | exchangeable | 0.047 (0.88) | 0.049 (0.92) | 0.050 (0.95) | 0.049 (0.98) |
| | recent, in order | 0.211 (0.50) | 0.185 (0.45) | 0.129 (0.55) | 0.159 (0.55) |
| Isolation forest | exchangeable | 0.048 (0.88) | 0.049 (0.91) | 0.049 (0.96) | 0.050 (0.98) |
| | recent, in order | 0.176 (0.45) | 0.163 (0.41) | 0.107 (0.64) | 0.111 (0.55) |
| Distribution distance | exchangeable | 0.043 (0.89) | 0.044 (0.92) | 0.044 (0.96) | 0.044 (0.98) |
| | recent, in order | 0.157 (0.64) | 0.115 (0.55) | 0.109 (0.59) | 0.096 (0.73) |
| Constraint rules | exchangeable | 0.020 (0.97) | 0.021 (0.98) | 0.022 (0.99) | 0.022 (0.99) |
| | recent, in order | 0.105 (0.77) | 0.105 (0.77) | 0.090 (0.77) | 0.092 (0.77) |

Theory for the share at or below 0.10, without ties: 0.877, 0.915, 0.956, 0.980.

## Readings

- **Without time order the theory holds.** Mean rates stay at or below 0.05 and the shares match the
  Beta-binomial values for the three continuous detectors. Forty clean loads are sufficient by the registered
  rule (share of at least 0.9); twenty are just short. Constraint rules have tied scores and are conservative.
- **Time order causes the excess.** Recent minus exchangeable is positive with an interval above zero for every
  detector and length, from +0.053 to +0.164.
- **No length tested is sufficient in time order.** At 140 loads the share of histories within the limit is 0.55
  to 0.77. More history lowers the rate and does not restore the guarantee.
- **Recency helps the learned detectors a little.** A history taken from the oldest loads is mostly worse than a
  recent one of the same length.
- Recall is higher in order (nearest neighbours 0.34 to 0.40 against 0.25 to 0.26 exchangeable) only because
  more loads are alerted; it is not a gain at equal false alerts.

## What this does not show

The loads are cut from tables that are mostly not load histories, so "time order" is row order, and the effect
mixes drift with dependence between neighbouring loads. One level, injected faults. The result says when a
frozen rank cutoff keeps its level, not how to keep it under drift.
