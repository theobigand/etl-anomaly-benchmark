# Per-axis synthesis (partial, updated 2026-12-18)

Scope: only the axes for which a work was read beyond its abstract (`extraction.csv`, depth `full text opened` or `partial full text`). Statements are limited to what those readings support. Absence of a matching work is not evidence of novelty; no novelty claim is made here. Axes without a read work are listed at the end as open.

## A3 and A4: benchmark methodology, natural and injected anomalies
- Established in the read works: aggregate rankings across heterogeneous datasets hide structure (anomaly type, ratio, modality, processing mode), and a trivial quantile baseline can rank near the top (Röchner et al. 2025, position paper with one ADBench experiment). Evaluation protocols differ in split, positive class, threshold and metric, and results of the same method differ across papers (Alvarez et al. 2022; five tabular datasets, natural anomalies, AUPR advocated). Benchmarks built by relabelling classes can be too easy or too hard to inform (Emmott et al. 2015; verbatim sections give the design, results unverified). Real-label and injected operational benchmarks coexist, with injection used where real failures with ground truth are hard to collect (Li et al. 2022).
- Methodological weaknesses seen: no significance testing in two of the benchmark papers (Mehta et al. 2024; Alvarez et al. 2022); fixed percentile thresholds and default hyperparameters; anomaly ratios under 1.5 percent in univariate sets with fewer than 20 anomalies.
- Open for this project: how detector rankings change between natural and injected faults at matched prevalence; how injector choice moves rankings (injector sensitivity). No reading here quantifies either on ETL data.
- Protocol implications: report per scenario (fault leaf, structure, processing mode), include trivial baselines, state threshold and split policy, keep natural and injected strata separate.
- Read (model-assisted, round 6): PyOD documents 20 detectors behind one fit, decision_function, predict API and states no threshold or contamination rule, so a benchmark using it must record its own thresholding. A 68-dataset supervised benchmark (OpenML-CC18) tunes inside the outer folds, refits after tuning, caps the trial budget and discloses uneven method coverage; refitting changed its rankings. Both supply protocol vocabulary, not evidence about unsupervised detectors.
- Read (model-assisted, round 7): two LLM-as-detector studies report competitive AUROC against classical detectors (tabular, ODDS, 150 rows by 10 columns: GPT-4 74.1 against ECOD 75.5; text, five NLP datasets, GPT-4o with category names ahead of the best baseline on all five by AUROC as printed) but under unequal information (anomaly category names) or an unstated baseline setup, small samples and no contamination test. For this project they justify keeping LLM detectors out of the confirmatory family and reporting the information each method receives.
- Read (partial, model-assisted, round 8): a unifying review of deep and shallow anomaly detection recommends reporting AUC together with AUPRC under imbalance (AUC keeps a 0.5 baseline regardless of imbalance and can be optimistic; the AUPRC baseline is the anomaly fraction), warns that k-classes-out benchmarks may not resemble real anomalies, and treats contamination of the training data as a modelling issue. Consistent with the project's choice of an alert-budget recall and AUPRC as primary and exploratory measures; it gives no result on pipeline data.
- Read (partial, model-assisted, round 9): a PLoS ONE note argues that precision-recall plots are more informative than ROC plots under class imbalance; the quoted sentence is 'The results of our study strongly recommend PRC plots as the most informative visual analysis tool.' Its simulation, literature-count and re-analysis results were not verified. It supports the AUPRC emphasis already stated in round 8; it is a method note, not evidence about anomaly detectors.
- Read (partial, model-assisted, round 9): TSB-UAD (VLDB 2022) assembles a univariate time-series benchmark from 18 earlier datasets and two generated collections, and its abstract states that methods can perform well on one dataset and poorly on another, 'creating an illusion of progress'. The counts are as printed in the abstract and were not checked; the twelve-method results were not read. It supports the natural-versus-injected stratification already in the protocol implications; no detector ranking is taken from it.

## A6: statistical comparison
- Read: a Bayesian Bradley-Terry model over per-dataset wins with a ROPE of [0.45, 0.55] on P(a>b), compared with Demšar ranks, Wilcoxon and Bayesian signed-rank (Wainer); the ROPE bounds are called arbitrary by the author and calibration is reported as imperfect in the unverified part. The Benavoli tutorial (earlier round) covers the Bayesian signed-rank test and ROPE.
- Implication for M09: a ROPE must be justified from the metric scale and registered before the data are seen; report both frequentist and Bayesian results; account for clustering of datasets by source and curator (not addressed in the read works).

## A7: detector selection
- Read: MetaOD selects a detector and hyperparameters in one shot from meta-features and a ranking-loss factorisation; its model set is classical PyOD detectors, the testbeds are ODDS, DAMI and relabelled UCI data, and selection is not adaptive over time (verbatim sections; results unverified).
- Open: selection under injected ETL faults, leakage-safe evaluation with regret against an oracle and against the best fixed detector, selection with a handful of clusters per curator (see the X1 disposition).
- Read (partial, model-assisted, round 9): a 2026 preprint (Few Anomaly Labels Are Better Spent on Training Than on Detector Selection) states, in quoted abstract sentences, that a few confirmed anomalies are worth more as training data for a classifier than as labels for choosing an unsupervised detector. Its 328-task benchmark, scores and comparison are summary-only and unverified, and the preprint is not peer reviewed. Deviation Networks (KDD 2019) is read for its framework statement and section structure only. Both add a candidate comparison (labels for training versus labels for selection) to the open list for this project; neither gives a number this project may cite.

## A1 and A5: data quality and pipeline faults
- Read: dataset-level quality metrics for software defect prediction (Dapaah and Grabowski 2025) are statistical properties of prepared data, not ETL faults; the Catalog of Data Errors (earlier round) is the closest read source for fault leaves.
- Open: no read work characterises ETL pipeline faults from incident reports; see `docs/research/etl_anomaly_taxonomy_incident_coverage.md`.

## A2: validation systems
- Read (partial): PrismaDV defines a data unit test as a constraint set that rejects a batch if a constraint fails and asks for the test to reject a batch exactly when the consuming task would fail; it reports benchmarks of 63 and 60 cases and F1 scores, and builds on Deequ or Great Expectations syntax (verbatim abstract and introduction; results via summary only).
- Implication: validation rules in this project should be judged against the consumer's failure, not only against the data; report per fault leaf which rule family catches it. The read part has no significance test.

## A9: MLOps lifecycle and tools
- Read (full text, a 2022 survey): eight tool groups compared on a feature table without a stated selection method; monitoring and retraining without human intervention are named, drift and rollback are not.
- Implication for #355 and #359: tool choice here rests on local, free and open-source operation (MLflow, DVC are described as open source and non-cloud); drift monitoring and rollback have no support in this source and need other evidence.

## A10: observability and AIOps
- Read (partial): an incident-management taxonomy and guidelines paper defines incidents and a four-phase workflow and lists data-management challenges (noise, missing values, scarce labels, disparate formats); datasets, benchmarks and open challenges were not read.
- Open: no read work characterises ETL or data-pipeline incidents.

## A11: agents
- Read (partial): AgentOps maps 17 observability tools and proposes a span taxonomy; guardrails are traced for audit and risky cases fall back to human operators; no experiments.
- Implication for #362: operational agents need policy gates and auditable traces; the read source offers a vocabulary, not evidence of effectiveness.

## Axes with no read work beyond abstracts
A8 (streaming and drift; the one attempted reading was blocked by a login redirect) and any axis not named above. Their entries in `extraction.csv` stay abstract-only and are pointers, not evidence.
