# Speaker notes

## 1  title

Good morning. The thesis asks which data-quality faults a detector can see in the data loads of an ETL pipeline, and how to measure that without fooling ourselves.

It has two halves that I keep apart on purpose. One half is a benchmark: a corpus of public data sources, five evaluation protocols and a set of detectors. The other half is a platform around it: data engineering, orchestration, MLOps, observability, AIOps and analytics.

I will tell you plainly which parts have produced scientific results and which have not. The short version: the instrument is built and checked, the sealed scientific run has not been done.

(click) The three circles are only a visual anchor for the opening. They carry no data.

## 2  A load can fail while every row looks plausible

The problem starts from a plain observation. Most data-quality checks look at rows: a value out of range, a missing field, a bad code. A batch can be wrong without any single row being wrong. A partial load drops a third of the records, and every remaining record is perfectly valid.

(click) Fourteen consecutive loads, seen row by row. Each dot is a row, and each dot looks fine. The dashed circles are rows that never arrived.

(click) The same loads, summarised by how many rows arrived. At this level the picture changes.

(click) One load is short. The unit at which you look decides which faults you can see. That is the thread of the whole thesis. The figure is a schematic, not data.

## 3  Three practices each see part of the problem

Today three practices touch ETL data quality, and they are usually separate.

(click) Offline benchmarks of anomaly detectors rank methods on tables, with one aggregate score.

(click) Declarative validation rules, such as Great Expectations or dbt tests, check schemas and constraints. They do not rank anything.

(click) Runtime observability collects logs, traces and metrics and tells you that a job ran or failed.

(click) Between them sits a gap: a load whose rows look valid but whose content is wrong at the level of the batch. No single practice is built to measure how well each detector family finds those faults, and that is the gap this thesis addresses.

## 4  Eight batch-level faults enter at three ETL stages

To study detectors you need faults you control. The registry defines eight batch-level operators. I placed them where in an ETL path they would typically arise. The placement is an interpretation that gives orientation, not a measured classification.

(click) Extract: a stale batch is loaded again, or the source population shifts.

(click) Transform: nulls spike, a column disappears, units change, or values are corrupted while the form stays intact.

(click) Load: part of the batch is lost, or the batch lands twice.

(click) Silent corruption is the one to remember. The eight operators are not equally hard to see, and that is by design.

## 5  Four research questions

(click) Four questions: which detector family leads, which fault types each family sees, how much the answer depends on the threshold and on time, and what a detector costs.

(click) All four answers are exploratory, with no confirmatory result.

## 6  Four findings, from a benchmark kept apart from its platform

I claim four contributions, all exploratory. The diagram shows the machinery behind them, which is not itself a finding.

(click) First, family rankings depend on the protocol. The benchmark that shows it has a corpus registry with provenance, a protocol engine that fixes the evaluation unit, and detectors compared under an alert budget.

(click) Second, what a method reads bounds what it finds. The scientific core is fingerprinted, and the platform packages stay outside its dependency lock.

(click) Third, references, constraints and calibration fail in identifiable ways. The platform, on synthetic data only, is engineering context.

(click) Fourth, an account of the conditions of detection, partly from definitions, not validated as a predictor. Verification runs across both planes; it assures the code, not the science.

## 7  Part one

First part: the corpus and the design. I want to be exact about how the corpus is counted, because three different numbers describe it and they answer three different questions.

## 8  Three counts answer three different questions

Groups, clusters, participations. 235 provenance groups is the count of sources, each pinned with a verified digest.

(click) Nothing yet but the 235 groups, one square each.

(click) 231 linked clusters is the count that matters for independence: groups with declared shared lineage are linked; shared curators are not, so statistical inference should treat them together. That is 4 fewer than the groups. The positions of the four links on the grid are schematic.

(click) 246 category participations is the count that matters for evaluation. A group can serve more than one category under different protocols: 226 groups take part once, 7 twice and 2 three times, which gives 246. The rings are the extra participations.

Rows in a results table count participations, but the inference unit is the source cluster, never a group, table, row or seed; independence is judged at the cluster. Mixing the three would inflate the apparent sample size, so I keep them apart on every slide.

## 9  246 category participations across seven categories

This is the corpus by category. Each mark is one participation: C1 flat tabular 52, C2a categorical or mixed 30, C2b transactional 30, C3 time series 40, C4 event sequences 28, C5 relational 36, C6 nested records 30. C2 was split into C2a and C2b, so the registry carries seven labels.

(click) The tabular categories: flat, categorical or mixed, and transactional.

(click) Time series and event sequences, the two where order matters.

(click) Relational and nested records, the two where structure matters.

Adding the columns gives 246. The category tells you which protocol reads the data.

## 10  A protocol fixes what one evaluated unit is

The right unit depends on the data shape. The glyphs are schematic; the coloured part of each is the kind of unit that the protocol scores.

(click) P-TAB scores rows: 115 participations. P-TS scores time windows: 40.

(click) P-SEQ scores event sequences: 25. P-REL scores relationships between parent and child records: 36. P-NEST scores paths inside nested records: 30. These add to 246.

(click) Underneath sits the temporal-batch unit, where the unit is the whole load, split in time order into reference, validation and a sealed test part. It is the path that the temporal-batch plan covers, with its own eight fault operators.

## 11  Data that designs a protocol stays apart from data that confirms it

A corpus of this size is useful only if the data used to design a protocol is kept apart from the data that confirms it. The allocation policy splits the 235 groups into five disjoint cohorts.

(click) The strict confirmatory holdout: 96 groups in 95 clusters, unexposed at allocation time. This is the design-time role: the pilot and the exploratory studies later used many of these groups, which is why only 22 clusters remain usable for confirmation.

(click) At allocation time, 57 outcome-exposed groups, kept for external validity and never mixed into the confirmatory claim.

(click) 53 groups fall below a structural floor and are descriptive or sensitivity only.

(click) 24 are candidates for a unit pilot; the hatching marks that they are still candidates.

(click) 5 groups are used only to check and calibrate the software. This is a design, and it does not depend on any detector result, because none existed when it was made.

## 12  Partition first, inject second, fit on train only

The experimental design has three rules that I fix before any run.

(click) The units of one source group, in order. For a table these are rows, for a time series windows, and so on. Twenty units here for illustration.

(click) First, the partition: seventy, fifteen, fifteen, leak-free. For the temporal-batch path the split is by time instead.

(click) The test part is sealed. It is not read before the confirmatory run.

(click) Second, injection happens after the split. The faults go into the test units only; train and validation stay clean.

(click) Third, decisions. In the unit studies a detector alerts on the highest test scores, a number fixed by the budget, without reading a label. On temporal batches the threshold is the 0.95 quantile of clean validation scores.

## 13  Every injected evaluation follows the same twelve steps

This is the order of one evaluation, as the code runs it.

(click) The data and the unit are fixed first, and natural defects are measured so they are not counted as injected ones.

(click) Faults are drawn into the test partition only, repeated to check determinism, and validated independently before any detector is fitted.

(click) The threshold comes from the alert budget, and every run keeps its scores, truth, digest and checks.

## 14  42 fault mechanisms, defined per protocol

Each protocol has its own set of fault mechanisms, because a fault that makes sense in a table is not a fault in a graph of relationships.

(click) Tabular, time-series and sequence mechanisms: 7, 9 and 6. Missing values and duplicate rows for tables, level shifts and gradual drift for time series, order violations and missing events for sequences.

(click) Relational, nested and batch mechanisms: 6, 6 and 8. Referential violations for relations, missing required fields for nested records, partial and duplicate loads for batches.

Together they make 42. They are read from the registry, not typed in. Detectors are compared on how many of them they can see, not on one pooled score.

## 15  A numeric featuriser caps what detectors see

Before any detector runs, there is a ceiling set by representation. For P-TAB, the applicability analysis asks of each fault type whether a numeric featuriser can even see it.

(click) Seven fault mechanisms go through the lens of a numeric featuriser.

(click) Two come out visible: univariate and multivariate outliers. One is limited, the cross-field violation, which shows only if it moves the joint position. Four do not come out at all.

(click) The reasons: a duplicated row equals a normal row, categorical columns are dropped, train-only median imputation hides missing values, and entity behaviour needs an entity key.

This is design analysis from metadata. No dataset was read and no detector was run. But it is the reason the thesis insists on protocol-aware evaluation: a detector that scores zero on a fault type may have been blind, not weak, and the evaluation has to be able to tell the difference.

## 16  Part two

Second part: the detectors, how a score becomes an alert at a fixed budget, and the statistical unit.

## 17  20 detectors, 88 cells, 85 with a technical path

The detectors come in three families behind one interface.

(click) Rules: schema and constraint checks, simple statistics such as z-score or IQR, and protocol-specific checks. Classical machine learning: isolation forest, ECOD, COPOD, HBOS, PCA, k-nearest neighbours, LOF and one-class SVM. Neural: autoencoder, variational autoencoder, deep SVDD, DIF, LUNAR and AE-1SVM, all used out of the box. That is 20 detectors in the protocol matrix: the 17 compared in the pool studies, plus three rules written for the protocols (schema and path, sequence constraints, foreign-key integrity).

(click) The matrix counts detector by protocol cells: 88 in total, one square each. 85 have a technical path: an adapter exists and passes on synthetic fixtures.

(click) Three cells are different. Great Expectations on the sequence, relational and nested protocols is judged scientifically inappropriate, because generic expectation rules do not express those structures.

(click) Three counts, three states. Compatible and implemented is engineering: 85 cells. Scientifically executed is a different state: 42 cells have run in the exploratory studies, nine detectors on tabular and time-series units and seven learned detectors plus the native baseline on the structural units, and no neural cell of this matrix had run at unit level when it was drawn; six neural detectors have since run in exploratory studies on tables.

## 18  The alert budget fixes the number of alerts

How a detector turns scores into alerts, and why the comparison is fair. The scores on this slide are an illustration, not results.

(click) A detector is fitted on the train part, then scores the test units.

(click) The alert budget B gives k, the floor of B times the number of test units. The rule reads no label.

(click) The k highest test scores are alerts. It ranks a whole batch at once, so it is not a threshold for one unit on arrival. Temporal batches instead freeze a threshold on clean validation scores.

(click) Because faults were injected after the split, we know which test units are faulty. Recall at this budget is the share of injected faults that raised an alert. In the illustration, one fault is missed and one clean unit raises an alert.

(click) Without equal alert volume a detector can look better just by alerting more. So every detector is compared at the same budget.

## 19  The unit of inference is the source cluster

This is the evaluation design in one picture. A million rows from one source is one observation about that source, not a million observations about data in general.

(click) Six source clusters, each with many rows, windows or batches.

(click) Those inner units are repeated measures. They tighten the estimate for the group and nothing more.

(click) So the comparison is paired. For each source cluster I compute one metric difference between two detector families at a matched alert budget. The sample size is the number of groups within a stratum.

(click) Groups with declared shared lineage form a cluster; clusters that share a curator remain dependent, so the effective sample is smaller than the group count.

(click) Multiple comparisons are handled with Holm or Bonferroni.

## 20  Part three

Third part: the platform around the benchmark. I show the architecture first, then each piece of evidence with its scope. All platform evidence is on synthetic fixtures.

## 21  One data path through six layers

This is the engineering platform built around the benchmark: one data path through six layers. Its data path runs on synthetic operational data on one machine; the protocol engine and unit executor listed under MLOps belong to the benchmark. Its evidence is an end-to-end run with injected failures and recovery, so it supports claims about engineering behaviour, not about detection quality.

(click) Data engineering: ELT in DuckDB, Spark, dbt and PostgreSQL, with contract checks.

(click) Orchestration: an Airflow DAG with retries and recorded run state.

(click) MLOps: the protocol engine and the unit executor, which fit and score detectors, and MLflow, which records the runs of the synthetic pipeline and links them to their output digests.

(click) Observability: OpenTelemetry signals from the code, collected into Loki for logs, Tempo for traces, Prometheus for metrics and Grafana for dashboards.

(click) AIOps: correlating signals into incidents, fusing modalities and proposing a root cause.

(click) Analytics: a KPI catalogue and dashboards. All components are free software running on one laptop in containers, so the whole platform is reproducible without paid services. Grafana, Loki and Tempo are AGPL, used unmodified for academic purposes; any hosted or redistributed use would need a licence review.

## 22  A dataset moves from ingestion to a quality gate

Here is what happens to one dataset, as it moves through the data-engineering layers. The orchestrator on top schedules the run, retries failed tasks and records state.

(click) A source table is snapshotted and its digest recorded at ingestion.

(click) Validation checks expectations on the ingested batch.

(click) The path forks. ETL transforms first, in Spark, and writes the mart to Parquet; this job runs in its own container and its mart is checked against the DuckDB one. ELT loads the raw data into DuckDB first and transforms inside the warehouse with dbt models. Both are in the platform because the choice changes where a fault can enter.

(click) Both lanes write their output.

(click) The pipeline lane arrives at the quality gate, which is where the detector guard sits.

(click) A faulty batch arrives in a later run; the clean batches have landed.

(click) The guard refuses it, and the refusal is recorded as telemetry. In the live run, the guard refused a non-synthetic input to a detector drill, which is the behaviour I want from it.

## 23  Every stage emits logs, traces and metrics

How telemetry is collected. Each pipeline stage emits structured logs, spans and metrics through OpenTelemetry, and every signal carries the pipeline run id.

(click) The four stages of a run.

(click) Logs flow through the collector into Loki. They are the readable story of what happened.

(click) Traces go to Tempo. A span tree shows which stage called which and where an error occurred.

(click) Metrics go to Prometheus: runs, stage durations, failures, schema drift and freshness.

(click) Grafana reads all three stores. Because the run id and trace id are shared, a log line links to its trace, and an alert carries a runbook and a dashboard link.

## 24  From an alert to the failing stage in a few clicks

An incident investigation, step by step, taken from the live run. It is on a synthetic fixture.

(click) A normal run: five stages in a chain.

(click) A fault enters at the detector guard. That stage fails and the next one is skipped. Failure propagates along the data path.

(click) An alert fires in Grafana: pipeline run failed, with a webhook payload carrying a runbook and a dashboard link.

(click) Three signals correlate through the same run id and trace id: a structured log line naming the failure class and the stage, an error span in Tempo, and a failure counter in Prometheus.

(click) The root cause is readable in seconds: in this drill, the guard refused a non-synthetic input. This shows the observability path works on a fixture. It says nothing about detection quality on real data.

## 25  11 verified steps, from a run to an archive

This is the first platform question as a runbook. Eleven steps, each checked by the end-to-end report. All of it runs on a synthetic fixture.

(click) An orchestrated run with a flaky retry and a permanent failure; ingestion and validation; loading through DuckDB, dbt, Spark and PostgreSQL.

(click) Controlled fault injection, where the platform is made to fail on purpose: a missing dbt model, a flaky retry, a schema drift with stale freshness, and a detector guard refusal. Then logs in Loki, traces in Tempo and metrics in Prometheus.

(click) An operational alert in Grafana, and navigation from log to trace to MLflow.

(click) Recovery after a collector outage with idempotent loads, and an offline archive that can be read back. One alert was received, the recovery run exited cleanly, and the schema drift counter moved as expected. The platform can observe a failing pipeline; this is not a claim about how often real pipelines fail.

## 26  A failed detector guard, read from the log line

A real render from the live platform, captured by headless Chromium on the 29th of November. It is the reliability dashboard from the end-to-end run.

(click) Counters for failed runs and failed stage attempts, two time series, and at the bottom a structured log record.

(click) The enlarged crop is the same pixels magnified, not a separate capture. The record names the failure class, the stage, a pipeline run id and a trace id. In Grafana you can click from this log line into the matching trace in Tempo. That linkage is what the telemetry question asks about.

(click) Scope matters. The fixture is synthetic and the guard refused a non-synthetic input. The screenshot proves the observability path works end to end on the fixture; it says nothing about detection quality on real data.

## 27  Retry, outage and rerun stay consistent

Step ten of the live run is recovery, and I want to show it on its own because it is where platforms usually disappoint.

(click) A task fails on its first attempt, a flaky task by design, and the telemetry line is healthy up to that point. A batch is loaded once.

(click) The orchestrator retries. Meanwhile the collector goes down, and the signals queue up.

(click) The retry finishes. The collector restarts and the backlog is delivered, so the gap closes. Loading the same batch again leaves the same row count, because DuckDB and PostgreSQL loads are atomic and idempotent.

All of this is a synthetic fixture run; it shows the mechanisms work, not how often they are needed.

## 28  Correlation groups log errors into incidents

Incident correlation, on the seeded synthetic scenario collection of the platform. It is a documented small collection, not real operations.

(click) A pipeline under fault produces many log errors. A log error is not an independent incident.

(click) Correlation groups the signals by run and time.

(click) The collection injects 14 incidents, every fault kind twice. 12 are covered, and two are not. I show the two uncovered ones as hollow.

(click) Root-cause precision is 1.00 over the incidents that were diagnosed, and the coverage is 0.86. The two numbers are always read together: a high precision with low coverage would hide the incidents that were skipped.

## 29  Early warning was limited for both kinds of fault

Failure prediction, on the synthetic AIOps corpus. It is exploratory.

(click) A progressive degradation: a signal drifts upward towards a failure.

(click) The warning level is crossed before the onset, so a warning is raised early. Recall for this kind of fault is 0.33.

(click) A sudden fault has no designed precursor. Recall here is 0.14. Most faults of both kinds were not flagged before onset.

(click) Overall on the test split: AUPRC 0.72 and F1 0.24 at ten percent validation false-positive rate; benign runs are flagged at 0.09. Prediction before onset is scored separately from detection after onset so the two cannot flatter each other.

## 30  On synthetic episodes, no single signal source covers every fault domain

Multimodal fusion, the exploratory AIOps evaluation. The corpus is synthetic: 960 episodes, split 553 train, 205 validation, 202 test, with a leakage audit. The evidence file labels it exploratory synthetic.

(click) Data-only signals catch silent data-quality faults completely but almost none of the infrastructure faults, 0.10.

(click) Logs alone cover the infrastructure and transform domains well and silent data faults only partly, 0.53.

(click) Metrics and traces catch infrastructure faults but score zero on silent data faults, and they raise no false alerts.

(click) All telemetry without data signals still reaches only 0.53 on silent data quality.

(click) The hybrid configuration reaches full recall in every domain. A policy that always alerts also reaches full recall, so read this against the price in the last column: 56.2 false alerts per hundred, against 7.8 for data-only. Because the corpus is synthetic, this shows the machinery can fuse modalities. It does not predict performance on real pipelines.

## 31  Text model: 0.69 seen, 0.20 unseen templates

A negative result, shown with the same weight as the positive ones. A local text classifier, TF-IDF with logistic regression and no language model, classifies fault episodes from log text.

(click) On templates it saw during training it scores a macro-F1 of 0.69.

(click) On templates it has never seen, 0.20. Over all test episodes, 0.49. The corpus has an explicit unseen-template split for exactly this. A system that memorises message templates degrades the day a developer rewords a log line.

(click) The right side is about abstention. The root-cause module declines to diagnose 31 of 138 test incidents, the hatched squares.

(click) Where it does diagnose, top-one precision is 0.93. Declining is a design choice: an honest coverage figure is better than a precision figure that hides the skipped incidents. All of this is synthetic and exploratory.

## 32  Every KPI has a denominator or a stated reason

The analytics layer is a KPI catalogue with 19 indicators across 9 areas, computed from recorded evidence.

(click) Coverage, execution, faults and detector indicators come first. Each has a numerator, a denominator, a unit and a source file.

(click) Cost, telemetry, reproducibility and AIOps indicators follow. The AIOps ones come from the seeded synthetic collection and are never presented as real operations.

(click) A ratio is never given without its denominator. A KPI whose source does not exist yet is marked not available, with the reason; currently 1. A log error is not an incident, so incident indicators count incident records, not log lines.

## 33  Verification bounds the code, not the science

This is contribution five. 1292 fast tests.

(click) Mutation testing changes the code on purpose and checks that a test notices: 4980 of 5102 mutants killed.

(click) Within the scientific modules, 1927 of 2014.

(click) 23 deliberate scientific faults form a set that the verifier is run against. 122 mutants survive. They are kept visible rather than argued away, and thresholds are risk tiered: the more critical the code, the higher the kill rate required, and a failure in a critical scope is never offset by passes in lower-risk code.

What this evidence is: bounded assurance that the code does what its tests say. What it is not: evidence that the benchmark design is scientifically valid. A perfect mutation score on a flawed protocol would still be a flawed protocol.

## 34  The unit executor is validated on synthetic fixtures; real runs are exploratory and scoped

This slide shows the lifecycle in synthetic mode, which is software validation and not a scientific result. The unit executor is the one entry point that runs the whole evaluation lifecycle for the five protocols; the exploratory studies used it in real mode, each with a registered configuration.

(click) Configuration validation first. Matching the registered configuration and resolving the source with digest checks apply to real mode only, which is why they are drawn hollow here.

(click) Protocol-native partitioning, train-only featurisation and post-split fault injection.

(click) Detector fit and score, alert-budget metrics and runtime measurement.

(click) Atomic artefact persistence, and a finished run with the same configuration digest is returned as it is, so runs are resumable. Synthetic mode uses seeded fixtures and never reads a registered view. Real mode runs only a registered configuration: the study purpose and the exact configuration are checked before any data is opened.

## 35  Exploratory studies cover 183 of 235 groups

An exploratory programme has run on part of the corpus. 183 of the 235 groups were evaluated, with the cluster as the unit of inference.

(click) A pilot, a first multi-mechanism study, a structural study (descriptive for two protocols), a repetition and a small-source study. The repetition ran the first design on clusters made eligible later; it checks recurrence and is not a test. The small-source study gave the groups below the registered size floors an exploratory pathway under a separate small-source profile, never pooled with the registered studies.

(click) 32 groups in 31 clusters are unevaluated, but nine clusters are outcome-exposed and excluded from confirmation, so 22 are usable. The sizing asks for 416 clusters, so that capacity is not met.

(click) The rest is reserved, excluded with a recorded reason (load failure, below even the small-source floor, no fault could be injected) or represented by a larger group of its cluster. Everything on this slide is exploratory.

## 36  The rule-minus-ML contrast is not one number, and it recurs

This is the clearest figure of the exploratory programme. Each row is a fault arm on tabular data; the dot is the mean over source clusters of the average recall of the value rules minus the average recall of the classical learned detectors, at a one percent alert budget. These are family averages: judging each family by its best member can change the sign.

(click) The first study: large multiplicative faults favour the rule detectors, small shifts favour machine learning. The sign depends on the fault mechanism, so there is no universal ranking.

(click) The repetition reruns the design on new clusters, all from one curator. The intervals are unadjusted bootstrap intervals.

(click) The sign matches in 4 of 5 arms. After Holm correction over the five arms only the registered fault and scale times thirty are distinguishable from zero. Exploratory; an interval that contains zero is not equivalence.

Reference for questions, not spoken:

Later check on other sources (exploratory): the same arms and detectors, unchanged, on 25 newly acquired tables from another repository (OpenML) give the same sign in 4 of 5 arms; every difference from the first panel has an interval that includes zero, so no replication is claimed. The 81 protected-reserve tables were not opened.

Neural detectors on the same tables (exploratory, library defaults): six neural detectors were added to the 25 tables before any neural result existed. Three runs timed out (one detector, one table) and stay counted as failures, and that table is left out of the contrasts it is incomplete for (3 timeouts). The variability ratio of the neural contrasts to the rule-minus-classical contrast is 1.62 with an upper limit of 2.57, above the registered threshold of 1.5, so the single rule-versus-classical contrast stays the planning basis of any confirmatory design and the neural contrasts are secondary (3 of five arms would have passed the rule).

Tuned detectors on the same tables (exploratory): four classical detectors at library defaults, with eight label-free configurations and with the full grid, three predefined random seeds. On the registered arm tuning changes mean recall by +0.008 and the full grid by a further -0.013; only isolation forest gains clearly (+0.060). Thirty-five local-outlier-factor runs on two large tables timed out and count as failures. Tuning costs several times the run time and leaves the planning contrast unchanged.

Cap, tuned neural detectors and factorial pilot (exploratory, three studies registered before their runs): on the eight largest exposed tables a cap of 5,000 training rows changes the classical detectors' mean recall by -0.014; the detector explains 79 percent of the variance and the cap 0.1 percent. Label-free tuning of four neural detectors changes mean recall by +0.001 on the registered arm and +0.044 on the small-shift arm, without showing the best achievable neural performance. In the factorial pilot classical minus neural is -0.167 at equal resources and -0.171 at best achievable, and 0 pairs of families change reading between the two. Rules are train-derived in this pilot; the domain-informed comparison is the next note and human cost is not measured.

Rules versus models with domain knowledge (exploratory, injected faults on six real tables, registered before the runs): at equal resources (5,000 training rows, defaults) mean recall at the 1% budget is 0.18 for generic rules, 0.27 and 0.34 for numeric-only and encoded learned detectors, and 0.73 for domain-oracle rules. The oracle reads its constraints from the complete clean table, so its contrast with generic rules (+0.57) is an information-advantaged upper bound, not a fair comparison, and the human cost of writing such rules is not measured. A later registered study read the same constraints from training rows only: recall 0.69 against 0.74, so the lead does not come mainly from reading test rows, but from 100 rows it falls to 0.23. The encoded representation changes mean recall by +0.07 net: it lets learned detectors see text faults at all and slightly lowers recall on numeric faults. Tuning inside bounded spaces keeps the ordering.

A check of stored runs found 32 of 826 principal-component runs that returned rounding noise; the two studies behind this figure hold none of them.

Cost and reliability (exploratory): 612 isolated cost runs, one process at a time under a registered quiet-machine protocol on a machine with ambient load, so 7 runs were flagged by the calibration probe and ratios are more reliable than seconds. Deep SVDD reruns were never bit-identical (0 of 36 pairs) and all were identical once the Python and numpy generators were also seeded (36 of 36), so the cause is unseeded generators, not threads; its rankings and recall were stable between reruns. Not a statement about real ETL faults.

Sensitivity to the fault-generation mechanism (exploratory, injected faults on six real tables, registered before the runs): 14 paired contrasts that change only how the fault is generated. A multiplicative factor instead of an additive shift changes mean recall by +0.25, an ordered-pair reversal instead of a column exchange by +0.21, a true blank instead of a placeholder by -0.17; the sign agrees under a replicate seed in 14 of 14 contrasts. Injected faults only: prevalence, training contamination and label definition were not varied, and nothing here speaks to natural anomalies or incidents.

Robustness extension and annotated telemetry (exploratory): 1020 injected-fault runs varied severity, prevalence and training contamination one at a time; contamination with the same fault removes much of the detection, and which family suffers depends on the mechanism. On IBM Cloud Console telemetry (65 arms, one system, operations data rather than ETL data) average precision is at most 0.028 against a positive share of 0.014: the producer's marked windows are barely separable with these features, and no detector ranking is claimed.

Event windows on real logs (exploratory): the proposed event-window unit was calibrated on 13 real event logs with injected faults. At 1,000 events the nearest-neighbour detector's median clean false-alert rate is 0.146 in time order against 0.071 when the windows are shuffled, so the excess belongs to the order of the windows (drift). The unit stays proposed; nothing is said about real faults.

Post hoc robustness note (exploratory): for the registered arm the mean contrast is 0.179 over 35 clusters in the first study and its repetition and 0.231 over 45 in the small-source study, and the sign survives removing any cluster, curator or domain. No label-free descriptor survives Holm correction, so no moderator is claimed. Curators are concentrated: 3.7 effective curators in the first two and 1.6 in the small-source study, so the intervals understate uncertainty about new sources.

## 37  The generator of a fault is part of the result

The injected positions and their number were held fixed. Only the code that damages the value changed.

(click) A multiplicative factor instead of an additive shift raises recall.

(click) So does a reversed ordered pair instead of a column exchange.

(click) A true blank instead of a placeholder lowers it. One injector per fault type would have led to a different conclusion. The main contrasts between rules and learned detectors did survive a generator written by others, on the same six tables; that is one library, not natural faults. A legal value put in the wrong row escapes almost every method; modelling each column from the others recovers part of it.

## 38  Which family leads depends on how its member is chosen

This is the central result, on one set of 25 tables and the same stored runs.

(click) Averaging every member, rules lead classical detectors by 18.8 points, interval 11.9 to 26.0.

(click) Choosing each family's member on the other tables, the difference is -0.1 points, interval -4.4 to +5.6. No lead is found. This is not evidence that the two families are equal.

(click) Taking the best member after seeing the test results gives -4.7. That reading is optimistic and no deployment can use it. The reversal is partly a matter of family size: seven candidates against two. With two members each, the choice on other tables gives +16.6.

## 39  Rule and ML detectors miss different units, and plain rank fusion does not recover the difference

Rule and machine-learning detectors miss different faults, so combining them looks attractive. The fusion study tested the simplest combination: reciprocal-rank fusion at the same alert budget.

(click) In all 10 arms fusion is below the member chosen without the labels of the evaluated cluster.

(click) In 7 of them the interval excludes zero.

(click) Only 2 of 20 co-primary contrasts survive Holm correction.

(click) 'Neither detects' is the largest share of injected units in most arms, from 0.36 to 0.83 for tabular faults. Later pipelines and separate alert channels were tested afterwards and showed no gain at equal false alerts, or were not compared there. The repetition shows the same pattern: fusion beats the ML member where rules dominate and stays below the best member everywhere.

## 40  Typical runs are cheap; nested pooled tables are the cost outlier

Cost is the cost question. These figures come from a replay of the first three registered studies, because the raw run directories of the original execution were lost.

(click) A typical run takes between 1.0 to 1.6 seconds on a MacBook Air.

(click) Nested pooled tables are the outlier, with a median of 14.2 seconds and 6.8 gigabytes at peak, and all timeouts in the neighbour methods kNN and LOF. One machine only; this is not a statement about cloud scale.

## 41  Neural detectors cost an order of magnitude more than a rule

These runs were made one at a time to measure cost, not detection.

(click) The capped autoencoder takes about thirteen times as long as the z-score rule.

(click) LUNAR takes about seventy times as long.

(click) Label-free tuning of isolation forest multiplies its cost and brought no detectable general gain. None of this is a production throughput figure.

## 42  On annotated telemetry the dataset decides more than the detector

A second registered study ran the same detectors in time order on three annotated datasets from different producers: cloud service telemetry, a metro air compressor and district heating substations. Each cell shows the ROC area with raw signals and then with lags and rolling statistics added.

(click) The temporal representation helps the substations and hurts the compressor. Adopting it from a single dataset would have been wrong for another.

(click) Thresholds calibrated on a past block do not keep their false-alert rate. The cloud telemetry intervals include chance, the compressor has only three failures in its evaluation block, and these are operations data, not data-quality faults. Judged as events, onsets or states, the same alerts score very differently; a different detector order at equal false alerts is not shown.

## 43  Recalibration lowers false alerts, and on one dataset the recall with them

The stored scores were recalibrated with rules that only read earlier rows. No detector was refitted.

(click) On the cloud telemetry false alerts drop sharply, and most of the detections go with them: the scores barely separate the marked windows.

(click) On the compressor the result is mixed. No rule held the target week after week.

## 44  Neither new representation improved ranking on calendar splits

The splits were fixed by calendar month, without looking at where the anomalies are, and both improvements were declared before computing.

(click) Aggregating the cloud telemetry into service signals does not help.

(click) Removing the past seven-day mean usually hurts, most on the compressor. These datasets had visible outcomes before the study.

## 45  Hybrid pipelines were not better than the rules at equal false alerts

A registered follow-up gave each pipeline the same reference and validation loads and alert budget as each of its parts.

(click) The declared rules rank faulty loads far better than the learned detector alone.

(click) Hybrids raise more alerts and so find more faulty loads, but at a matched false-alert rate they find fewer. No method held the nominal budget. An earlier pilot's recall gain came from a threshold set too low.

## 46  Real pipeline faults persist and look plausible

These are processing faults that one open pipeline fixed, rebuilt from its public releases, not injected ones. Generic detectors, fitted on the faulty table alone, mostly miss the wrong values, and cannot score a row that is not there. Fitting on corrected values, which a detector in use would not have, helps on three of the six. Where an operator was written in place of an owner, the wrong row looks more normal than the right one.

Five of the six wrong-value faults were already published one release earlier. What found the lost records was a reference from outside the table: the previous release for a new loss, the input tables or the form for an old one. These checks were written after the faults were known, so they are case studies.

A second producer documents lost loads. A volume monitor noticed 4 of 8 incidents; the monitors tested did not reliably detect losses of 2 to 4% in the totals. At other producers, a check saw a fault while it was partial or broke a bound. It was missed where history or computed fields carried it: on a statistics office's 32 incidents, detectors ranked wrong cells weakly, worst where the previous release already held them, and its accounting identities broke for only two. Unread incidents could not settle it: relations covered too few values. The small lead of learned detectors there came from a feature comparing quarters with their year. An injected study shows the condition: a check sees a complete fault only through something not changed with it. Isolated cases, no ranking.

## 47  How revisions decide where to alert

The check compares the output with its own copy of the source. If every load disagrees a little, alerting on any difference alerts on everything, so a calibrated cutoff is needed, and it hides losses smaller than the usual disagreement.

Real sources do not revise alike. Two publishers revise few loads, so alerting on any difference works. Two revise almost every load: then it alerts on everything, and the calibrated cutoff misses its budget and finds little. On the workforce data, comparing totals by age group still finds the loss, because revisions cancel in totals. The size of a change reveals zeroed values, not moderate ones.

A log of revised keys lets the check say it cannot tell, but it can never call a fault on a revised record, and one producer's published list covers under a quarter of the changes. All faults here are injected.

## 48  What the exploratory programme supports, and what it does not

Two things are supported and two are not.

(click) Supported, exploratory: the family contrast depends on the fault mechanism and severity, and this recurs on new clusters from one curator. Complementarity exists, and plain rank fusion does not recover it.

(click) Not supported: a universal ranking of detectors, equivalence from an interval that contains zero, and any confirmatory claim. Only 22 unexposed clusters remain unevaluated, and the sizing asks for 416.

(click) One caveat on provenance: the raw files of the first runs were lost with a work directory and replayed at the registering commits. The replay reproduces the committed analysis quantities exactly, but a byte-level comparison with the originals is not possible.

## 49  What the exploratory evidence answers, and what it leaves open

(click) Families. No family wins in general. The average learned detector trails the value rules on several arms, yet the best detector of a table is often a learned one, and choosing members on other tables finds no lead of rules over classical detectors. The neural runs are exploratory and secondary.

(click) Fault types. Large multiplicative faults and spikes favour value-reading rules; small shifts mildly favour learned detectors. What the synthetic tables showed for multivariate and drift faults did not carry over to real ones. On real pipeline faults, from one producer of cell-level truth, no comparison of families is possible.

(click) Threshold and time. The operating point alone can move recall several-fold on the same scores. With clean loads redrawn at random, 40 are enough to hold the false-alert level; in recorded order, no length up to 140 was, and on time-stamped sources slow change is a large part of the reason.

(click) Cost. Typical runs are cheap; nested pooled paths are expensive and timed out in replay, on one machine. On the platform there is evidence on synthetic data only: no single signal source covers every fault domain, and the local text model scores far lower on log templates it has not seen. None of these answers is a confirmatory estimate.

## 50  No confirmatory result yet, by design

This is the one slide where I state the status in full. Exploratory studies evaluated 183 of 235 groups. None of the 31 reserve clusters was evaluated; 9 of them are outcome-exposed and excluded, leaving 22 unexposed clusters against the 416 that the registered sizing needs. The deficit is 394. Recorded alerts awaiting a later release are a prospective test, not a confirmatory one.

Four conditions stand before a confirmatory result, and the first two are about data, not code.

(click) Enough unexposed clusters: 416 are needed and 22 remain, because the exploratory studies exposed the rest.

(click) Outcome-blind acquisition under a record registered in advance, or a prospectively amended design. The sizing and the protocol have not been changed.

(click) The confirmatory protocol is registered only once the sizing can be satisfied.

(click) One sealed run on the confirmatory cohort. Until then every finding is exploratory.

## 51  Five conditions, in order, before a fault is detected

This orders the evidence; it does not predict a detection rate. Some difference has to survive in what is read, the thing that shows it must not have moved with the fault, and the decision rule has to hold its operating point. Each row is backed by exploratory studies, some by one producer only.

## 52  Eight limitations bound the claims

These limits are why the conclusions are narrow.

(click) One: detector results are exploratory, on part of the corpus, and none is confirmatory. Two: 57 clusters were exposed to earlier outcomes, so they are excluded from the confirmatory claim.

(click) Three: natural faults come from several producers, one of which supplies most incidents, all read after the fact. Four: platform evidence is synthetic. Five: the effective sample is the source group, and groups with declared shared lineage form one cluster.

(click) Six: some detector and protocol pairs do not fit, and the neural detectors run out of the box on CPU, so I draw no general conclusion about neural methods; tuning can reorder detectors. Seven: mutation testing assures code, not design. Eight: all measurements come from one laptop.

## 53  Conclusion

To conclude, three statements.

(click) First, a check finds only what it can read, and which detector looks best depends on the protocol: the fault, the information read, the member chosen and the threshold. The evaluation unit follows the data shape, so a whole load can be the unit, not only a row.

(click) Second, the main finding: rules lead classical detectors by 18.8 points on family averages, by nothing measurable when members are chosen on other tables, and trail by 4.7 when the best member is picked afterwards. The corpus of 235 groups, the engine and the platform behind it are built and checked. On real pipeline faults generic detectors were weak, and a reference from outside the table helped with some, not all.

(click) Third, the sealed confirmatory run has not been taken: the corpus has 22 usable unexposed clusters against 416 required, and the confirmatory study has not been conducted. The instrument works and has produced exploratory evidence. It gives no general ranking of detectors, and its account of the conditions of detection is not a validated predictor.

Thank you. I am happy to take questions.

## B1  Backup

Backup material for questions. Nothing here adds a claim beyond the main slides.

## B2  Seven stages per group, counted from the registry

Each group moves through seven stages in the registry: from acquired to evaluated. A group can be technically executable while no scientific evaluation has been run on it.

Counts come from the dataset registry of 2026-11-26, before the exploratory studies of 2026-12-05; the empty bars were empty at that date. The coverage after those studies is larger.

## B3  Per-category counts

The counts per category. Batch-path acceptance is a dry-run outcome. Natural labels count groups whose source publishes fault labels, all equipment faults.

## B4  Five disjoint cohorts (design-time allocation)

The cohort table behind the stacked bar.

## B5  Statistical design in four lines

Statistical design, as in the thesis. The sample-size approximation is a planning guide; the exact computation uses the non-central t distribution.

## B6  Fusion configurations on the synthetic test split

All fusion metrics on the synthetic test split. The missing-modality check removes one modality from some episodes and still reaches the same recall on this corpus; it is not a field claim.

## B7  Platform costs measured on one laptop

Costs of the data-engineering layer, from the backend benchmark. They are single-machine measurements and say nothing about cloud-scale behaviour.

## B8  What each piece of evidence can support

Every row names its level and what it can support. The last row is empty on purpose.

## B9  Six later checks, all exploratory

Six analyses made after the main studies, each registered before it was computed, all exploratory and on injected faults except the last two.

The lead of batch rules survives matched false-alert rates. The reading of rules against classical detectors depends on how the member standing for a family is chosen and on how many there are.

Short histories and separate channels gave no usable gain. Natural faults rebuilt from public releases of one pipeline were mostly missed by generic detectors, which is not a comparison of families.
