# Working taxonomy of ETL and data-platform anomalies (v0.2, 2026-12-11)

Status: working taxonomy, **not validated**. It is the machine-readable file `etl_anomaly_taxonomy.json` in readable form; `research/tests/test_taxonomy.py` checks that every operator it names exists in the code and that every registered operator appears here. Issue F-02. The council's earlier fifteen-type fault list is a proposal recorded in `docs/thesis-remediation/DESIGN_DECISION_2026-11-21.md`; its text was not recovered as a list here, so this version is built from the operators that exist and from candidate classes, not from that list.

## Dimensions

A fault is described on six independent dimensions, so that one anomaly is not confused with its symptom or its label: **mechanism** (how the data were altered), **symptom** (what an observer sees), **structure** (data structure affected), **stage** (pipeline stage where it enters), **unit** (experimental unit of detection) and **ground truth** (how the positive label is defined). Families below are a first level; leaves are the second. Families are candidate dimensions, not a final partition: a leaf may be reachable through more than one family (a duplicated load is both data-level and batch-level), and the primary family is the one of its registered operator.

## Families

- **D Data-level**: Anomalies of values or records that are visible without ordering or relations.
- **T Temporal**: Anomalies defined by position in time: level, spike, gap, staleness.
- **S Structural**: Violations of relations, sequence order or nested structure.
- **M Semantic and business-rule**: Values that are individually valid but violate a domain rule or cross-field invariant.
- **B Batch-level**: Faults of a load as a whole: partial, duplicated, stale, drifting.
- **X Pipeline execution**: Faults of the job itself: failure, retry, ordering, partial publication.
- **O Infrastructure and operational**: Resource, latency and log-level symptoms of the platform.
- **W Streaming**: Faults specific to unbounded, event-time processing.

## Leaves

| ID | Name | Mechanism | Symptom | Structure | Stage | Unit | Ground truth | Operators | Status |
|---|---|---|---|---|---|---|---|---|---|
| D1 | Scaled values | multiplication of a numeric column by a factor (unit or magnitude error) | values far outside the column range | flat table | transform | row | rows touched by the injector | P-X:P-TAB:scale | implemented |
| D2 | Shifted values | additive offset applied to a numeric column | distribution moves, individual values stay plausible | flat table | transform | row | rows touched by the injector | P-X:P-TAB:shift, P-X:P-TAB:shift_correlated | implemented |
| D3 | Duplicated records | repeated rows with identical content | exact or near duplicate keys | flat table | load | row | the repeated copies | B:duplicate_load, P-X:P-TAB:duplicate_row | implemented |
| D4 | Missing-value spike | a column or batch receives nulls at an abnormal rate | null share jumps | flat table | extract | row or cell | cells set to null | B:null_spike, P-X:P-TAB:missing_random, P-X:P-TAB:missing_conditional | implemented |
| D5 | Silent value corruption | values altered without changing type or schema | statistics drift, rules still pass | flat table | transform | row | rows altered | B:silent_corruption, P-X:P-TAB:invalid_category | implemented |
| D6 | Format and type corruption | values change representation (string for number, date format) | parse errors or coerced values | flat table | extract | cell | cells whose type changed | P-X:P-TAB:malformed_format | implemented |
| D7 | Disguised missing value | a placeholder replaces a missing value (999, -1, 'N/A', 1900-01-01) so the null test passes | a spike of one constant in a column; null share unchanged | flat table | extract | cell | cells replaced by the placeholder | P-X:P-TAB:disguised_missing | implemented |
| D8 | Text-level corruption | characters of a text value are altered (typo, wrong encoding or mojibake, truncation, transposed words) | strings outside the vocabulary or with replacement characters | flat table (text columns) | extract | cell | cells whose text was altered | P-X:P-TAB:text_typo | implemented |
| D9 | Inconsistent representation | one value appears in several representations (date formats, synonyms, case, unit spellings) | several spellings of one category; heterogeneous formats in a column | flat table | transform | cell | cells re-written in a second representation | P-X:P-TAB:representation_variant | implemented |
| D10 | Misaligned or swapped fields | values land in the wrong column after a delimiter or mapping error | a column holds values of another column's domain | flat table | extract | row | rows with shifted or swapped fields | P-X:P-TAB:misaligned_fields, P-X:P-TAB:misaligned_fields_v2 | implemented |
| D11 | Near-duplicate records | a row repeats another row with a small difference in one value (rounding, re-measurement, a late correction) | rows that agree on all but one cell, so exact duplicate checks pass | flat table | load | row | the near copies | P-X:P-TAB:near_duplicate_row | implemented |
| D12 | Collective displacement | a group of mutually similar rows is displaced together, so each member stays plausible and the group is the anomaly | a local cluster away from the bulk of the data, individually inside the marginal range | flat table | transform | row | the members of the displaced group | P-X:P-TAB:collective_shift | implemented |
| D13 | Valid but wrong reference | a child row points at an existing but wrong parent | referential checks pass; the right parent is known only from another source | relational | transform | row | child rows whose reference was repointed | P-X:P-REL:wrong_parent | implemented |
| D14 | Embedded or combined value | a field also carries the content of another field | a longer value than the column usually holds | flat table | extract | row | rows with a cell that received another value | P-X:P-TAB:embedded_value | implemented |
| M4 | Aggregate disagrees with its detail | an aggregate row is changed, or a detail line is removed without updating it | count or sum differs from the detail lines of the group | detail and aggregate tables | transform | group | groups whose aggregate row no longer matches | A:aggregate_drift, A:stale_aggregate | implemented |
| T1 | Level shift | a series changes mean from a change point | step in the level | time series | transform | window | windows after the change point | P-X:P-TS:level_shift | implemented |
| T2 | Spike | isolated point or short burst far from the local level | single-window outlier | time series | transform | window | windows containing a spiked point | P-X:P-TS:spike | implemented |
| T3 | Stale data | source stops updating, latest values repeat or lag | timestamps lag the reference | time series or batch | extract | batch | stale batches | B:stale_batch | implemented |
| T4 | Gap or missing window | expected observations absent for an interval | hole in the series | time series | extract | window | windows without data | - | candidate |
| T5 | Seasonality or trend break | periodic pattern disappears or shifts phase | residual structure changes | time series | transform | window | windows after the break | - | candidate |
| S1 | Broken reference | child rows point to parents that do not exist | orphan keys | relational tables | load | child row | child rows with an unresolved reference | U:P-REL, R:inject_orphans | implemented |
| S2 | Dropped event | an event disappears from a trace | trace misses a step | event sequence | extract | trace | traces with a removed event | P-X:P-SEQ:drop_event | implemented |
| S3 | Reordered events | adjacent events swapped | order violates the process model | event sequence | transform | trace | traces with swapped events | U:P-SEQ | implemented |
| S4 | Nested type change | a nested field changes type | type mismatch at a path | nested records | extract | record and path | paths whose type changed | P-X:P-NEST:type_change | implemented |
| S5 | Schema drop or drift | a column disappears or is renamed | missing or new field | flat table | extract | batch | batches with the changed schema | B:schema_drop | implemented |
| M1 | Cross-field invariant violation | values valid alone but inconsistent together (end before start, total not sum) | rule check fails | flat table | transform | row | rows violating the rule | P-X:P-TAB:order_violation | implemented |
| M2 | Domain-rule violation | value outside business-permitted set or range | domain test fails | flat table | transform | row | rows outside the set | - | candidate |
| M3 | Dependency violation | a functional or conditional dependency between columns is broken | the same determinant maps to several dependants | flat table | transform | row | lines whose amount is not quantity times price | A:derived_mismatch | implemented |
| B1 | Partial load | only part of an expected batch arrives | row count below expectation | batch | load | batch | truncated batches | B:partial_load | implemented |
| B2 | Distribution shift of a batch | a whole batch is drawn from a different distribution | batch statistics drift | batch | extract | batch | shifted batches | B:distribution_shift | implemented |
| B3 | Unit change of a batch | all values of a column change unit | scale change across the batch | batch | extract | batch | batches with the unit change | B:unit_change | implemented |
| X1 | Duplicate rows through a pipeline stage | a stage emits repeated rows that a uniqueness test catches | uniqueness test fails | dbt model | transform | table | faulted run | F:duplicate_rows | implemented |
| X2 | Outlier through a pipeline stage | a stage emits an extreme value that changes a mart | mart differs from reference | dbt model | transform | table | faulted run | F:univariate_outlier | implemented |
| X3 | Job failure, retry or partial publication | job aborts or retries and publishes twice or half | missing or doubled outputs | orchestration | orchestrate | run | run record | - | candidate |
| O1 | Resource or latency anomaly | runtime, memory or queue depth leave their normal range | metric alerts | metrics | operate | interval | labelled interval | - | candidate |
| O2 | Log pattern anomaly | unusual log template or error burst | new or rare templates | logs | operate | window | labelled window | - | candidate |
| W1 | Late or out-of-order events | event-time arrives after the watermark or in the wrong order | watermark violations | event stream | ingest | event | affected events | - | candidate |

Operator reference prefixes: `P-X:<protocol>:<operator>` is an entry of `research/protocol_engine.OPERATORS`; `B:` a mechanism of `research/pipeline_batch.MECHANISMS`; `F:` a mechanism of `research/pipeline_faults.MECHANISMS`; `U:` the injector of a runner in `research/unit_runner.RUNNERS`; `R:` a function of `research/relational_faults.py`.

## Coverage of the current experimental engine (from the code, not from results)

- Leaves with an existing operator: 28 of 35 after the aggregate unit of 2026-12-23 added M3 and the new leaf M4, and after the leaves D11 and D12 were added earlier (D7 and D10 gained engine operators on 2026-12-12, D6 on 2026-12-21, and D8, D9, M1, D11 and D12 on 2026-12-21). Leaves without one (candidates): T4, T5, M2, X3, O1, O2, W1. D7 to D10 and M3 were added in v0.2 from the comparison with the Catalog of Data Errors (`etl_anomaly_taxonomy_external_mapping.md`); no existing leaf or identifier changed.
- By family: data-level has operators for scaling, shifting, duplication, null spikes and silent corruption (the last three only as batch mechanisms of the pipeline-batch protocol); temporal has level shift, spike and stale batch; structural has orphan references, dropped and swapped events, nested type change and schema drop; batch-level has partial load, distribution shift and unit change; pipeline-execution has two dbt-level faults.
- Gaps: no operator exists for gaps and seasonality breaks (T4, T5), domain-rule violations beyond ordered pairs (M2), job failure and retry (X3), resource and log anomalies (O1, O2) and streaming disorder (W1). M1 and M2 matter for the thesis because rule baselines are a comparison arm and need rule-violating faults that rules can and cannot see.
- Operators are not independent of the detectors that use them: the reported variants of the scale, shift and level-shift operators are the same operators the registered studies already ran, so coverage here is coverage of what exists, not evidence that detectors handle the class.

## Comparison with established taxonomies

Done for the tabular data-error taxonomies that could be read in full; see `etl_anomaly_taxonomy_external_mapping.md` (table: `etl_anomaly_taxonomy_external_mapping.json`, checked by `research/tests/test_taxonomy_mapping.py`). Summary: the Catalog of Data Errors (Bhadauria et al., 2026; 35 types in the categories missing, incorrect, redundant) overlaps this taxonomy on the flat-table leaves and is silent on sequences, nested records, time series, batches, orchestration, operations and streaming, which it excludes by scope. Coverage against real incidents is not claimed; see the mapping note.

## Unit and applicability

The experimental unit follows the protocol: row (P-TAB), window (P-TS), trace (P-SEQ), child row (P-REL), record-and-path (P-NEST), batch (pipeline-batch) and table or run (pipeline faults). Detector applicability per unit is in `research/detector_applicability.py`; a leaf is detectable by a detector family only through its unit, which is why the unit is a dimension of the taxonomy.

## What was not checked

Coverage against real incidents (`docs/roadmap/INCIDENT_CATALOG.md` was not mapped leaf by leaf), completeness of the family list, inter-rater agreement of the leaf assignment, and the original fifteen-type proposal.

