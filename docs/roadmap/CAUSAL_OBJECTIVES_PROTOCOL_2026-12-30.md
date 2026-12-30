# Event and state detection at thresholds set from the past only (frozen)

Committed before any figure below was computed. It follows `DETECTION_OBJECTIVES_PROTOCOL_2026-12-30.md`, whose
matched rates used the labels. Exploratory: the same telemetry datasets, not ETL data, outcomes seen before.

**Scores.** `temporal_quality_2026-12-23/`, which holds for every arm the scores of the rows before each evaluated
block and of the block. Raw representation, no smoothing; six detectors (z-score, interquartile rule, principal
components, nearest neighbours, isolation forest with its seeds averaged, linear forecast). Nothing is refitted.

**Operating points.** The threshold of each block is the 0.99 and the 0.95 quantile of the scores of its past rows
(nominal targets 1% and 5%). No label and no evaluated row enters. The achieved share of alerted unlabelled rows is
reported beside the target.

**Measures, objectives and chance reference:** those of the earlier protocol, on the evaluated rows.

**Comparison.** Within a dataset and target, detectors are ordered by event and by state (minus chance); Kendall's
tau and the first detector of each, with a 95% interval of tau over 1,000 resamplings of episodes (seed 20261230).
A dataset is **comparable** at a target only if the achieved rates of the six detectors are within a factor of two.

**Rule.** The order is said to depend on the objective at equal past-only calibration only if, at both targets, at
least two comparable datasets have different first detectors and tau below 0.5. Otherwise inconclusive.
