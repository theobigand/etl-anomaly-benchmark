# Hybrid pipelines at comparable operating points (2026-12-24)

Exploratory, injected faults, tables whose outcomes were already visible. No reserved table was
read. Protocol: `docs/roadmap/HYBRID_FOLLOWUP_PROTOCOL_2026-12-24.md`, registered before any
computation. Figures: `verification/evidence/hybrid-followup-2026-12-24/report.json`; per-load
records in the artifact store (`hybrid_followup_2026-12-24`). Intervals are 95% cluster bootstrap.

## Runs

| Arm | Clusters | Load size | Validation loads | Seeds |
|---|---:|---|---|---:|
| replay of the pilot | 12 | rows // 100 | 20 | 5 |
| original unit | 22 of 23 | rows // 100 | 20 | 3 |
| short loads | 22 of 23 | 24 rows | 148 to 200 | 3 |

`noaa_ncei_storm_events` failed in both long-table arms (timestamp overflow while profiling) and
stays listed; it was not repaired and rerun.

## Primary contrasts (short loads, unchanged loads counted as clean)

Hybrid minus declared rules.

| Pipeline | Average precision | Recall at matched 5% false alerts | Recall at the registered threshold | False alerts at that threshold |
|---|---|---|---|---|
| rules + nearest neighbours | -0.012 [-0.065, +0.034] | -0.063 [-0.152, +0.017] | +0.112 [+0.082, +0.140] | +0.102 [+0.050, +0.165] |
| rules + isolation forest | -0.043 [-0.080, -0.007] | -0.107 [-0.182, -0.040] | +0.044 [+0.026, +0.060] | +0.069 [+0.040, +0.093] |
| rules + distance + nearest neighbours | -0.026 [-0.075, +0.020] | -0.097 [-0.198, -0.007] | +0.112 [+0.084, +0.140] | +0.099 [+0.051, +0.161] |

- **No pipeline is shown to do better than the rules at equal false alerts.** Average precision is
  not higher for any of the three; matched-rate recall is lower, with intervals below zero for two.
- The ROC area is slightly higher for two pipelines (+0.030 and +0.026, intervals above zero). The
  partial ROC area up to 10% false alerts is lower for all three (-0.05 to -0.07), so the small gain
  lies at false-alert rates a monitoring team would not accept.
- The higher recall at the registered threshold is bought with more false alerts, and **no method
  holds the 5% budget in any arm**. It is not an advantage at equal false alerts.

## Operating points

| Method (short loads) | ROC area | Average precision | Recall | False alerts | Matched 5% | Matched 10% | Matched 20% |
|---|---:|---:|---:|---:|---:|---:|---:|
| declared rules | 0.795 | 0.710 | 0.64 | 0.10 | 0.60 | 0.63 | 0.67 |
| distribution distance | 0.609 | 0.454 | 0.26 | 0.10 | 0.21 | 0.27 | 0.37 |
| nearest neighbours | 0.652 | 0.480 | 0.38 | 0.18 | 0.23 | 0.31 | 0.42 |
| isolation forest | 0.567 | 0.375 | 0.19 | 0.12 | 0.11 | 0.17 | 0.30 |
| rules + nearest neighbours | 0.825 | 0.698 | 0.75 | 0.21 | 0.54 | 0.61 | 0.70 |
| rules + isolation forest | 0.802 | 0.667 | 0.68 | 0.17 | 0.49 | 0.57 | 0.67 |
| rules + distance + nearest neighbours | 0.821 | 0.684 | 0.75 | 0.20 | 0.50 | 0.60 | 0.70 |

Matched-rate recall reads the ROC curve with the evaluation labels. It is retrospective and is not
a policy that can be deployed.

- **The false-alert budget is not held even with 148 to 200 validation loads.** More validation
  loads lowered the rules' clean false-alert rate from 0.19 (original unit) to 0.09, but the
  intervals still reach above 0.10. The loads are ordered in time and later loads differ from the
  validation loads; clean rule scores are correlated from one load to the next (lag one, 0.18).
- Against their own learned parts, the pipelines are clearly better (average precision +0.20 to
  +0.29).
- In the original-unit arm every pipeline ranks worse than the rules (average precision -0.15 to
  -0.22, all intervals below zero). In the replay arm: -0.13 to -0.19.

## A defect in the pilot's threshold, and what it changes

The pilot ranked each validation load among a set that contains it and each later load among a set
that does not. With 20 validation loads this set the hybrid thresholds too low. The replay
reproduces the pilot's figures under the pilot's rule, then applies the registered rule:

| Method (12 pilot clusters) | Recall / false alerts, pilot rule | Recall / false alerts, registered rule |
|---|---|---|
| declared rules | 0.70 / 0.22 | 0.67 / 0.16 |
| rules + nearest neighbours | 0.78 / 0.29 | 0.23 / 0.12 |
| rules + isolation forest | 0.72 / 0.27 | 0.10 / 0.07 |
| rules + distance + nearest neighbours | 0.80 / 0.38 | 0.19 / 0.09 |

**The pilot's higher hybrid recall was mostly an effect of that threshold.** With 20 validation
loads a load alerts only when it is more extreme than every validation load, and combined scores
rarely are. The pilot's ranking results (ROC area, average precision) do not depend on the
threshold and stand. The pilot document is kept unchanged.

## By mechanism (short loads)

Recall at the matched 5% rate, rules then rules + nearest neighbours.

| Mechanism | Rules | Pipeline |
|---|---:|---:|
| duplicate load, null block, null spike, partial load, schema drop | 0.97 to 1.00 | 0.75 to 0.83 |
| change of spread | 0.05 | 0.31 |
| distribution shift | 0.27 | 0.46 |
| stuck value | 0.13 | 0.19 |
| stale batch | 0.42 | 0.25 |
| unit change | 0.73 | 0.66 |
| silent corruption | 0.06 | 0.07 |

The learned stage adds detections where the rules are weak (change of spread, distribution shift)
and loses them where the rules are nearly perfect, because one combined score spends the same
alert budget on both. Alerting on rules and learned stages as separate, separately budgeted
channels is a hypothesis for a later registered study; it was not run here.

Under the registered threshold, the short-load pipelines find 0.05 to 0.12 of faulty loads that the
rules miss and lose 0.003 to 0.007 that the rules find, at about twice the false alerts.

## Injections that did not change the load

Every failed validator check in the three arms is a selected load delivered unchanged (127 of
23,760 in the replay, 20 of 26,136 in the original unit, 1,431 of 252,252 in the short arm), cell
by cell. In the replay these are the pilot's 127 failures: 46 stuck-value loads that stayed clean,
and 70 unit-change and 11 silent-corruption loads that the pilot left labelled faulty. Nine of
every ten were therefore an injection that changed nothing, not another validity fault.

Three labellings were analysed: as run (the pilot's), effective (an unchanged load is clean) and
intended (every selected load is faulty). No method's figure moves by more than 0.003 and no
contrast changes sign. The conclusions do not depend on this choice.

## Ramp against step on real series

The second level-shift injector was applied to the 23 long tables (one column, 20 seeds; see the
protocol). Figures: `ramp.json` in the same evidence folder. A linear ramp with the same length and
peak as a step is harder to detect for all three temporal detectors at all three heights: ROC area
lower by 0.06 to 0.12 for the two forecasting residuals and by 0.13 to 0.16 for the z-score. On the
synthetic series the difference was large for the z-score and the seven-day residual and small for
the linear forecast.

## Cost and upkeep

Stage seconds per cluster (short loads, machine shared with other work, indicative only): rules
0.13, distribution distance 0.08, nearest neighbours 0.27, isolation forest 0.77. A pipeline costs
the sum of its stages and one more validation pass, and adds a fitted model to version, refit and
watch. Controlled cost measurements are in `isolated_cost_results_2026-12-24.md`.

## Limits

- Injected faults on public tables; no production incident is involved.
- The short-load arm is a different scientific unit: a load covers less time and its profile is
  noisier. Its figures are not merged with the other arms.
- Smaller loads add no independent evidence; the unit of inference stays the source cluster.
- Nine primary contrasts without multiplicity correction.
- The tables were already exposed, so nothing here is confirmatory.
