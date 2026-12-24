# AIOps evaluation protocol (revision 3, draft, not approved) (#176)

Status: **draft, not approved**. It is separate from the frozen anomaly-detection benchmark protocols and amends none of
them. It reads no benchmark view and fits no benchmark detector. Until the owner records the authorization described at
the end, every result produced under it is a development check and not a scientific claim.

Revision 1 (2026-11-29) and the results obtained with it (`verification/evidence/aiops_2026-12-23/`,
2026-12-23) are known to the author of this revision. They are development evidence. They are not an independent test
of anything defined here.

**Amendment of 2026-12-24 (revision 3), made after a first run under revision 2.** A budget on false *alerts* alone can
be met by an alert that never clears: it is one alert per period, counted false only when the whole period is healthy.
In that run, detectors flagging up to 98 % of healthy runs under drift met the budget with full recall, and calibration
could select such thresholds. Revision 3 adds a limit of **5 % of healthy runs flagged**. It only removes models and
thresholds, never admits one. Everything produced before it, including that run and its test and transfer pools, is
development evidence (`verification/evidence/aiops_2026-12-24/superseded_without_flagged_share_limit/`). The reserved
families have not been generated.

## 1. Research questions

| Question | Task |
|---|---|
| At a fixed false-alert budget, how many injected incidents does each method detect, and how late? | detection |
| Does combining telemetry kinds beat the best single kind, and when does a kind make the result worse? | fusion |
| Are the signals of one incident grouped together, and overlapping incidents kept apart? | correlation |
| Is the initiating component, the fault type, the affected set and the propagation path identified? | diagnosis |
| Can an onset be anticipated from earlier observations, with useful lead time? | prediction |
| Does a model that satisfies the requirement keep satisfying it when the workload changes? | adaptation |

No confirmatory hypothesis is stated. All questions are descriptive with intervals.

## 2. Evidence classes

Each is reported alone and never pooled: (a) simulated operational scenarios, (b) failure injections on the live local
stack, (c) generated log corpora, (d) the project's own operational telemetry, unlabelled, (e) independently annotated
real evidence (none exists).

## 3. Observation model

One **run** is one tick of operation, one minute in the simulator. One **period** is 240 consecutive runs (four hours)
and is generated independently of every other period. A **healthy run** has no active incident. An **incident** is one
injected fault or one set of faults injected together as one family member; it starts when its cause first acts and ends
when the system has recovered.

## 4. False-alert measures and their denominators

An **alert** is a maximal group of flagged runs separated by at most two unflagged runs. A **false alert** overlaps no
incident.

| Measure | Numerator | Denominator |
|---|---|---|
| False-alert rate (budgeted) | false alerts | 1,000 healthy runs |
| False-alert rate per time | false alerts | hour of healthy operation (60 healthy runs) |
| False-positive rate | flagged healthy runs | healthy runs |
| Alert precision | alerts overlapping an incident | all alerts |
| Alert volume | all alerts | hour of operation |
| Incident recall | incidents overlapped by an alert | incidents |
| Detection delay | first alert run minus incident start | per detected incident; misses are reported, not imputed |

What the earlier figures meant: the 2026-12-23 "false-alert rate" was a **false-positive rate** among healthy
episodes, each episode being one pipeline run. Its 5 % budget is 50 flagged healthy runs per 1,000, ten times the primary
budget below, and the promotion rule of that date allowed 100. The "5 and 20 false alerts per 1,000 runs" of revision 1
were never applied. Earlier numbers are not converted or re-thresholded.

## 5. Operational requirement and budgets (recorded before any evaluation under revision 2)

* **Primary budget: 5 false alerts per 1,000 healthy runs** (about one per 3.3 healthy hours, two or three per shift).
  Secondary, reported only: 20.
* Thresholds are calibrated on healthy validation runs to **half** the budget being tested and half the flagged-share
  limit, to leave room for sampling error. They are never set on test periods.
* **A model qualifies** only if on every validation condition: at least 30 incidents and 2,000 healthy runs; false-alert
  rate at most 5 per 1,000 healthy runs and its one-sided 95 % upper bound at most 7.5; at most 5 % of healthy runs
  flagged; incident recall at least 0.80;
  at most 5 ms of scoring per run.
* **A challenger replaces a champion** only if it qualifies, is not worse on any condition (lower bound of the paired
  recall difference above -0.05, false-alert rate not above the champion's by more than 1 per 1,000), is better on at
  least one (recall difference with lower bound above 0, or false-alert difference with upper bound below 0), and then
  qualifies again on a later shadow window it was not selected on.
* **Rollback** when, on fresh labelled runs, the champion breaks the budget or the flagged-share limit while the previous version does not, or the
  previous version's recall is higher by more than 0.02 with a paired lower bound above 0.
* **No qualified model:** the written rules stay in use in advisory mode, every alert is labelled unqualified and goes to
  a person. No model is promoted on input drift alone, and none when outcomes are unavailable.
* Intervals resample periods (the independent unit), 2,000 resamples, fixed seed.

## 6. Scenario families and splits

Components: source, broker, processor, warehouse, marts, on one shared host. Ground truth (cause, root components,
affected components and the run each was first affected, propagation edges, recovery, whether the cause is identifiable
from the telemetry) is derived from the difference between each period and a fault-free twin generated with the same
random numbers. No diagnostic reads it.

| Pool | Families | Use |
|---|---|---|
| Development | source outage, source slowdown with low volume, bad data at source, broker outage, processor degradation (gradual), processor crash loop (intermittent), warehouse lock (backpressure), host contention, two independent faults, recurrence after recovery, blind spot (telemetry of the faulty component lost) | training, validation and test periods with disjoint seeds |
| Transfer | silent processor stall, duplicate redelivery, warehouse slow growth, broker slowdown, cascade with a second dependent fault | never used to fit or tune; run once after the code is frozen |
| Reserved | marts build fault, clock-skewed telemetry, partial source outage, host memory leak, mixed bad data and backpressure | **not generated** before authorization; the generator refuses |

Healthy periods include traffic surges, harmless error bursts and contradictory signals (errors logged by a component
whose behaviour is unchanged). Signals can be missing, late or noisy.

## 7. Leakage controls

Period identifiers carry no family; period order is shuffled; incident start times are uniform; every feature at run
`t` uses only observations available at `t` (late signals arrive late); thresholds and weights come from training and
validation only; the telemetry is checked for ground-truth vocabulary; transfer families are excluded from development
by the generator's pool argument.

## 8. Methods and baselines

Detection: fixed rules, robust z-score, rolling-baseline z-score (drift-aware), exponentially weighted z-score,
cumulative sum, logistic regression, gradient-boosted trees; each single telemetry kind; fusion by maximum, by
validation-weighted mean and by availability-weighted mean. A complex method is reported as better only if the paired
interval against the best simple baseline excludes zero.

Diagnosis tasks are scored separately: fault type (rules, nearest centroid, trees); initiating component (first
observed, most anomalous, most upstream, dependency-graph explanation, trees); affected components; propagation edges;
several causes. Metrics: top-1, top-3, mean reciprocal rank, coverage, accuracy counting abstention as a miss,
confident answers naming a component with no anomaly, confident answers on false alerts, abstention on unidentifiable
incidents. The dependency graph is given in advance: nothing here is causal discovery.

Prediction: the onset to anticipate is the first run at which a service signal (mart freshness, bad or duplicate share)
is materially affected; the runs before it, including a fault's silent build-up, are the population. Onset within 5, 15
and 30 runs; training periods precede test periods; baselines are the
base rate, the current anomaly level and a latency trend. Useful means: average precision above the best baseline with
a paired interval excluding zero, and positive lead time at the primary budget. A negative result is a result.

## 9. Sample sizes

A recall near 0.8 has a 95 % half-width of about 0.07 with 125 independent incidents, and 5 false alerts per 1,000
healthy runs means 100 expected false alerts in 20,000 healthy runs, a relative half-width near 0.2. The development
test pool and the authorized campaign therefore use at least 200 incidents and 20,000 healthy runs. Family-level
figures (fewer than 30 incidents) are descriptive only.

## 10. Remediation readiness

No action is automated unless all of the following hold on authorized evidence: initiating-component accuracy counting
abstentions at least 0.95 with lower bound above 0.90 on every family where the action would fire; confident-and-wrong
rate below 0.01; abstention on unidentifiable incidents at least 0.95; the action's preconditions are machine-checked;
it is reversible with a tested inverse; its worst effect if wrong is bounded and stated; a person is told before or
immediately after. Until then the system only recommends.

## 11. Limitations and reporting rules

The simulator, the fault families and the methods have one author: a method can profit from knowledge the author put in
both. Simulated scenarios say nothing about real incident rates. A diagnosis is a ranked candidate. Every table states
its pool, denominator and number of incidents. Development results are labelled as such wherever they appear.

**Open point recorded on 2026-12-24, nothing changed by it.** Under the sudden-change condition the simulated pipeline
is saturated, so periods without any injected fault have a data age of about half an hour. Whether staying quiet there
is a sensible requirement has to be decided, with the owner, before this protocol is submitted; no threshold,
condition or earlier result is altered retrospectively. Owner decisions on the limits and the reserved families:
[DR-0009](../architecture/decisions/DR-0009-advisory-operation-and-reserved-evidence.md).

## 12. Authorization

A campaign on the reserved families needs a record, written by the owner outside this file, approving: this protocol and
its budgets, the reserved families, their seeds and period counts, the splits, the metrics and reporting rules, and the
code commit to be run. No such record exists. The benchmark's experiment freeze is unaffected.
