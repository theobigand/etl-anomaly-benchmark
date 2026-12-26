# Calibration under short history and drift: protocol (issue #523)

Committed before any value of this study was computed. Approved as recorded in
`APPROVED_DECISIONS_2026-12-26_RESEARCH_PROGRAMME.md`. Exploratory, injected faults, exposed data.

## What earlier work covers

`CALIBRATION_PROTOCOL_2026-12-24.md` compared rolling, weighted, drift-triggered and feedback
thresholds at 1% on three telemetry series with thousands of rows. It did not cover short histories,
rank cutoffs, finite-cutoff feasibility or batch loads. The hybrid follow-up and the matched-rate
replay showed that a 5% budget is not held on batch loads. Their results were seen before this
protocol was written.

## Data

The retained per-load scores of `hybrid_followup_2026-12-24` (artefact store); no detector is
refitted. Arms: `short` (22 clusters, 148 to 200 validation loads, primary), `original` and `replay`
(about 20 validation loads). Detectors: constraint rules, distribution distance, nearest neighbours,
isolation forest. Failed clusters stay listed.

Validation loads are clean and precede the test loads in time. A test stream holds its faulted loads
in place. At test position t a method may read the validation scores and the test scores before t.

## Methods (level 0.05, an alert is a score strictly above the cutoff)

History length n in 16, 17, 18, 19, 20, 21, 40, 80, 160, capped by the validation loads available
(longer lengths are not reported for an arm that lacks them).

| Name | Cutoff | Feedback |
|---|---|---|
| frozen linear | 0.95 linear quantile of the last n validation scores | none |
| frozen rank | k-th smallest of those, k = ceil(0.95 (n + 1)); none if k > n (abstention) | none |
| rolling linear, rolling rank | the same over the last n scores seen | none; faulted loads enter |
| rolling rank, censored | as rolling rank, leaving out test loads that raised an alert | none |
| weighted | smallest past score whose weighted share, with the new load given weight 1, reaches 0.95; weights halve every n loads; all past scores | none |
| adaptive | rank cutoff of the last n validation scores at level a; a(t+1) = a(t) + 0.01 (0.05 - alert); a kept in [0, 1] | none |
| adaptive, adjudicated | as adaptive, updated only on loads later confirmed unchanged | labels after scoring |
| matched (diagnostic) | smallest cutoff with at most 5% alerts on the unchanged test loads | **test labels**; not deployable |

Rolling, weighted and adaptive methods use n in 19, 20, 21, 40, 160.

## Measures and analysis

Per stream: recall on effectively faulted loads, false-alert rate on unchanged loads, share of loads
with no finite cutoff (abstention counts as no alert and is reported beside both). Each method is
also run on the untouched test stream. Per cluster, the mean over seeds, mechanisms and severities;
then the mean over clusters with a 95% cluster bootstrap, and paired differences from frozen rank at
the same n (frozen linear where frozen rank always abstains). Arms are never pooled.

**Drift regimes** use the calibration period only: a cluster and detector is "drifting" when a
two-sample Kolmogorov-Smirnov test between the first and second halves of the validation scores has
p < 0.01, otherwise "stable". A diagnostic, labelled as such, gives the same test between validation
and untouched test scores.

**Reference.** Under exchangeability without ties the rank cutoff alerts with probability
1 - k/(n + 1): 1/21 at n = 20, 1/20 at n = 19, and no finite cutoff below 19. Nothing here is claimed
to hold under drift.

**Not covered.** A frozen calibration set that already contains faults: validation faults were not
retained.
