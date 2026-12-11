# Literature refresh protocol (registered 2026-12-11), issue F-01

Purpose: refresh the literature for every scientific axis of the program, verify every cited work at source level and decide, after evaluation, which contributions can be claimed.
No search has been run yet. This protocol is committed first so the search cannot be steered by results. Evidence class: desk research, model-assisted; it is not a systematic review in the PRISMA sense and does not claim to be.

## Axes

| Axis | Question | Feeds |
|---|---|---|
| A1 ETL and data-pipeline anomaly detection | What detectors and benchmarks exist for faults in ETL or data pipelines? | detector ecosystem, taxonomy |
| A2 Data quality and validation | Declarative, constraint-based and learned data validation (including Great Expectations-style suites) | rule baselines, contracts |
| A3 Detector families | Neural, classical, rule-based, temporal, streaming and structure-specific detectors, with their applicability and training constraints | DE-01, DE-02 |
| A4 Anomaly and fault injection | Realism, validity and sensitivity of synthetic anomaly injection; independent injectors | FE-01, FE-02 |
| A5 Taxonomies | Taxonomies of data errors, data-quality dimensions and pipeline failures; incident studies | F-02 |
| A6 Benchmark methodology and statistics | Source-clustered inference, multiple comparisons, hierarchical Bayesian comparison, ROPE, effect sizes, power | ST-01, ST-03 |
| A7 Algorithm selection | Meta-learning and selector methods for anomaly detection, label-free descriptors, regret evaluation | AI-01, AI-02 |
| A8 Drift, streaming and temporal validity | Concept, data and model drift; streaming and window-level monitoring | E-06 |
| A9 Data and system observability, MLOps | SLI and SLO practice, data observability, model lifecycle and monitoring | M11, M12 |
| A10 AIOps | Log, trace and metric fusion, incident correlation, root-cause analysis, failure prediction, benchmarks | M13 |
| A11 Agents for research and operations | Safe tool-using agents, policy gates, evaluation of agentic operations | M14 |

## Sources and search

Primary indexes: OpenAlex (API, no key), DBLP, arXiv, ACM Digital Library and IEEE Xplore (title and abstract search only), proceedings pages of VLDB, SIGMOD, ICDE, KDD, NeurIPS Datasets and Benchmarks, ICSE and their workshops, and the reference lists of the works already in `paper/refs.bib`.
For each axis: three to six dated query strings, forward and backward citation chasing from every included work, and a stop rule (two successive rounds that add no new included work).
Queries, dates, index and result counts are logged in `verification/literature/search_log.csv` (created by the first search).

## Screening and inclusion

Include a work if it addresses the axis question with a method, a benchmark, a dataset or a documented incident study, and it is a peer-reviewed paper, a standards or tooling document with a stable identifier, or a preprint with code or data. Exclude marketing material and works that cannot be read in full.
Two passes: title and abstract, then full text. A work counts as read only if the full text was opened; a work known only from an abstract is recorded as "abstract only" and is not cited as evidence of a result.

## Verification of every citation

Every entry in `paper/refs.bib` and every new entry is checked against its source: authors, year, venue, identifier, and the specific claim the project attributes to it. The existing `verification/references.md` is extended, not rewritten. Three full texts that earlier records mark as unread are read first. A mismatch is corrected or the citation is removed.

## Extraction

One row per included work: axis, problem setting, data structure, method, datasets and their provenance, metrics, unit of inference, tuning and budget handling, leakage safeguards, reported limitations, availability of code and data. Rows are stored in `verification/literature/extraction.csv`.

## Novelty and positioning rules

1. A contribution is called novel only after the corresponding evaluation exists and only relative to the works actually read; the wording is "not found in the works read", never "no prior work".
2. Each candidate contribution (taxonomy coverage, descriptor-based selection under source-clustered inference, per-mechanism confirmatory design, unit-per-structure evaluation with alert-budget matching) gets a positioning table row listing the closest works, what they cover and what remains.
3. Negative and partial overlaps are kept in the record.

## Outputs

Per-axis dated review notes under `docs/research/` (to be created), the search log, the extraction table, the verified bibliography, and an update of the manuscript's related-work section and positioning table through the shared facts pipeline. The paper, slides and Explorer are updated in the same cycle as any claim that changes.

## Limits

No search was run in producing this protocol. Access to paywalled full texts is limited; such works stay "abstract only". Model-assisted screening is a convenience, not a substitute for reading the included works.
