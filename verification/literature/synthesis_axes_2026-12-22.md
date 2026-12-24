# Per-axis synthesis, 2026-12-22

Companion to `synthesis_axes.md`, which is unchanged. Model-assisted desk research, not a systematic review. It does not meet the protocol stop rule and supports no claim that a gap exists.

**Depth.** "Partial (today)" means the PDF was downloaded, converted with `pdftotext`, and the named sections were read. "Record" means an earlier reading logged in this folder and not repeated. "Abstract" and "search summary" are pointers, not evidence. Figures, most appendices and most result tables were not checked. Each novelty line defaults to speculative.

**Searches.** Strings marked L are from `search_log.csv` (2026-12-11, OpenAlex "OA" or arXiv "aX"). Strings marked T were run on 2026-12-22 with a general web search tool; they are not added to the log, and several works below were then opened by known title or identifier.

## Works read today

| Key | Work | Sections read (all partial) |
|---|---|---|
| Gama | Gama et al., A Survey on Concept Drift Adaptation, ACM CSUR ([accepted manuscript](https://www.win.tue.nl/~mpechen/publications/pubs/Gama_ACMCS_AdaptationCD_accepted.pdf)) | abstract, introduction, scope note, 3.5, 4.1, 4.2, 5 |
| Lu | Lu et al., Learning under Concept Drift: A Review ([arXiv 2004.05785](https://arxiv.org/pdf/2004.05785)) | abstract, introduction, dataset part of 6, Tables 3-4, parts of 7-8 |
| Kim | Kim et al., Towards a Rigorous Evaluation of Time-series Anomaly Detection ([arXiv 2109.05257](https://arxiv.org/pdf/2109.05257)) | abstract, sections 1 to 5.4 |
| Tatbul | Tatbul et al., Precision and Recall for Time Series ([arXiv 1803.03639](https://arxiv.org/pdf/1803.03639)) | abstract, sections 1 to 4, start of 5 |
| VUS | Paparrizos et al., Volume Under the Surface, PVLDB 15 ([publisher](https://www.vldb.org/pvldb/vol15/p2774-paparrizos.pdf)) | abstract, introduction, parts of 3, 4.2 and 5, conclusion |
| Tess | Pendlebury et al., TESSERACT ([arXiv 1807.07838](https://arxiv.org/pdf/1807.07838)) | abstract, start of introduction, 4.1, 4.2 |
| Foidl | Foidl et al., Data Pipeline Quality ([arXiv 2309.07067](https://arxiv.org/pdf/2309.07067)) | abstract, sampling method, 5.1, 6.1 limitations, part of 6.2 |
| Parrino | Parrino et al., In a Streaming World, Should You Stand Still? ([arXiv 2609.39215](https://arxiv.org/pdf/2609.39215); carries a KDD 2026 reference, venue not checked) | abstract, introduction, setup and measures, answers to the four questions, conclusion |

## A1. ETL and data-pipeline anomaly detection

- **Search.** L (OA): "anomaly detection ETL data pipeline"; "data pipeline failure detection data quality monitoring"; "ELT data warehouse anomaly detection machine learning". T: "data pipeline quality issues root causes empirical study incidents arXiv".
- **Established approaches.** Today's reading adds no detector or benchmark. Foidl studies pipeline quality factors and developer issues, not detection.
- **Assumptions.** Foidl treats GitHub issues and Stack Overflow posts as a view of pipeline problems.
- **Evidence.** Foidl manually analysed 100 data-related issues from 11 GitHub projects: incorrect data types 33%, misplaced symbols and characters 17%; data-related issues occurred mainly in cleaning (35%). These are open-source project issues, not production incidents, and give no detector performance. The issues were enriched by a keyword filter after an initial random sample, so the shares are not prevalence estimates.
- **Unresolved.** Which fault frequencies hold in operated ETL pipelines; how detectors perform on them.
- **Relation to the thesis.** Bears on taxonomy coverage: data type handling is a candidate check of the leaf list. It is not incident validation.
- **Novelty.** Supported by evidence: none. Speculative: a per-fault-type detector comparison on ETL batches.

## A2. Data quality and validation

- **Search.** L (OA): "automating large-scale data quality verification"; "data validation machine learning pipelines constraints"; "declarative data quality rules unit tests for data". L (aX): "data validation machine learning pipelines"; "data unit tests". No new search.
- **New today.** Nothing. See `synthesis_axes.md` and `cited_sources_2026-12-22.md` (declarative constraints and unit tests for data, per record).
- **Assumptions, evidence, unresolved.** Unchanged: constraint suites assume the expected properties can be written down; no record compares them with learned detectors per fault type on ETL data.
- **Relation.** Rule baselines. **Novelty.** Supported: none. Speculative: the per-type rules-against-learned comparison.

## A3. Detector families

- **Search.** L (OA): "tabular anomaly detection benchmark deep learning"; "unsupervised anomaly detection algorithms comparative evaluation". T: "streaming time series anomaly detection evaluation prequential delay-aware benchmark arXiv".
- **Established approaches.** Parrino separates static, online (fixed model, local context) and streaming (incrementally updated) detectors.
- **Assumptions.** An initial batch is available for training; time series with sequence anomalies.
- **Evidence.** Parrino reports that online methods significantly outperform native streaming methods on average, also with 75% and 50% of the training data; neither static nor online is superior overall. The authors' explanation (streaming methods target point outliers) is offered as a hypothesis.
- **Unresolved.** Whether this holds for tabular batch data with row-level faults.
- **Relation.** Supports keeping a frozen detector as the reference when judging any adaptive one. Transfer from time series to ETL tables is not shown.
- **Novelty.** Supported: none. Speculative: any ranking transfer.

## A4. Anomaly and fault injection

- **Search.** L (OA): "synthetic anomaly injection benchmark realism"; "data error injection benchmark data cleaning"; "time series anomaly benchmark flaws evaluation". No new search.
- **New today.** Only incidental: Lu lists synthetic drift generators and notes that real datasets lack ground truth for drift start and end. That concerns drift, not injected data faults.
- **Records.** Benchmark flaws (Wu and Keogh) and generated anomaly types (ADBench), see `source_readings_2026-12-22.md`.
- **Unresolved.** Transfer from injected to natural faults. **Relation.** Injector sensitivity remains open for this project.
- **Novelty.** Supported: none. Speculative: an ETL-specific injector with registered mechanisms.

## A5. Taxonomies, data errors and incidents

- **Search.** L (OA): "taxonomy of data quality problems"; "taxonomy of data errors dirty data"; "data pipeline quality issues empirical study". T: the A1 string; "study of machine learning production incidents data pipeline outages root cause taxonomy postmortems paper".
- **Established approaches.** Foidl: a taxonomy of 41 factors influencing pipeline data quality (from a multivocal review and eight expert interviews, per the abstract) plus seven root-cause categories of data issues. Error catalogs and dirty-data taxonomies: per earlier records.
- **Assumptions.** Influencing factors and error types are different objects; Foidl states a software and data engineering viewpoint and a tilt towards tabular evidence.
- **Evidence.** As in A1. Search-summary pointers only, not read: AutoARTS (Azure incident root-cause labelling) and several 2025-2026 studies of AI-service incidents. None was identified as ETL-specific from its summary.
- **Unresolved.** Frequencies of ETL fault types in documented incidents.
- **Relation.** The thesis taxonomy can be mapped against Foidl's categories as a coverage check; the mapping has not been done. See `incident_search_2026-12-22.md` for the incident record.
- **Novelty.** Supported: none. Speculative: a fault taxonomy tied to executable operators.

## A6. Benchmark methodology, metrics and statistics

- **Search.** L (OA): "statistical comparison of classifiers multiple datasets"; "Bayesian comparison of classifiers region of practical equivalence"; "cluster bootstrap dependent datasets benchmark inference". Metrics works below were opened by known title, without a logged query.
- **Established approaches.** Point adjustment (one hit marks a whole anomaly segment), criticised by Kim, who proposes PA%K and an untrained-model or raw-input baseline. Range-based precision and recall with tunable existence, size, position and fragmentation terms (Tatbul). Range-AUC and VUS, which buffer the label boundaries and integrate over thresholds and, for VUS, buffer widths (VUS).
- **Assumptions.** All three concern contiguous anomaly ranges in ordered data. Tatbul needs thresholded predictions and application-chosen weights. VUS tolerates small label misalignment.
- **Evidence.** Kim: uniform random scores obtain point-adjusted F1 above most reported methods on several datasets (not on the server machine set), and untrained baselines are comparable without adjustment. VUS: on 900 labelled series with 10 methods, VUS measures are reported more robust to lag, noise and anomaly ratio, with VUS-ROC preferred by its authors. Parrino disagrees for its setting: it rejects VUS tolerance for streaming and prefers area under the precision-recall curve over area under the ROC curve.
- **Unresolved.** No single accepted measure in these readings; the choice depends on whether late or approximate detection counts.
- **Relation.** The ordered evaluation code (`research/unit_temporal.py`) computes row-level recall without point adjustment, plus events detected and delay in rows. Report row and event views separately; do not add point adjustment. Source-clustered inference and alert-budget matching are not addressed by these three works.
- **Novelty.** Supported: none. Speculative: alert-budget matching across structures.

## A7. Algorithm selection

- **Search.** L (OA): "algorithm selection anomaly detection meta-learning"; "model selection unsupervised outlier detection"; 2026-12-21 arXiv interface query in the log. No new search.
- **New today.** Nothing. Parrino names automated selection in streams as a future direction (authors' opinion, not evidence). Earlier records (MetaOD and label-free selection) are in `synthesis_axes.md`.
- **Unresolved.** Selection under injected ETL faults with clustered sources.
- **Novelty.** Supported: none. Speculative: descriptor-based selection under source-clustered inference.

## A8. Drift, streaming and temporal validity

- **Search.** L (OA): "concept drift detection data streams survey"; "anomaly detection streaming data evaluation"; "dataset shift tabular data benchmark temporal". L (aX): "concept drift detection benchmark"; "data stream anomaly detection evaluation". T: the A3 streaming string; "temporal leakage anomaly detection evaluation chronological split bias TESSERACT arXiv"; "Revisiting streaming anomaly detection: benchmark and evaluation Cao 2024 arXiv".
- **Established approaches.** Gama: real drift changes P(y given X), as opposed to changes of P(X) alone; holdout versus prequential (test then train) evaluation with landmark, sliding window or fading factors; change detectors judged by true detection probability, false alarms and delay. Lu: detection, understanding and adaptation as three stages. Tess: training strictly earlier than testing, test windows that are temporally consistent, realistic class ratio in testing, and area under the performance curve over time.
- **Assumptions.** Gama's survey is about supervised online learning and excludes drifts detectable from P(X) alone. Delay and detection probability need known change points (synthetic data). Tess assumes timestamped, labelled, supervised malware data.
- **Evidence.** Gama notes that cross-validation mixes temporal order, that averaging over time can hide adaptation behaviour, and that validation with delayed or absent labels was only beginning to be studied. Lu finds that most detection and adaptation work assumes labels arrive after prediction, and that real datasets lack exact drift start and end. Tess reports time-decay scores for three Android classifiers well below the published 10-fold figures. Parrino reports streaming methods more resilient on its drift subset but still below online methods in accuracy.
- **Unresolved.** Unsupervised drift detection validated on real batch data; when adaptation absorbs a data fault instead of a legitimate change (no reading above measures this).
- **Relation.** The ordered evaluation code fits transforms, thresholds and references on earlier rows only, keeps equal timestamps together and offers frozen, periodic, drift-triggered and incremental adaptation. Its drift monitor is a per-column Kolmogorov-Smirnov distance on P(X), so it is outside the supervised scope of Gama's survey and cannot claim to detect real concept drift. The readings support the design choices; they say nothing about its results.
- **Novelty.** Supported: none. Speculative: measuring fault masking by drift-triggered refits.

## A9. Observability and MLOps

- **Search.** L (OA): "data observability data pipelines"; "MLOps monitoring machine learning model lifecycle"; "service level objectives error budget reliability". No new search, nothing new. Earlier record: the MLOps tool survey in `synthesis_axes.md`.
- **Assumptions, evidence, unresolved.** Unchanged; no record supports a drift-monitoring or rollback choice.
- **Novelty.** Supported: none. Speculative: any observability contribution.

## A10. AIOps

- **Search.** L (OA): "AIOps incident management survey"; "multimodal log metric trace anomaly detection microservices"; "root cause analysis microservices benchmark dataset". No new targeted search; nothing new beyond the A5 pointers. Earlier record: an incident-management guideline paper, partial.
- **Unresolved.** ETL-specific incident evidence.
- **Novelty.** Supported: none. Speculative: everything.

## A11. Agents for research and operations

- **Search.** L (OA): "LLM agents incident remediation operations"; "agentic AI safe tool use evaluation"; "LLM agents for data engineering pipelines". No new search, nothing new. Earlier record: AgentOps, partial, no experiments.
- **Novelty.** Supported: none. Speculative: everything.

## What would change with these readings

No manuscript claim is changed by this file. Candidates to check before citing: state that no point adjustment is used (Kim); cite prequential and temporal-constraint vocabulary (Gama, Tess); map the taxonomy to Foidl's seven categories. Any citation needs the record check of the protocol first.

## Inaccessible or not read

- Cao et al., Revisiting streaming anomaly detection (DOI 10.1007/s10462-024-10995-w): the arXiv and ar5iv addresses returned for identifier 2405.00704 served an unrelated survey of ChatGPT. Not read; publisher page was recorded earlier as redirecting to login. The identifier given by the search tool should not be cited.
- AutoARTS and the AI-service incident studies: search summaries only.
- Not attempted today: Hinder et al. on unsupervised drift detection, TSB-AD, the OpenAlex A8 benchmark inclusions (still abstract-only).

## Novelty assessment update, 2026-12-23

No claim of a new method is made. What this project can report, each on exploratory, outcome-exposed
or injected data:

- Positive: declared rules give the strongest ranking of faulty loads in the load-level pilot; the
  choice of the second injector changes the reading for two of three batch faults; ramps are much
  harder than steps; declared constraints detect detail and aggregate faults that value detectors miss
  (by construction).
- Negative: recalibration rules did not hold a false-alert target; rank combination did not beat the
  best single detector; label-free dataset descriptors gave no selection gain; neither drift-removing
  nor service-aggregated representations improved ranking on calendar splits; hybrid load pipelines
  did not rank better than rules alone.

These are bounded evaluations of known methods. None supports "first" or "novel" wording; a search for
prior negative results of the same kind was not made. Holm (1979) is cited for attribution only and
Khatri and Brown (2010) was removed from the paper, neither having been read at source.

## Consolidation, 2026-12-24

Model-assisted. The manuscript sections and slide sources were searched for novelty wording ("novel",
"first to", "first study", "to our knowledge", "contribution"): no claim of novelty was found, so no
claim depends on an unevaluated result. Source reading is unchanged for the manuscript: Holm (1979)
is cited for attribution with a note that the original was not consulted; Khatri and Brown is no
longer cited. Read at source this time, for the taxonomy and dataset records only (not cited in the
manuscript): Gschwandtner et al. 2012, Lai et al. 2021, the ADBench type definitions, the ChronoGraph
repository files, the Marconi100 data article (parts), the Loghub paper (dataset section).
