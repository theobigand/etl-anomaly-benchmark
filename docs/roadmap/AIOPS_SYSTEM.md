# Operational detection, diagnosis and console (#355, #356, #359, #360, #361, #363)

**Development evidence only.** Every number here comes from a simulator or from single fault injections on one machine,
produced under the draft [AIOPS_PROTOCOL](AIOPS_PROTOCOL.md), revision 3. No campaign is authorized; nothing here is a
scientific result, a statement about real operation, or pooled with benchmark or project telemetry. Records:
`verification/evidence/aiops_2026-12-24/`. The generator, the written rules and the dependency graph share an author.

```
make aiops            # model lifecycle, then detection, correlation, diagnosis, prediction: build/aiops/
make incident-drill   # seven faults on a real Kafka to PostgreSQL pipeline (Docker, about 9 minutes)
make mlflow-records   # local MLflow (project etl-records, kept volume) with derived copies
```

## Scenarios

`research/incident_world.py` simulates source, broker, processor, warehouse and marts on one host as queues with
capacities, one run per minute, 240 runs per period, 17 signals in six telemetry kinds. A symptom can appear upstream
of its cause (backpressure), downstream (starvation) or everywhere (shared host). Ground truth is the difference between
a period and its twin generated with the same random numbers without the fault; no diagnostic reads it. Healthy periods
contain traffic surges, harmless error bursts and isolated spikes; signals arrive late or not at all.

| Pool | Families | Use |
|---|---|---|
| development | source outage and slowdown, bad data, broker outage, processor degradation and crash loop, warehouse lock, host contention, two independent faults, recurrence, a cause hidden by lost telemetry | fitting, calibration, test |
| transfer | silent stall, duplicate redelivery, slow warehouse growth, broker slowdown, cascade | never fitted |
| reserved | five families named in the protocol | generation raises `PermissionError` until authorized |

Workload conditions: unchanged, sudden, gradual, temporary and recurring change of load and platform speed.

## Alert measure

Budget: 5 false alerts per 1,000 healthy runs, and at most 5 % of healthy runs flagged. The second limit was added on
2026-12-24 after the first run showed that an alert which never clears meets the first one: under sudden change the
cumulative-sum detector flagged 98 % of healthy runs with full recall and "met" the budget. That run is kept in
`superseded_without_flagged_share_limit/`. Thresholds are set on healthy validation runs to half of both limits.

## Detection (238 incidents, 64,567 healthy runs; transfer pool 100 periods)

| Method | Recall, test | False per 1,000 | Healthy flagged | Recall, transfer |
|---|---:|---:|---:|---:|
| Boosted trees | 0.98 | 2.1 | 0.5 % | 0.69 |
| Logistic regression | 0.98 [0.95, 0.99] | 2.1 | 0.9 % | 0.79 |
| Weighted / availability fusion of kinds | 0.90 | 2.1 / 2.4 | 2.7 / 2.5 % | 0.65 |
| Maximum fusion | 0.89 | 2.6 | 1.3 % | 0.65 |
| Written rules | 0.88 [0.84, 0.92] | 2.5 | 0.5 % | 0.69 |
| Exponentially weighted z | 0.88 | 1.0 | 2.2 % | 0.81 |
| Rolling z | 0.80 | 2.6 | 0.5 % | 0.77 |
| Best single kind (metrics) | 0.77 | 2.7 | 1.5 % | 0.62 |
| Cumulative sum, static robust z | 0 | 0 | 0 | 0 |

* The two zeros are real: no threshold of these two scorers stays within both limits, so they never fire.
* Learned methods beat the rules on families they were fitted on and not on unseen families, where a simple weighted z
  does best. Combining one scorer per telemetry kind is worse than one model over all signals.
* Alone, data quality reaches 0.70, traces 0.65, logs 0.49, infrastructure 0.41, job events 0.21.

## Models under workload change, and adaptation

A model qualifies only if it meets the requirement on every validation condition. **None does.** Logistic regression,
the rules, rolling and weighted z qualify on the unchanged condition and fail under at least one change, mostly by
flagging far too many healthy runs. The deployed state is therefore the written rules in **advisory mode**: every alert
is labelled unqualified and goes to a person.

| Replayed window | Trigger | Outcome |
|---|---|---|
| Unchanged | none | no action |
| Sudden, gradual, recurring change | input drift, quality below requirement | retrained; no challenger passed the gate |
| Temporary change | input drift, quality below requirement | a logistic challenger passed in the trial registry; no rollback after the change reversed |
| Any, without outcomes | input drift | `investigate`: a person is asked, nothing is retrained |

Drills: a deployment that fails while writing leaves the champion unchanged; a damaged champion file serves the previous
version; a model written for other scoring code is refused (the first run of this revision silently served one left by
the previous version of the code).

## Correlation

Grouping alerts of the components into records, test pool:

| Grouping | Same-incident pairs: precision / recall | Incidents kept in one record | Records mixing two incidents |
|---|---|---:|---:|
| none | – / 0.00 | 0.25 | 0 |
| time | 0.47 / 0.90 | 0.90 | 14 |
| time and dependency topology | 0.50 / 0.49 | 0.60 | 11 |

Topology costs more grouping than it saves in wrong merges. Neither is good enough to merge records unattended.

## Diagnosis

Alerts come from the deployed rules (28 of 238 incidents undetected, 157 false alerts). "Of all" counts an abstention
as a miss. The affected pool of 223 identifiable incidents is used for cause and component.

| Component method | Correct of all | Coverage | Confidently wrong | Names a cause on a false alert | Unseen families |
|---|---:|---:|---:|---:|---:|
| First observed anomaly | 0.21 | 0.37 | 0.16 | 0.44 | 0.03 |
| Most anomalous | 0.19 | 0.53 | 0.34 | 0.50 | 0.02 |
| Most upstream | 0.40 | 0.92 | 0.53 | 0.54 | 0.06 |
| Dependency-graph explanation | 0.83 | 0.88 | 0.05 | 0.47 | 0.65 |
| Boosted trees | 0.86 | 0.91 | 0.05 | 0.80 | 0.52 |

* The first signal to move is usually not the cause.
* The dependency graph is written by hand and matches the simulator's edges, so its accuracy and its propagation scores
  (precision 0.59, recall 0.71, against 0.10 and 0.22 for time order) are favoured by construction. **No causal
  discovery is claimed.**
* Cause type: rules 0.82, centroid 0.80, trees 0.82 of all; on unseen families 0.63, 0.36, 0.25.
* On unidentifiable incidents methods abstain 80 to 93 % of the time, not always.
* Every method names a cause for about half or more of false alerts. A named candidate is not evidence of an incident.

**Prediction.** Fifteen runs ahead, average precision is 0.19 for trees and 0.16 for logistic regression against 0.10
for a latency trend (base rate 0.03). Of the 63 incidents the trees warn about, 55 warnings come after the cause had
already started: this is early detection of a developing fault, not forecasting. On unseen families the gain over the
trend is not separable from zero. Do not use it for action.

## Live drill

Seven faults injected once each into a real producer, broker, consumer and database (table lock, defective and
duplicated events, slowed and crashing consumer, paused broker, stopped producer). All seven raised an alert within
2 s; one alert fell outside any injection. The component was right for five. The slowed consumer was attributed to the
host, which the drill does not measure, so it could be blamed from consequences alone. The crash loop was left
unnamed: restarts came every few seconds and never persisted long enough to count. One trial per fault shows that the
methods run on real signals; it estimates no rate.

## Console (#363)

The Grafana dashboard `incident-investigation` reads Loki: status, component, leading cause type and other candidates,
confidence margin, supporting and contradicting evidence, missing telemetry, suggested propagation, interacting
incidents, recovery, recommended checks, model version and status, diagnosis version. It is read-only and runs no
action. Candidates are never shown as verified causes.

## Records and tracking (`research/mlflow_import.py`)

MLflow holds derived copies; the sealed store and the committed records stay authoritative.

| Experiment | Content |
|---|---|
| `scientific/sealed-runs` | 17,258 completed exploratory, pilot and sensitivity runs of the durable store; 17,061 result files match a store manifest and 197 are listed in none |
| `scientific/tuning-records` | default and tuned records of one committed tuning study |
| `operational/incident-model` | model versions, promotions and gate metrics |
| `operational/incident-evaluation` | one run per detection method, budget and pool of a development evaluation |

## Remediation readiness (#362)

No automatic action is implemented, and **none is justified**.

| Requirement in the protocol | Observed (development) | Met |
|---|---|---|
| Component right for at least 95 % of each family, lower bound above 90 % | 0.46 to 1.00 by family with the graph method | no |
| Confidently wrong below 1 % | 4.5 to 4.9 %; a wrong confident answer in the live drill | no |
| Abstains on at least 95 % of unidentifiable incidents | 93 % at best | no |
| A qualified detector | none across workload changes | no |
| Stated preconditions, reversible action, bounded impact, a person told | not designed | no |

What could be considered first, once a qualified detector and authorized evidence exist: actions that change nothing
that must be undone and cannot lose data, such as collecting extra diagnostics or notifying a person with the evidence.
Restarting a consumer, releasing a database session, pausing a producer or replaying events change state and need their
own preconditions, rollback and measured wrong-action rate. Until then the system recommends and a person decides.
