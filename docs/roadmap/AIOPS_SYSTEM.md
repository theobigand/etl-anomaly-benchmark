# Operational detection, diagnosis and console (#355, #356, #359, #360, #361, #363)

**Development evidence only.** Every number here comes from a simulator or from single fault injections on one machine,
produced under the draft [AIOPS_PROTOCOL](AIOPS_PROTOCOL.md), revision 3. No campaign is authorized; nothing here is a
scientific result, a statement about real operation, or pooled with benchmark or project telemetry. Records:
`verification/evidence/aiops_2026-12-24/`. The generator, the written rules and the dependency graph share an author.

```
make aiops            # model lifecycle, then detection, correlation, diagnosis, prediction: build/aiops/
make incident-drill   # seven faults on a real Kafka to PostgreSQL pipeline (Docker, about 9 minutes)
make incident-drills  # five such runs and the counts per fault (about 50 minutes)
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

## Reliability round: detectors under workload change (#491)

Plan recorded before evaluation: [AIOPS_RELIABILITY_PLAN](AIOPS_RELIABILITY_PLAN.md). 30 candidates, each calibrated on
normal workload only and on all five conditions; selection and evaluation on separate new periods; every pool also
scored with the healthy lead of each faulty period removed. Records: `verification/evidence/aiops_reliability_2026-12-24/`.

**No configuration qualifies.** None was eligible on the selection periods, so no detector replaces the written rules
and the system stays advisory. The evaluation pools had about 245 incidents and 36,000 to 64,000 healthy runs per
condition and view.

* The plan's rule for which configuration to describe when none is eligible (highest minimum recall among those within
  both alert limits) picked a detector that almost never fires: calibration on all conditions pushed several score
  thresholds out of reach. The rule was applied as written; the closest configurations below are the best of their
  family, evaluated under the same plan, and are descriptive only.

| Configuration (calibrated on all conditions) | Recall, range over conditions and views | False per 1,000, worst | Healthy flagged, worst | Fails |
|---|---|---:|---:|---|
| Boosted trees on residual signals | 0.86 to 0.99 | 7.4 | 1.3 % | false alerts under sudden change |
| Logistic regression on residual signals | 0.84 to 1.00 | 13.5 | 3.1 % | false alerts under sudden change |
| Logistic regression on rolling-normalised signals | 0.78 to 0.94 | 6.1 | 1.8 % | false alerts under recurring change, recall in one view |
| Written rules, calibrated on normal only (current) | 0.87 to 1.00 | 14.4 | 92.9 % | false alerts and flagged share |

* Residual and load candidates were designed knowing how the simulator produces a workload change. On the transfer
  families the two residual models fall to a recall of 0.47 and 0.50.
* **A limit of the scenario itself.** Under sudden change (1.5 times the load on a platform 1.6 times slower) the
  simulated pipeline is saturated: median data age in healthy periods is about 30 minutes against 5 seconds normally,
  and the backlog keeps growing. The truth calls these runs healthy because they also happen without any fault. A
  detector that alerts there may be right, and staying quiet may not be a sensible requirement. Nothing was changed in
  this evaluation; the conditions should be revisited, with the owner, before another protocol is submitted.

## Reliability round: abstention (#492)

144 rules compared on validation periods. Adopted on evaluation periods (the share of given names that are right rose
by 0.13 to 0.24, paired 95 % interval): the named component needs a moved signal of its own, a signal counts when seen
on any two runs of the window, the two best candidates differ by 0.3, and a probability calibrated on training alerts
is at least 0.7.

| Evaluation periods (227 identifiable incidents, 187 false alerts) | Before | After |
|---|---:|---:|
| Component named (coverage) | 0.88 | 0.53 |
| Correct, counting abstention as a miss | 0.82 | 0.49 |
| Confidently wrong | 5.7 % | 4.4 % |
| Names a cause on a false alert | 32 % | 1.1 % |
| Right among all names given | 0.72 | 0.90 |

* The gain is mostly silence on false alerts; on true incidents the price is large and confident errors stay far above
  the 1 % the readiness condition asks.
* On the unseen families coverage falls to 0.39, below the half the rule was required to keep on development families.
* Unidentifiable incidents: 18, all abstained on, before and after. Fault type, affected components, propagation and
  several causes stay separate tasks and are recorded in `abstention.json`; type rules 0.79, propagation edges
  precision 0.58 and recall 0.75.
* **The calibrated part does not transfer to the live stack** (see the drills).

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

**Prediction.** Three things are kept apart.

| Class | What the records show |
|---|---|
| Forecast before the initiating cause starts | **none**: simulated causes start at random times with no precursor, so nothing can be forecast; the 8 of 63 warnings raised before the cause are chance |
| Early detection, after the cause starts and before the service is affected | 55 of the 63 warnings, 15 runs horizon, boosted trees |
| Ordinary detection | the detection table above |

At that horizon average precision is 0.19 for trees and 0.16 for logistic regression against 0.10 for a latency trend
(base rate 0.03); on unseen families the gain over the trend is not separable from zero. This was not optimised further.
Do not use it for action.

## Live drills, five repetitions

`make incident-drills`: five runs, each with fresh broker and database containers and its own healthy baseline, seven
faults in the same order and at the same strength. Delays are at a resolution of one second.

| Fault | Detected | Named right without the new rule | Named wrong without it | Named right with it | Named wrong with it | Unnamed with it, and why |
|---|---:|---:|---:|---:|---:|---|
| warehouse lock | 5/5 | 5 | 0 | 0 | 0 | 5, possibly a false alert |
| defective events | 5/5 | 5 | 0 | 1 | 0 | 4, possibly a false alert |
| duplicated events | 5/5 | 5 | 0 | 0 | 0 | 5, possibly a false alert |
| slowed consumer | 5/5 | 0 | 5 (host) | 0 | 0 | 5, ambiguous causes |
| crashing consumer | 5/5 | 0 | 0 | 5 | 0 | none |
| paused broker | 5/5 | 5 | 0 | 0 | 0 | 5, possibly a false alert |
| stopped producer | 5/5 | 5 | 0 | 0 | 0 | 5, possibly a false alert |
| all | 35/35 | 25 | 5 | 6 | 0 | 29 |

40 alerts, of which 5 (one per run) fell outside any injection.

* **The rule adopted on the simulator is not usable on the live stack.** It removes the five wrong names and recovers
  the crash loop, but silences 24 of the 25 names that were right. The probability it applies was calibrated on
  simulated signal sizes and does not carry over. It therefore governs the simulated console records only; nothing
  live depends on it, and it should not be deployed on real signals without calibration on them.
* The five repetitions gave the same outcome for every fault but one. They show that the behaviour is stable on this
  machine, not how it varies: faults, strengths, order and load did not change, so this is close to one observation per
  fault. None of these counts is an operational detection or diagnosis rate.

## Reproducibility of model versions

The same code, seeds and locked packages gave identical artifacts twice on macOS arm64. On Linux (arm64 and amd64) the
simulator's values differ from macOS in the last bits (1,959 of 163,200 values, at most 2.7e-14 relative), so the
training digest and the version differ. Rules and weighted z parameters then agree to 2.3e-16, logistic regression to
4.6e-7 (its solver stops at a tolerance), and all 9,600 decisions per model are the same. Accepted for reproduction:
identical decisions on a probe set and parameters within 1e-12 (closed forms) or 1e-5 (logistic), tolerances set after
seeing these differences and about twenty times above them. Version digests stay the exact integrity check:

```
python research/model_lifecycle.py --compare one.json other.json
```

## Console (#363)

The Grafana dashboard `incident-investigation` reads Loki: status, component, leading cause type and other candidates,
confidence margin, supporting and contradicting evidence, missing telemetry, suggested propagation, interacting
incidents, recovery, recommended checks, model version and status, diagnosis version. It is read-only and runs no
action. Candidates are never shown as verified causes.

## Records and tracking (`research/mlflow_import.py`)

MLflow holds derived copies; the sealed store and the committed records stay authoritative.

| Experiment | Content |
|---|---|
| `scientific/sealed-runs` | one run per distinct result file of the durable store: 17,097, all with bytes listed in a manifest |
| `scientific/tuning-records` | default and tuned records of one committed tuning study |
| `operational/incident-model` | model versions, promotions and gate metrics |
| `operational/incident-evaluation` | one run per detection method, budget and pool of a development evaluation |

### Reconciliation of the tracked runs

The earlier statement of 17,258 tracked runs was wrong: that was the number of result files processed. The 197 files
in no manifest are all under `pilot_merged_replay_2026-12-04`, a merged view whose files are byte-identical copies of
manifest-listed files of the first pilot (153) and its rerun (44); every file of those 197 directories is identical.
They were never separate runs. Each tracked run now carries `etl.verification` and the manifest path of its bytes, copies
are not imported from their own path, and a run whose bytes no manifest holds would be marked `unverified` and left out
of comparisons (none today). No manifest was written and no store file changed.

Against the evidence ledger of 2026-12-23 (16,989 stored results, of which 16,971 distinct configurations are used): all
16,989 are tracked; the other 108 tracked runs are the three duplicate-record studies (36 each). MLflow keeps the 18
superseded results the ledger does not use. Studies whose records are not run directories (hybrid, temporal, latency,
telemetry) are out of the copy's scope.

## Remediation readiness (#362)

No automatic action is implemented, and **none is justified**.

| Requirement in the protocol | Observed (development) | Met |
|---|---|---|
| Component right for at least 95 % of each family, lower bound above 90 % | 0.46 to 1.00 by family with the graph method | no |
| Confidently wrong below 1 % | 4.5 to 4.9 %; a wrong confident answer in the live drill | no |
| Abstains on at least 95 % of unidentifiable incidents | 93 % at best | no |
| A qualified detector | none across workload changes | no |
| Stated preconditions, reversible action, bounded impact, a person told | not designed | no |

Reassessed on 2026-12-24 after the reliability round: **still not met**, on every line. No detector qualifies under
workload change; with the adopted abstention rule confident errors are 4.4 % against the 1 % required; component
accuracy by family is lower still once abstentions count as misses; the rule does not transfer to live signals;
preconditions and rollback are not designed. The architecture stays recommendation only and #362 stays blocked.

What could be considered first, once a qualified detector and authorized evidence exist: actions that change nothing
that must be undone and cannot lose data, such as collecting extra diagnostics or notifying a person with the evidence.
Restarting a consumer, releasing a database session, pausing a producer or replaying events change state and need their
own preconditions, rollback and measured wrong-action rate. Until then the system recommends and a person decides.
