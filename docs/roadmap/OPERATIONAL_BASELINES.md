# Operational baselines (#178)

`research/operational_baselines.py` provides the mandatory simple baselines for operational detection. Each scores
point-in-time feature rows (`OPERATIONAL_FEATURES.md`); a higher score is more anomalous. No score reads the incident
manifest.

| Baseline | Kind | Score |
|---|---|---|
| `FailureCount` | fixed rule, not supervised | failed attempts of the run so far |
| `RobustZ(feature)` | statistical, not supervised | `(x - median) / MAD` of a feature on training rows; undefined values score 0 |
| `Logistic` | classical, **supervised** | logistic regression on the numeric features, trained on rows labelled by incident membership |

## Alert budget and evaluation

The threshold is chosen on training runs only (`threshold_for_budget`): at most `budget` per 1000 normal training runs may
alert (`AIOPS_PROTOCOL.md` fixes the budgets before results). `evaluate` then reports, on the test side and per incident:
detected and missed incidents, recall with its denominator, the detection delay of each incident (`None` for a missed one,
censored and never dropped), false alerts (alerted runs that belong to no incident) and the number of normal runs behind them.
An alert counts only at or after the incident start. Several runs of one incident are one detection.

Evaluation splits come from `LEAKAGE.md` (chronological or scenario-held-out) and must pass `audit` first.

## Scope

Synthetic operational scenarios from `INCIDENT_CATALOG.md` only; the tests show, for example, that a failure-count rule
detects every failing fault kind and misses the slow run, which is the kind of limit a duration baseline addresses. These
are development checks of an exploratory protocol; no number here is a scientific result or a statement about real
operations, and scientific runs await owner authorization.
