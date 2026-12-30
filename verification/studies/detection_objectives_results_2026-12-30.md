# Event, state, onset and recovery on the same fault episodes (2026-12-30)

Protocol `docs/roadmap/DETECTION_OBJECTIVES_PROTOCOL_2026-12-30.md`, committed with the code before the run (commit
d73ac2d4). Stored scores only; nothing was fitted. Output `verification/evidence/detection_objectives_2026-12-30/report.json`.
Exploratory: operations telemetry, not ETL data; 3 (MetroPT-3), 5 (IBM) and 17 (PreDist) episodes.

## Objectives give very different figures

Raw input, batch, frozen, stored thresholds, mean over detectors.

| Dataset | Event | Event expected by chance | Onset (first tenth) | State (share of rows) |
|---|---:|---:|---:|---:|
| MetroPT-3 | 0.36 | 0.15 | 0.17 | 0.05 |
| IBM | 0.42 | 0.39 | 0.37 | 0.32 |
| PreDist | 0.89 | 0.62 | - | 0.46 |

Chance is the same alerts shifted circularly. Most event recall on IBM and much of it on PreDist is what the alert
rate alone would give.

## Does the detector order depend on the objective?

**Frozen rule: supported.** At the stored thresholds the first detector by event differs from the first by state in all
three datasets, with Kendall's tau 0.33 (MetroPT-3), 0.47 (IBM) and -0.20 (PreDist).

**The operating points explain much of it, and the rule did not control for that.** The stored thresholds give very
different alert rates (unlabelled rows alerted from 0 to 0.42). At matched rates the two orders mostly agree: tau 0.87
on MetroPT-3 and 0.73 on IBM at 1%, 0.87 on IBM at 5%; MetroPT-3 at 5% is the exception (-0.07). The matched
thresholds use the labels. The objectives are therefore not shown to order detectors differently at equal false alerts.

## Other measures

- **Observation unit:** micro-batch and streaming frozen arms give the same row scores as batch for these detectors, so
  their measures are the same or nearly so. No effect of the unit is shown.
- **Recovery** cannot be measured on PreDist: no episode there has rows after it in the stored series. On MetroPT-3 and
  IBM it rests on one to three episodes per detector and is not interpreted.
- **Alert burden:** at a matched 1% of rows, separate alarms range from about 1 to 9 per 1,000 rows between detectors.
- **Localisation** is not testable: one score per row and no component label.
