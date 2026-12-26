# Separate rule and model alert channels: results (issue #524, 2026-12-26)

Protocol `docs/roadmap/ALERT_CHANNELS_PROTOCOL_2026-12-26.md` (committed at `19e7484a`, before any
score). Full table with every mechanism, budget and arm:
`verification/evidence/alert_channels_2026-12-26/report.json`. Exploratory, injected faults, exposed
data. `noaa_ncei_storm_events` failed in the source study and stays listed.

Validation budget 0.05; cells are recall / false-alert rate on test loads, mean over clusters.

| Policy | `short` (22 clusters) | `original` (22) | `replay` (12) |
|---|---|---|---|
| rules alone | 0.639 / 0.105 | 0.716 / 0.256 | 0.707 / 0.228 |
| rules and nearest-neighbour channels | 0.759 / 0.222 | 0.799 / 0.336 | 0.781 / 0.302 |
| rules and isolation-forest channels | 0.691 / 0.185 | 0.760 / 0.339 | 0.741 / 0.305 |
| fusion, rules and nearest neighbours | 0.751 / 0.207 | 0.317 / 0.149 | 0.233 / 0.115 |
| nearest neighbours alone | 0.388 / 0.196 | 0.450 / 0.260 | 0.367 / 0.205 |
| isolation forest alone | 0.198 / 0.131 | 0.207 / 0.167 | 0.166 / 0.143 |

## Readings

- **No policy is better than rules alone.** The channels add recall (nearest neighbours, `short`:
  +0.120, 0.093 to 0.147) and add as many false alerts (+0.118, 0.068 to 0.182). The protocol forbids
  calling that an improvement.
- **The budget is not held.** At 5% on validation, rules alone alert on 10 to 26% of unchanged test
  loads and the channels on 19 to 34%. The fixed total is a validation quantity, not a test one (see
  the calibration study).
- **What the model adds depends on the mechanism** (`short`, nearest neighbours; each with about 0.12
  more false alerts): spread change +0.469, distribution shift +0.351, stuck value +0.223, silent
  corruption +0.126. Only the first two or three exceed the extra false alerts by a clear margin.
  Partial load, duplicate load, null spike, schema drop and null block were already all found by rules.
- **Overlap** (`short`, nearest neighbours): 0.380 of faults found by rules only, 0.122 by the model
  only, 0.257 by both; 0.001 lost against rules alone. The model receives about half of the alerts.
- **Choosing the split without the evaluated mechanism** changes recall by at most 0.002.
- **Against fusion.** With about 20 validation loads the pooled rank alerts far less and loses recall;
  with 148 to 200 loads fusion and channels are close.
- **By dataset** (nearest neighbours, 5%): recall rises on 21 of 22 `short` clusters and false alerts
  rise on 21 of 22; `original` 20 and 14 of 22, `replay` 12 and 8 of 12. Every cluster's values are in
  the report.
- **A 10% budget** raises recall and false alerts together; no conclusion changes.
- **Cost.** Scoring a profiled load takes under 0.15 ms and fitting about 0.05 s per seed. Profiling
  the load is not counted; timings come from a shared machine.

Not covered: a comparison at equal realised false alerts for the channels (not in the protocol),
models other than these two, real faults.
