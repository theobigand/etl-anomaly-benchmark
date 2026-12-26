# Clean history, false alerts and time order: protocol (#539)

Registered before any value of this study was computed. Exploratory, injected faults, exposed data, retained
scores. The owner approved the design on 2026-12-27.

## What is already answered

`CALIBRATION_STUDY_PROTOCOL_2026-12-26.md` (#523) showed that at level 0.05 frozen cutoffs alert on 11 to 28% of
unchanged loads from about 20 clean loads, on 10 to 14% from 80, and that no label-free update keeps both level
and recall. `CALIBRATION_PROTOCOL_2026-12-24.md` covered telemetry series at 1%. Neither separates the two causes
of the excess: a finite history, and loads that change over time. Neither reports how often one particular history
gives an acceptable rate, which is what a user of one history needs.

## Questions

1. If the loads were exchangeable, what would the rank cutoff guarantee, and do the retained scores match it?
2. How much of the excess false-alert rate comes from time order?
3. How long must a clean history be for a single history to stay at or below twice the level with probability 0.9?

## Theory

With `n` exchangeable clean scores without ties, the cutoff at their `k`-th order statistic,
`k = ceil((1 - a)(n + 1))`, alerts on a new clean load with probability `1 - k/(n+1) <= a` **on average over
histories**. For one history the rate is random, with a Beta(`n+1-k`, `k`) distribution; on a finite test stream
of `T` loads the alert count is Beta-binomial. Nothing is guaranteed when the scores drift.

## Data and conditions

The `short` arm of `hybrid_followup_2026-12-24` (22 clusters, 148 to 200 validation loads),
four detectors, all seeds. No detector is refitted. History lengths 20, 40, 80 and 140.
Level 0.05.

| Condition | History | Test loads |
|---|---|---|
| recent | the last `n` validation loads | the untouched test stream, in place |
| oldest | the first `n` validation loads | the same |
| exchangeable | `n` loads drawn without replacement from the pooled validation and untouched test scores | the remaining pooled scores, at most as many as the test stream; 500 draws with a fixed seed |

Recall applies the same cutoff to the effectively faulted loads of each faulted stream. In the exchangeable
condition it is the mean over the draws.

## Measures and reading

Per cluster: false-alert rate, recall, and whether the rate is at or below 0.10 (in the exchangeable condition,
the share of draws). Then the mean over clusters with a 95% cluster bootstrap. The **cost of time order** is
recent minus exchangeable, paired by cluster; it is called present when its interval excludes zero. The
theoretical share of histories at or below 0.10 is computed for each cluster's test length. A history length is
called **sufficient** under a condition when the share at or below 0.10 reaches 0.9.

Ties in constraint-rule scores break the continuity assumption; they make the rank cutoff conservative and are
reported as such. Arms with about 20 validation loads are not used: they cannot vary the length.

## Limits

Injected faults, batch loads cut from tables that are mostly not data-load histories, so their time order stands
for row order. One level. Drift is measured only through its effect on the rate.
