# ETL anomaly benchmark: a research platform and its operational layer

Snapshot of 2026-11-29. Every number below is a placeholder resolved by `research/portfolio.py` from the KPI catalog or
the scripted investigation, so a figure is an output of the code and not a typed value. Regenerate with
`python research/portfolio.py --date <date> --output docs/portfolio/CASE_STUDY.md`.

## What it is

A thesis benchmark of anomaly detection on ETL data (the scientific part, frozen while owner decisions are pending) and an
industrial platform around it: an ELT pipeline, orchestration, observability, MLOps tracking and an AIOps layer. The two are
kept apart: the platform code is outside the scientific fingerprint and never reads benchmark data.

## Status labels

| Label | Meaning |
|---|---|
| integrated | merged and run in the hosted checks or the local real-service run |
| demonstrated locally | run end to end on the development machine against real services |
| synthetic validation | checked on seeded synthetic scenarios only; not a scientific or real-world result |
| outstanding | needs an owner decision, independent review or experimental evidence |

## By discipline

| Discipline | What exists | Status |
|---|---|---|
| Data engineering | seeded ELT over Parquet (DuckDB), dbt build, a Spark mart equivalent to the DuckDB one, a PostgreSQL integrity experiment; DuckDB ELT of 100,000 rows in 0.5691 seconds on one machine, Spark in 4.974 seconds | integrated; demonstrated locally |
| Data quality and observability | Great Expectations contract, six data observability readings per run, telemetry archived with a verified manifest | integrated; demonstrated locally |
| Orchestration | Airflow DAG with retries and a permanent-failure case | demonstrated locally |
| MLOps | MLflow runs linked to pipeline run, DAG run, trace and artifact digests; a link table that works offline | integrated; demonstrated locally |
| Observability | OpenTelemetry through Alloy to Loki, Tempo and Prometheus, Grafana provisioning, an alert, and navigation from the failing log line to its trace and run record; telemetry on adds 8.23 percent wall time at 1,000 rows | demonstrated locally |
| Data science | detector protocols with five proposed units (row, time_window, event_sequence, relationship, nested_path); 0.966 (85 / 88) detector-unit cells have a technical path, 0.000 (0 / 88) are scientifically approved | integrated; outstanding (approval) |
| Data analytics | KPI catalog with denominators, an offline dashboard with derived result labels, operational data models with explicit grains | integrated |
| AIOps | incident catalog with a separate ground-truth manifest, point-in-time features, leakage audit, baselines, incident grouping, ranked root-cause candidates with abstention | synthetic validation |

## Scientific readiness (not a result)

Of the acquired provenance groups, 0.200 (47 / 235) are executable, and 0.000 (0 / 235)
have been executed under the new protocol: no benchmark experiment has run since the experiment freeze. Outcome exposure of
earlier work is tracked: 0.247 (57 / 231) clusters. These are readiness counts, not detector results.

## An incident investigation (synthetic)

The scripted investigation of a dependency failure on the seeded collection (`CASE_STUDY.md`): the failing runs raise
4 failed events; a fixed failure-count rule detects it after 3000000000
nanoseconds; the grouping turns the failures into one incident record (basis: dependency, retry); the diagnosis ranks
dependency failure first (status diagnosed). Over the whole collection the grouping gives
12 records for 14 injected incidents, and root-cause precision is
1.000 (12 / 12) over diagnosed records with coverage 0.857 (12 / 14); the slow-run kind is
not detected by the failure rule.

## Expanded exploratory AIOps and live observability evidence

- Live observability scenario (#167): 1.000 (11 / 11) steps verified against real Docker services (Airflow, DuckDB, dbt, Spark, PostgreSQL, Great Expectations, MLflow, OpenTelemetry, Alloy, Loki, Tempo, Prometheus, Grafana) on synthetic fixtures, with live authenticated Grafana dashboard renders archived.
- Operational NLP (#172) on the expanded synthetic Corpus v2 (local TF-IDF only, no LLMs): train-fitted TF-IDF word logistic classifier achieves 49.38 percent held-out test macro-F1 (degrading sharply on unseen phrasing templates and silent data faults); query-excluded historical incident retrieval reaches 54.18 percent MRR.
- Multimodal fusion (#180) across five configurations on identical Corpus v2 splits: hybrid calibrated score fusion reaches 100 percent recall at 56.25 percent false-alert burden, illustrating complementarity between data-quality checks (catching silent data faults) and telemetry (catching infrastructure faults) alongside unseen-template threshold drift.

## What this does not show

* No detector performance on real ETL data: the benchmark is frozen, and its owner decisions and independent review are
  outstanding.
* The historical v1 AIOps figures above come from 14 synthetic incidents (`incident_catalog.py`) and are not evidence of diagnostic skill; the expanded v2 NLP and multimodal fusion evaluations come from the synthetic multimodal corpus (`operational_corpus.py`). Neither is evidence of real-world production operations or scientific benchmark validity.
* Failure prediction on the v1 collection is unsupported, deep models are
  not justified, and the data-only against telemetry comparison is
  not feasible. On v2, pre-onset failure prediction remains modest on progressive degradation and near-chance on sudden faults.
* Spark native JMX metrics sinks and a standalone PostgreSQL exporter remain outside the local observability stack.
