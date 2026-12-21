# Evidence classes and temporal protocols (2026-12-20)

Protocol definitions, written without running anything and without opening protected evidence. They make the three evidence classes, the chronological, drift, streaming and isolated-cost protocols
implementation-ready. The owner approved this protocol design on 2026-12-20. No scientific run is authorized or implied by this document; each protocol below needs its own registration, unit approval, bound authorization record and
lifted freeze before a run, as for every other study.

## 1. Three evidence classes

The class of a study is set by where the anomaly label comes from, never by the detector or the data size. Classes are never pooled into one estimand and never share a confidence interval.

| Class | Label source | Eligible data | Label review | What it may support | What it may not support |
|---|---|---|---|---|---|
| Natural | The producer of a public dataset marked the anomalous rows, windows or series. The mark was made independently of this work. | Datasets with a documented marking procedure, a licence that permits local analysis, a provenance group that is not linked to a table already used in the same estimand, and enough marked and unmarked units per series. | The documentation of the marking is read and summarised per dataset; labels are used as given; disputed or undocumented marks make the dataset proxy-labelled (see below). | "Detection of the producer's marked anomalies on these datasets", with the share of marked units and the detection protocol stated. | Any statement about ETL faults in general, about the detection of faults the producer did not mark, or about the correctness of the marks. |
| Documented incident | A report by an independent organisation describes a real data-pipeline or data-quality incident with a time, a cause and an affected dataset. | Public post-mortems and incident records with enough detail to say which data or telemetry would have shown the incident; the data for the incident must exist publicly. If it does not, the incident stays a described case and enters no estimate. | Two reviews of every record against a written coding rule (`docs/research/incident_validation/coding_rule_v2.md`); agreement is reported; nothing is inferred or invented. | A case study or a count of incident types, with the detector-visible signal stated. | Any rate, any detector ranking, or any claim that an incident would have been detected: the sample is not a sample of incidents. |
| Injected | The study creates the anomaly with a registered operator, severity and seed on a table, window, batch or log. | Any table of an exposed provenance group (never the protected reserve). | The operator is validated for effective injection (the changed units differ from the original) and the truth set lies in the test units; a realism check against natural labels is possible for statistical and temporal operators only. | Controlled comparisons of detectors and conditions ("detectors react differently to scale and shift faults"), with injection arms reported separately. | Detection of real faults, absolute recall in production, any natural-anomaly statement. |

Two further labels exist and are not a fourth class. Proxy-labelled data (the minority class of a classification table, the labelled outliers of a benchmark collection) is reported as outlier detection on tables, in the sensitivity role the claim ladder
of the design decision of 2026-11-21 gives it. Incident-inspired injected faults (an operator designed to imitate a documented incident, such as a stale batch or a duplicate load) are injected faults and carry the injected class; the incident is cited as the motivation only.

Claim wording follows the claim ladder: "anomaly detection in ETL pipelines" is reserved for documented independent incidents with data; controlled injected faults are "controlled data-quality faults in ETL-style loads"; labelled tables are "outlier detection on tables".

### Classification of the existing studies

| Study | Class | Note |
|---|---|---|
| First to fifth exploratory studies, sixth (neural), seventh (tuning), fit-cap, tuned-neural and factorial pilot | Injected (registered rule and operators on exposed tables) | The registered positive rule of a table is itself a proxy-labelled arm (tabular outlier rule), reported as its own arm |
| Labelled pool study (17 detectors on 100 labelled problems) | Proxy-labelled on tables (labels of the benchmark collections) | Not natural ETL anomalies |
| Natural chronological study on SKAB and NAB series | Natural (producer marks, own timestamps) | Industrial and cloud-metric series, not ETL logs |
| Chronological pilot on Credit Card | Proxy-labelled; synthetic drift for the drift monitor | Fraud labels are producer labels but the data is not a pipeline |
| Batch pilot, relational calibration, event-window and document-batch units | Injected (batch, relational and window faults on real tables and logs) | Natural orphan sources found in relational data are described in `RELATIONAL_NATURAL_ORPHAN_SOURCES_2026-12-20.md` and form a natural check, not an estimate |
| Incident catalog and incident validation | Documented incident (coded records, no data) | Descriptive only |
| Confirmatory design | Injected, on the protected reserve; sealed | Not opened by this work |

Manuscript, deck and Explorer wording follows the table: each result names its class in plain words next to the number. The check is a test of the publication facts (the class label of every study listed in the facts must be one of the three plus proxy-labelled).

## 2. Search protocol for natural anomalies and incidents (the data work behind the classes)

1. A dated search log: query, source, date, number of hits, decision. Sources: public data repositories, process-mining and telemetry collections, post-mortem collections. Negative findings stay in the log with the reason
   (`docs/research/incident_validation/round2_search_log.md` is the first instance).
2. A candidate table: dataset or incident, producer, version or retrieval date, licence, marking procedure, number of units and marked units, linkage to groups already used, decision (eligible, proxy, rejected) and the reason.
3. Eligibility for the natural class requires all of: documented independent marking, licence that allows local analysis, no linkage to an exposed group within the same estimand, at least 30 unmarked and 5 marked units per series (below that
   the series is reported but not estimated), and a timestamp or an order that the dataset itself provides. A candidate that fails one condition is kept in the table with the failed condition named.
4. Nothing is inferred: if a dataset's marks cannot be read from its documentation, it is proxy-labelled, not natural.

## 3. Chronological protocol (one estimand: detection of marked or injected units after a fixed past)

- Order: the dataset's own timestamp, ties broken by row order; no shuffling. Series without a trustworthy order are not eligible.
- Split: a past block (first 60 percent, fit), a validation block (next 20 percent, threshold from the clean alert budget: the 0.99 quantile of validation scores by default), a future block (last 20 percent, evaluated). Series with fewer than 30
  units per block are skipped and listed. Natural labels in the past block are not used; the past block may contain anomalies and this is a reported sensitivity arm (clean-past versus contaminated-past, where the producer's marks allow it).
- Comparison to the stratified random split on the same rows, features and detectors (the existing pilot design); the difference is reported as the cost of ignoring time, per dataset, with an interval over datasets (the cluster is the dataset or provenance group).
- Detectors: the registry detectors that fit on a feature table of the series; sequence models are added only through a registered feature extraction (lag windows of fixed length).
- Metrics: recall and false alerts at the budget, average precision, time to first alert after each marked event (series with event structure), reported per series and pooled over series by the cluster bootstrap.

## 4. Drift protocol

- Reference window and monitoring windows of fixed counts; a drift monitor compares each window with the reference by a distribution distance (population stability index and Kolmogorov-Smirnov for numeric columns, chi-square for categories), the threshold set
  from the reference by a label-free resampling of reference windows.
- Evaluation on (a) synthetic drift with a known change point (step, gradual, seasonal) injected into a real stable series: detection delay and false-alert rate before the change point; (b) natural series with marked change points where the producer provides them.
- Reported separately: the drift monitor alone, and the anomaly detector's false-alert rate before and after the change point (how drift inflates false alerts); retraining policies (never, fixed period, on drift alarm) are compared on false alerts, recall after drift and fit cost.
- The synthetic and the natural drift evidence stay in separate tables.

## 5. Streaming and micro-batch protocol

- Three modes registered separately and never pooled: batch (the whole future block scored once), micro-batch (blocks of a registered size, a fit on the past only, scores per block), streaming (one unit at a time, online update allowed or not, as an arm).
- Online adaptation arms: frozen model, periodic refit on the last N units, incremental update where the detector supports it; the arm is a factor, the detector family is another, and a detector without incremental support appears only in the frozen and refit arms.
- Metrics: false-alert share over time (per block), recall of marked units, detection delay, per-unit latency at the 50th and 99th percentile, throughput, recovery after a change point (units until the false-alert share returns within a tolerance of the reference), and overhead of the adaptation (seconds and memory of the refit).
- Latency definition: time from the unit's availability to its score, measured inside the evaluation process with the scoring call isolated from data loading.
- Sizing: the cluster is the dataset; the registered pilot of the batch protocol (`batch_pilot_results_2026-12-19.md`) shows that the batch variance (SD 0.129) is too large for a confirmatory batch contrast in the tabular stratum, so every streaming and micro-batch study is exploratory until its own variance pilot exists.

## 6. Isolated cost protocol

- A timing campaign runs alone on the machine: no other job of this project, no mutation run, no build; a pre-run check records the load average (below 1.5 per core over five minutes), free memory and free disk, a post-run check records them again; a run
  that starts above the limit waits, never proceeds.
- Fixed environment: one thread per detector process unless the thread count is the factor, CPU model, operating system, interpreter and library versions recorded in the manifest.
- Repetition: five repetitions per cell after one discarded warm-up, in randomised cell order, with the median, interquartile range and the number of repetitions reported; a cell with a relative interquartile range above 30 percent is flagged.
- Capped and uncapped runs, tuned and default runs and neural and classical runs are separate cells (training-size cap and tuning are factors of the cost table, never silently pooled with uncapped defaults).
- Quantities: fit seconds, scoring seconds per 1,000 units, peak resident memory, number of trained epochs or trees, convergence flag, and for tuned detectors the tuning seconds with the number of configurations tried.
- Results enter the cost tables of the paper, the deck and the Explorer from the campaign record only. Timings of studies that ran on a shared machine (all exploratory studies to date) are labelled loaded-machine timings and are never merged with isolated timings.

## 7. What is implemented and what is not

Implemented and tested: injection and evaluation of table, batch, relational, event-window and document units (their own registrations), the chronological split and the window drift monitor (`research/temporal_pilot.py`, `research/natural_temporal.py`,
`research/temporal_decision.py`), fit caps and label-free tuning for tabular detectors, the cost recording of every run (seconds and resident memory per subprocess), and the registered analysis tools.
Not implemented: the incremental and micro-batch scoring loops, the latency percentiles inside the scoring call, the isolated-run guard (load check), the retraining-policy arms and the candidate table of the natural search. Each is a named gap, not a hidden one, and
the protocols above fix its design so that implementation needs no further design decision. None of them is run in this cycle.
