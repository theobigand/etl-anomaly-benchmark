# Per-axis synthesis (partial, 2026-12-12)

Scope: only the axes for which a work was read beyond its abstract (`extraction.csv`, depth `full text opened` or `partial full text`). Statements are limited to what those readings support. Absence of a matching work is not evidence of novelty; no novelty claim is made here. Axes without a read work are listed at the end as open.

## A3 and A4: benchmark methodology, natural and injected anomalies
- Established in the read works: aggregate rankings across heterogeneous datasets hide structure (anomaly type, ratio, modality, processing mode), and a trivial quantile baseline can rank near the top (Röchner et al. 2025, position paper with one ADBench experiment). Evaluation protocols differ in split, positive class, threshold and metric, and results of the same method differ across papers (Alvarez et al. 2022; five tabular datasets, natural anomalies, AUPR advocated). Benchmarks built by relabelling classes can be too easy or too hard to inform (Emmott et al. 2015; verbatim sections give the design, results unverified). Real-label and injected operational benchmarks coexist, with injection used where real failures with ground truth are hard to collect (Li et al. 2022).
- Methodological weaknesses seen: no significance testing in two of the benchmark papers (Mehta et al. 2024; Alvarez et al. 2022); fixed percentile thresholds and default hyperparameters; anomaly ratios under 1.5 percent in univariate sets with fewer than 20 anomalies.
- Open for this project: how detector rankings change between natural and injected faults at matched prevalence; how injector choice moves rankings (injector sensitivity). No reading here quantifies either on ETL data.
- Protocol implications: report per scenario (fault leaf, structure, processing mode), include trivial baselines, state threshold and split policy, keep natural and injected strata separate.

## A6: statistical comparison
- Read: a Bayesian Bradley-Terry model over per-dataset wins with a ROPE of [0.45, 0.55] on P(a>b), compared with Demšar ranks, Wilcoxon and Bayesian signed-rank (Wainer); the ROPE bounds are called arbitrary by the author and calibration is reported as imperfect in the unverified part. The Benavoli tutorial (earlier round) covers the Bayesian signed-rank test and ROPE.
- Implication for M09: a ROPE must be justified from the metric scale and registered before the data are seen; report both frequentist and Bayesian results; account for clustering of datasets by source and curator (not addressed in the read works).

## A7: detector selection
- Read: MetaOD selects a detector and hyperparameters in one shot from meta-features and a ranking-loss factorisation; its model set is classical PyOD detectors, the testbeds are ODDS, DAMI and relabelled UCI data, and selection is not adaptive over time (verbatim sections; results unverified).
- Open: selection under injected ETL faults, leakage-safe evaluation with regret against an oracle and against the best fixed detector, selection with a handful of clusters per curator (see the X1 disposition).

## A1 and A5: data quality and pipeline faults
- Read: dataset-level quality metrics for software defect prediction (Dapaah and Grabowski 2025) are statistical properties of prepared data, not ETL faults; the Catalog of Data Errors (earlier round) is the closest read source for fault leaves.
- Open: no read work characterises ETL pipeline faults from incident reports; see `docs/research/etl_anomaly_taxonomy_incident_coverage.md`.

## Axes with no read work beyond abstracts
A2 (validation systems other than Deequ), A8 (streaming and drift), A9 (MLOps), A10 (observability and AIOps beyond the dataset paper), A11 (agents). Their entries in `extraction.csv` stay abstract-only and are pointers, not evidence.
