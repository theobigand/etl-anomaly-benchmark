# Fault-operator applicability matrix (2026-12-04)

Operators are added only where they answer a different question from an existing one. A row is **wired** when the unit
executor can run it in real mode under a registered configuration (`operator`, `severity`, `preprocessing` are part of the
configuration digest); **catalogued** when `research/fault_protocols.py` implements it but the engine does not yet inject it
at unit level; **proposed** when neither exists. Ground truth is always the set of unit ids whose content was changed; an
injection that changes nothing fails `injection_effective` and is recorded as a failed participation, never silently dropped.

| Protocol (unit) | Operator | Mechanism class | Severity | Ground truth | Status | Detectors that apply |
|---|---|---|---|---|---|---|
| P-TAB (row) | scale | point anomaly, multiplicative | factor 3, 10, 30 | the changed row | wired (registered x10 in pilot; E1 3 and 30) | all nine, plus tabular constraint rule |
| P-TAB (row) | shift | point anomaly, additive in column SD | 2, 8 SD | the changed row | wired (E1) | all nine, plus constraint rule |
| P-TAB (row) | duplicate | duplicated record | n/a | the copy | catalogued | constraint rule (key uniqueness); distance-based detectors |
| P-TAB (row) | missing/invalid value | missing data, invalid code | share of cells | the changed row | proposed (needs a registered missing-value featurizer contract) | rules; ML only after imputation |
| P-TS (time_window) | level shift | collective anomaly, level | 2, 6, 12 SD | the (series, window) | wired (6 SD in pilot; 2 and 12 in E1) | all nine on window features |
| P-TS (time_window) | spike | point anomaly in a window | 4, 16 SD | the (series, window) | wired (E1) | all nine on window features |
| P-TS (time_window) | gradual drift, missing interval, delayed arrival | temporal shift, gaps, latency | ramp, gap length, lag | affected windows | proposed (window features need missingness and arrival-time columns) | to be defined |
| P-SEQ (event_sequence) | adjacent swap | ordering defect | n/a | the trace | wired (registered; pilot) | sequence rule baseline, all nine on bigram counts |
| P-SEQ (event_sequence) | drop event | missing step | n/a | the trace | catalogued | same |
| P-REL (relationship) | broken foreign key | referential-integrity violation | n/a | the child row | wired (registered; pilot) | foreign-key rule; ML only through child-row features |
| P-REL (relationship) | duplicate parent, inconsistent aggregate | relational inconsistency | n/a | affected rows | proposed | to be defined |
| P-NEST (nested_path) | path removal | schema violation, missing field | n/a | the (record, path) | wired (registered; pilot) | schema-path rule, all nine on path features |
| P-NEST (nested_path) | type change | schema violation, wrong type | n/a | the (record, path) | catalogued (`corrupt_path` mode `type`) | same |

## Priorities

1. **E1 (registered):** the four wired P-TAB and P-TS operator families at two severities each, plus the pilot operator on new
   clusters. These test mechanism and severity dependence of the rule-versus-ML contrast.
2. **E2 (next):** wire the three catalogued operators whose mechanism is distinct from an existing one: P-SEQ drop event
   (missing step versus order), P-NEST type change (wrong type versus absent field), P-TAB duplicate (record-level redundancy).
   Each needs an effectiveness check, tests, a registered amendment and a version label before any run.
3. **Later, needs design:** missing data and temporal operators. They change the detector input contract, so they are separate
   registered studies, not operators added to E1.

Variance observed under one operator is never assumed for another; every analysis keeps operators and severities separate.
