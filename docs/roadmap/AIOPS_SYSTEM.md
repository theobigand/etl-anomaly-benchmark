# Operational model, incident diagnosis and console (#355, #356, #359, #360, #361, #363)

Synthetic operational scenarios only. Every number here is an exploratory development check of
[AIOPS_PROTOCOL](AIOPS_PROTOCOL.md), not a scientific result, and none is pooled with benchmark or
project telemetry. Records: `verification/evidence/aiops_2026-12-23/`.

```
make aiops            # lifecycle, then diagnosis: build/aiops/{lifecycle,diagnosis}.json, incidents.jsonl
make mlflow-records   # local MLflow (project etl-records, kept volume) with the derived copies
```

## Model lifecycle (`research/model_lifecycle.py`)

* **Requirement:** decide from one run's telemetry and data-quality observations whether to raise an incident.
  `incident_diagnosis` consumes the decision; the console shows it.
* **Versions:** a JSON document whose version is the digest of its content. No pickle. `Registry` keeps the champion,
  the previous one and an append-only history; MLflow receives a copy of each promotion.
* **Promotion** needs all of: at least 30 validation incidents, false alerts within twice the 5 % budget, at most 5 ms
  per run, recall not lower, and better recall or fewer false alerts.
* **Result:** on validation the logistic challenger tied with the written rules (recall 1.00, false alerts 4.7 %), so
  the rules stay deployed. On the held-out runs the challenger did better (1.00 and 3.1 % against 0.99 and 7.8 %); test
  runs are not used to promote. The deployed rules exceed the 5 % budget on test.
* **Fail-safe:** an altered or missing champion serves the previous version, then the rules. `verify_deployment` rolls
  back when the previous champion does better on fresh runs.

## Monitoring and adaptation

Input and prediction drift are the population stability index against the training runs (limit 0.25); quality drift is
a recall fall above 0.1 or false alerts above twice the budget, only where outcomes are known; latency is reported.
A trigger retrains on recent labelled runs and passes the same gate; drift alone promotes nothing.

| Replayed window | Trigger | Outcome |
|---|---|---|
| Unchanged | none (prediction PSI 0.02) | no action |
| Platform three times slower | duration inputs, prediction, false alerts 74 % | retrained and promoted (8.5 % false alerts at the gate) |
| Failures without error span or log | error inputs, prediction PSI 0.86 | retrained and promoted, on a small margin (recall 0.949 against 0.944, more false alerts) |

The second promotion shows a weak point of the gate: once the change is withdrawn the adapted model detects less than
the rules (0.95 against 0.997), below the 0.1 fall that triggers the automatic rollback.

## Correlation and fusion (#360)

* Deduplication on the scenario catalog: 56 failed events give 12 incident records for 14 injected incidents, none
  mixed. The two missed ones are slow runs with no failed event.
* Propagation: the dependency incident lists the upstream run's transform stage before the downstream load.
* Detection by modality at a 5 % validation budget (recall, false alerts on test): data quality 0.43 and 8 %; metrics
  and traces 0.72 and 0 %; logs 0.80 and 55 %; all telemetry 0.88 and 55 %; all five 1.00 and 56 %. Combining did not
  help at the budget: the log scorer does not transfer to templates held out from training.

## Root cause and prediction (#361)

On 138 held-out incidents. A family may abstain; "of all" counts an abstention as a miss.

| Family | Names | Coverage | Correct when named | Correct of all |
|---|---|---:|---:|---:|
| Rules | cause kind | 0.93 | 0.45 | 0.42 |
| Statistical (nearest centroid) | cause kind | 0.70 | 0.92 | 0.64 |
| Topological | stage | 0.73 | 1.00 | 0.73 |
| Causal graph | stage | 0.73 | 1.00 | 0.73 |

The two localisers give the same answers: each run signals at most one stage, read from its own log or span, so their
1.00 is by construction and says nothing about causal discovery. The generator and the rules share an author.

**Prediction is not feasible on this corpus.** From observations before the onset, average precision is 0.71 against a
base rate of 0.68, and a previous-duration threshold does as well. Only gradual degradation carries a planted precursor.

## Console (#363)

The Grafana dashboard `incident-investigation` reads Loki: counts, the timeline with status, cause candidates, advice
and recovery, and the related failure, retry and data-check lines; `trace_id` opens Tempo. It is read-only, adds no
interface and runs no action. `python research/incident_diagnosis.py --out DIR --from-logs LOG... --log incidents.log`
builds the records from pipeline logs.

## Scientific and operational tracking (`research/mlflow_import.py`)

| Experiment | Content | Source kept as |
|---|---|---|
| `scientific/sealed-runs` | 1,125 runs of the non-UCI study, read from the durable store | digest of each `result.json` |
| `scientific/tuning-records` | 50 default and tuned records of one committed tuning study | digest of the study file |
| `operational/incident-model` | promotions of the deployed model with gate metrics | model version |

`compare` reads the runs back and fails when their count differs from the study report. MLflow is a derived copy;
the sealed records stay authoritative. The MLflow model registry is not used: the file registry is what is deployed.
