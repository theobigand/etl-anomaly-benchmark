# Mapping of the working taxonomy (v0.5) to the Catalog of Data Errors, 2026-12-11 (relations updated 2026-12-21)

Issue F-02 (#310), second acceptance criterion. Evidence class: desk research, model-assisted; not independent review and not a validation of the taxonomy.
Data: `etl_anomaly_taxonomy_external_mapping.json`; consistency: `research/tests/test_taxonomy_mapping.py`.

## Sources and how deeply each was read

| Source | Role | Read |
|---|---|---|
| Bhadauria, Harmouch, Naumann, Srivastava, Ehrlinger, *A Catalog of Data Errors*, arXiv 2604.09277 (2026), 34 pages | the mapped taxonomy: 35 types in missing, incorrect, redundant; classified by granularity and by syntactic or semantic context | full text opened; abstract, section 2 (dimensions, Table 1, Figure 3), section 6 (scope limits) and the definitions of the types read; the detection and cleaning section (7) and the related-work section (8) only skimmed |
| Restat, Hausler, Bruns, Störl, *An Error Taxonomy for Property Graph Data*, arXiv 2610.23083 (2026) | confirms that tabular taxonomies descend from Rahm and Do, Kim et al. and Oliveira et al.; graph-specific types are out of this project's structures | introduction and related-work comparison read; its graph types not mapped |
| Arocena et al., *Messing up with BART*, PVLDB 9 (2015) | error generation that guarantees detectability under denial constraints (typos, duplicates, outliers, missing and bogus values) | text opened and the generator design read; it is an injector, not a taxonomy |
| Abdelaal, Hammacher, Schöning, *REIN: A Comprehensive Benchmark Framework for Data Cleaning Methods in ML Pipelines*, arXiv 2302.04702 (2023) | benchmark of data-cleaning methods with injected error types (missing values, outliers, duplicates, pattern and rule violations, inconsistencies) | text opened; error and detector table read |
| Bhatia, Eghan, Grichi, Cavanagh, Jiang, Adams, *Towards a Change Taxonomy for Machine Learning Pipelines*, arXiv 2203.11365 (2022) | changes in ML repositories (data and dependency management), a change taxonomy rather than a fault taxonomy | abstract and introduction read; not mapped |
| Foidl, Golendukhina, Ramler, Felderer, *Data pipeline quality: influencing factors, root causes of data-related issues, and processing problem areas for developers*, arXiv 2309.07067 (2023) | root causes of data-pipeline issues, mapped below | abstract and section 5 read in the open arXiv version (2026-12-23); the influencing-factor sections skimmed |

Not found in this round and therefore not mapped: a taxonomy of temporal data defects (Josko et al., cited by the Catalog), the classic Rahm and Do and Kim et al. papers, and any taxonomy of sequence, nested-document or orchestration faults. The comparison is complete only for the Catalog.

## Result

| Relation | Catalogue types |
|---|---:|
| exact | 6 |
| partial | 23 |
| related | 1 |
| broader | 1 |
| gap | 0 |
| out_of_scope | 4 |

35 catalogue types in total (relations as of 2026-12-21, after D7, D8, D9 and D10 gained operators and the eight former gaps became partial, each note stating what the operator does and does not cover; the comparison of 2026-12-11 found 6 exact, 13 partial and 10 gaps). 23 (exact, partial, related and broader) map to leaves that exist in v0.1 (D1 to D6, T2, T3, S1, S2, S5, B1, B3, X1, M1, M2, D3, D5); the 10 gaps led to five candidate leaves of taxonomy v0.2 (D7 disguised missing value, D8 text-level corruption, D9 inconsistent representation, D10 misaligned or swapped fields, M3 dependency violation); four types are out of scope with a stated reason (biased data, semantically ambiguous data, legal rule violation, irrelevant data).

In the other direction, 15 leaves of the project have no counterpart in the Catalog (D12, D13, D14, M4, T1, T4, T5, S3, S4, B2, X2, X3, O1, O2, W1) are listed in the mapping file as project-only with the reason. The reason is structural: the Catalog is limited to tabular data in relational databases and excludes metadata errors (its section 6.1), so sequences, nested records, series, batches, orchestration, operations and streaming are not covered by it. That is a scope difference, not evidence that these classes are unimportant.

## What the comparison does and does not support

- The taxonomy was missing five classes that the Catalog treats as separate error types and that are plausible ETL faults (placeholders for missing values, encoding damage, inconsistent formats, misaligned fields, broken dependencies). They are added as candidates without operators; nothing is claimed about whether detectors handle them.
- The Catalog treats outliers and bias as error indicators, not errors. The project uses injected outliers as mechanisms (D1, D2, T2) and detection as the task; the mapping records that this is a different use of the same word.
- The Catalog's categories (missing, incorrect, redundant) classify by manifestation. The project's six dimensions (mechanism, symptom, structure, stage, unit, ground truth) are orthogonal to that; a Catalog type can map to several leaves and a leaf to several types. The mapping is many-to-many by design.
- The Catalog covers 35 types for tabular data; the project's eleven leaves over sequences, series, batches, orchestration, operations and streaming have no external taxonomy in the works read. A claim that the taxonomy is novel there is not supported: no taxonomy was found in the works read, and the search did not cover the operations and AIOps taxonomies systematically.
- Coverage against documented real incidents is not tested. The project's incident catalogue (`docs/roadmap/INCIDENT_CATALOG.md`) is synthetic and its kinds (failure, timeout, retry storm, delay, unavailability, resource pressure, dependency failure) map to X3 and O1 only, so it cannot validate the data-level leaves. Public post-mortems of data incidents have to be collected and read before a coverage claim is made.

## Prioritised implementation requirements

1. D10 misaligned fields and D7 disguised missing values: cheap row-level operators on flat tables (P-TAB) that rule baselines can and cannot see; both are common extraction faults. Needs a P-TAB operator, a label definition (rows touched) and an exposure decision. Depends on the operator registry only.
2. M1, M2, M3 rule and dependency violations: required for a fair rule-baseline arm (rules see these by construction); needs a rule-set registry per dataset so that the injected violation is detectable by a stated constraint, in the manner of BART's detectability guarantee. Depends on D-01 (which datasets carry constraints).
3. D8 text-level corruption, D9 inconsistent representation: need text-capable detectors; defer until a text unit exists in the protocol.
4. T4, T5, X3, O1, O2, W1: already candidates; their data structures belong to M08 and M13 work, not to this issue.

## Readings of 2026-12-22 (partial, model-assisted)

Rahm and Do (2000), pages 1 to 5, is a classic ETL data-problem classification that was listed as not found. Its missing (dummy) values, misfielded values, dependency violations, duplicates and unit differences correspond to leaves D7, D10, M3, D11 and D9. Three of its cases have no leaf: a reference that exists but is wrong, values embedded in one field, and differing aggregation levels across sources. It was not coded entry by entry, so the mapping counts above do not include it. Reading log: `verification/literature/source_readings_2026-12-22.md`.


## Disposition of the gaps found by the readings (2026-12-22)

| Gap | Disposition |
|---|---|
| Reference that exists but is wrong | No operator added. Referential integrity holds, so no structural detector can see it; an honest evaluation needs a second source that states the right parent. Candidate for the relational unit once such a source is registered. |
| Values embedded or combined in one field | No operator added. The malformed-format and representation operators cover the visible symptom of a changed cell; a dedicated operator would need a parsing rule to judge it. |
| Aggregation-level inconsistency | No operator at that date; added on 2026-12-23 (leaf M4, update below). |
| Cross-column schema fault | Candidate, not implemented. |
| Chronological inconsistency within a record | Already covered by the order-violation operator (cross-field invariant); inside event sequences by the adjacent-swap operator. |

Injection pathways without an independent validator are those of finished, archived studies (typed injection, mixed bundles, temporal drift shift) and the software fixtures (synthetic generator). They are left unchanged so that archived results keep their meaning.

## Update of 2026-12-23 (taxonomy 0.4)

Two leaves added with operators and validators: D13, a valid but wrong reference (relational; integrity rules cannot see it by construction), and D14, an embedded or combined value. Still without an operator: aggregation-level inconsistency and cross-column schema faults, which need a batch unit that holds a detail table and its aggregate; chronological inconsistencies inside a record are covered by the order-violation operator and inside event sequences by the adjacent-swap operator.

## Update of 2026-12-23 (taxonomy 0.5)

A unit holding a detail table and its aggregate (`research/aggregate_unit.py`) adds operators for dependency violations (M3, one derived-column case: a line amount that is not quantity times price) and for the new leaf M4, an aggregate that disagrees with its detail. The unit is tested on synthetic tables only; it is in no registered study and no detector result exists for it.

## Second mapping: root causes of data-related issues (Foidl et al., added 2026-12-23)

The source classifies causes found in 100 GitHub issues of data pipelines, not observable data
anomalies, so no category can be an exact counterpart of a leaf. Shares are the source's.

| Root-cause category (share) | Relation | Leaves | Note |
|---|---|---|---|
| data types (33%) | partial | D6, S4 | the taxonomy records the corrupted format or changed type, not the wrong declaration or cast that causes it |
| misplaced symbols and characters (17%) | partial | D8, D6 | encoding and delimiter faults appear as text or format corruption |
| raw data: duplicated, missing, corrupted (share not stated in the text) | partial | D3, D4, D5 | the source groups what the taxonomy separates |
| functionality: wrong or inconsistent function output (13%) | related | D5, M3 | a defect whose symptom may be silent corruption or a broken dependency |
| data-frame operations: creation, merge, purge, access (11%) | related | X1, B1 | only the duplication or loss they can produce is represented |
| large data sets: read or load failures (7%) | partial | O1, X3 | resource limits and failed jobs |
| logical errors: calls to missing attributes or methods (2%) | gap | none (closest X3) | a programming defect; visible here only if the job fails |

Reading: the categories the taxonomy covers weakly are causes (casts, encodings, function defects),
which a data-level benchmark sees only through their effects. The mapping is model-assisted and not
an independent validation.
