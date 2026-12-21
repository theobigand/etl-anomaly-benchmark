# Platform direction and technology adoption policy (2026-12-21)

The project owner approved this direction on 2026-12-21. It plans work; it changes no code, result, protocol, fingerprint or
sealed partition. Issues remain the authoritative backlog.

## Why

A review of main at `201953c1` found that acquisition, scientific execution and publication facts use none of the platform
stack, while DuckDB, dbt, Airflow, Spark, PostgreSQL, MLflow and the observability services run one synthetic orders pipeline.
They are demonstrated, not integrated. The project keeps its wider goals (industrial data engineering, ETL, ELT and hybrid,
batch, micro-batch and events, governance, MLOps, AIOps, analytics, agents), so the answer is to give each technology a real
workload and consumer, or to decide on evidence to restrict or remove it.

## Direction

- **Reference industrial scenario** (#467): a synthetic, seeded order-processing system shared by the engineering workstreams.
  Every workload names its requirement, data, output, consumer and the decision it informs. Its evidence class is "synthetic
  operational scenario", never pooled with benchmark results. Being present in it does not show a technology is useful.
- **Real project workflows too:** committed summaries, ledgers, the dataset catalog, the publication pipeline and the project's
  own job telemetry. Technologies are not forced into one pipeline.
- **Scientific boundary:** no platform component feeds a detector input or changes the scientific core. Airflow may orchestrate an
  authorised workflow; it never grants authorisation, and the executor checks the record and fails closed.

## Technology decisions

| Technology | Decision | Carried by |
|---|---|---|
| DuckDB, dbt | deepen: models over scenario, project outputs and telemetry, judged family by family | #341, #357 |
| Spark | evaluate on representative workloads under comparable conditions; role open | #332, #358 |
| PostgreSQL | deepen: source system with transactions, constraints, concurrency, change capture, failures | #467, #352, #353, #332 |
| Airflow | complementary to the job runner and the executor | #468, #353 |
| MLflow | scientific tracking; full lifecycle for deployed operational models only | #355, #359 |
| Great Expectations | operational contracts, kept apart from the scientific detector | #333 |
| OpenTelemetry, Alloy, Loki, Tempo, Prometheus, Grafana | instrument the real executor and use the signals | #465, #466, #349, #354 |
| Event brokers, Spark streaming, change capture | objective kept; choose the least complex option that meets the requirements | #348 |
| Iceberg, Delta Lake | candidates; decided on scenario needs | #341 |
| BI platforms | requirements first, at most one tool | #350 |
| Drain3 | installed and smoke-tested, unused: compare, then adopt or remove | #305 |
| Streamlit | one-line stub with no consumer: remove | #464 |
| Optuna | candidate; an in-house label-free tuning engine covers current selection | #464 |
| Agents | kept, conditional on requirements, validity and safety | #334, #362 |
| pandas, NumPy, scikit-learn, PyOD, PyTorch, job runner, Explorer, Docker Compose | retain | existing |

The earlier DuckDB and Spark timings cover different scopes and environments and support no comparison.

## Rules for measurements and instrumentation

- Sizes grow in tiers until a recorded stop criterion: memory headroom, free disk (20 GB guard), run time or engine failure.
  There is no fixed size target.
- Real exposed datasets need a case-specific authorization before any engineering measurement: what may be read, no ground
  truth or detector, suitability, licence, an exposure-inventory entry and scientific limits. The protected reserve is excluded.
- With instrumentation on, scientific content must be equivalent (fingerprint, partitions, seeds, fault manifests, scores,
  decisions, metrics, results with declared variable fields removed). Runtime metadata may differ. It is off for isolated
  cost measurements.

## Adoption policy

A technology is meaningfully integrated when it answers a named requirement, runs in a representative workflow and something
consumes its output. Installation, a start, an import, a health check, a passing test or a closed issue is not enough.

| Category | Needed before it is called integrated |
|---|---|
| Scientific library | used by a registered protocol; a result depends on it |
| Development tool | enforced by a gate that has failed on a seeded defect |
| Infrastructure service | named consumer, measured resource cost, live check, a way to run without it |
| Analytical or presentation platform | answers a question existing surfaces cannot; numbers equal the governed source |
| Candidate | a problem statement and a measurable criterion before adoption |

Platform issues state their consumer and how the project runs without the component. A platform issue closes when its
objective is met; narrower criteria are recorded with the issue that carries the rest.

## Order of work

| Stage | Work | Depends on |
|---|---|---|
| 0 | technology register and documentation corrections (#464) | none |
| 1 | executor and job-runner instrumentation (#465); objective check of closed platform issues (#308) | none |
| 2 | reference scenario, first version (#467); failure scenarios (#353) | #467 before #353 |
| 3 | warehouse and governance (#341, #333); project telemetry (#466); service objectives (#354) | stages 1 and 2 |
| 4 | connectors (#352); orchestration (#468) | stage 2; #341 for the rebuild workflow |
| 5 | engine comparison (#332, then #358); events (#348) | stage 2; a quiet machine for timings |
| 6 | model lifecycle (#355, #359); AIOps (#356, #360, #361) | stages 3 to 5 |
| 7 | analytics and documentation (#350, #357, #313, #323, #307) | stage 3; #464 |
| 8 | agents and console (#334, #362, #363) | #356 |

None of this is on the academic critical path. Heavy runs wait while scientific experiments run on the same machine.
