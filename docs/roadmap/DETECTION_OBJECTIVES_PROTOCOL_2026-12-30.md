# Does the best detector depend on what is to be detected? (frozen)

Committed before any measure below was computed. Later changes are amendments recorded here with their reason.

## Status

Secondary analysis of scores stored by the multi-dataset study of 2026-12-23 (`natural_temporal_2026-12-23/`). No
detector is fitted again. The labels, the ranking areas and the recall and false-alert figures of those runs had been
read before, so this is exploratory. The datasets are annotated operations telemetry (MetroPT-3, IBM, PreDist), not
ETL data; they are never pooled. Labels mark windows, not rows.

## What existed before

Delay, onset, recovery and state were separated on injected propagation experiments and on single natural cases; the
stored studies above report rows flagged and events detected, not the same episodes under each objective, and no
chance reference. Localisation cannot be tested on these scores: they hold one value per row and no component label.

## Episodes and arms

An episode is a maximal run of labelled rows in one series. Primary arms: raw input, frozen, primary split, batch.
Secondary: temporal input; micro-batch and streaming arms (observation unit), where stored. Seeds of one detector are
averaged.

## Operating points

1. The alerts as stored, at the threshold each run set from past data only.
2. MetroPT-3 and IBM only (one series each): the threshold giving a 1% and a 5% share of alerted unlabelled rows.
   This uses the labels and is retrospective.

## Objectives

| Objective | Measure, per episode, averaged over episodes |
|---|---|
| Event | at least one alert inside the episode |
| Prompt onset | at least one alert in the first tenth of the episode (at least one row) |
| Delay | position of the first alert, as a share of the episode, over detected episodes |
| State | share of the episode's rows alerted; also over its last half |
| Recovery | of episodes alerted in their last tenth, the share with a non-alerted row within one tenth-length after the end |
| Healthy period | share of unlabelled rows alerted; separate alarms per 1,000 unlabelled rows |

**Chance reference.** For event, onset and state: the mean of the same measure over 1,000 circular shifts of each
series' alert vector (seed 20261230), which keeps the number and clustering of alerts. Results are reported as
measured and as measured minus chance.

## Comparison and what would follow

Within a dataset and operating point, detectors are ordered by each of event, onset and state (all minus chance).
Reported: the first detector under each and Kendall's tau between orders.

**The order depends on the objective** is called supported if, at the stored thresholds, in at least two of the three
datasets the first detector by event differs from the first by state and tau between those two orders is below 0.5;
otherwise it is inconclusive. With 3, 5 and 17 episodes, no interval is claimed and no detector is selected.
