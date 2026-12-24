# DR-0008: operational scenarios, alert limits and model gates

Date: 2026-12-24. Status: accepted, approved by the owner.

## Decision

1. Operational methods are developed against a queue simulator with twin-run ground truth and checked by fault
   injection on the live local stack. Both stay separate from benchmark evidence.
2. An alert budget has two limits: false alerts per 1,000 healthy runs and the share of healthy runs flagged.
3. A model qualifies only on every workload condition. Without a qualified model the written rules run in advisory mode.
4. A stored model names the version of the scoring code it was written for and is refused otherwise.
5. No automatic remediation. Diagnosis produces candidates with evidence.

The live fault drill, `platform/incident_drill.py`, belongs to the AIOps domain of the boundary map
(`docs/architecture/boundaries.json`): it sits with the platform scripts but exercises the incident
detectors and imports nothing from the industrial platform.

## Why

* A count of false alerts alone rewards an alert that never clears.
* Averaging over conditions would hide that a model fails under one of them.
* A model file that outlives its code was served and marked qualified.

## Not chosen

A vector database or language model (no comparison requires one), a streaming feature store, the MLflow model registry
(see DR-0007), automatic actions.
