# Great Expectations in the pipeline and what each comparator sees (#147)

`research/ge_validation.py` runs a **declared contract** of Great Expectations (GX 1.24.0, the version of the research lock,
ADR-0007) over the `raw` stage of the synthetic ELT: the order key is present and unique, the tier is one of `basic`,
`plus`, `premium` when it is given, the amount lies in 0 to 500, and at least 80 percent of the amounts are given. The
contract is written in `CONTRACT`; nothing in it is learned from the data it checks.

* **Structured events.** Each expectation emits `stage.completed` (rows checked) or `stage.failed` (rows unexpected,
  `failure_class=data_quality`, not transient) in the platform's event schema, so validation outcomes reach the logs and
  Loki and the failure taxonomy like every other stage. The report is `<dir>/quality/ge_validation.json`.
* **Policy.** `fail=True` (the pipeline's policy) raises `DataQualityFailure` after the report is written; `fail=False`
  continues and the report carries the outcome. A failed check never looks like a success.
* **On the injected faults of #149** (`docs/roadmap/PIPELINE_FAULTS.md`): duplicated orders break the uniqueness
  expectation and multiplied amounts break the range expectation; the contract passes on the clean stage.

## Information access of each comparator

A declarative check and a learned detector answer different questions with different information. None of them reads the
ground truth, the injection log or the operator; a fault is only ever found through the data.

| Comparator | What it is given | What it is not given |
|---|---|---|
| This contract (operational GX) | the declared constraints (key, allowed tiers, amount range, missingness bound), written by the engineer from the generator's specification, and the stage it validates | training data, labels, ground truth, injection information |
| dbt tests of `platform/dbt_orders` | the same kind of declared constraints (not null, unique, accepted values) and the comparison of the dbt mart with the DuckDB mart, which is a second source of information about the expected result | labels, ground truth, injection information |
| `etl_benchmark.quality` GX wrapper (scientific baseline) | expectations **learned in `fit` from the training data** (not null on every column, inner-quantile bounds per numeric column) | declared constraints, labels at fit time |
| Statistical rules and learned detectors (`zscore`, `iqr`, the PyOD and neural models) | numeric features of the training partition only | declared constraints, labels, ground truth |
| `fk_integrity`, `sequence_constraints`, `schema_path_rules` | the declared key relation, or constraints learned from clean training traces and schemas | the injection log, the truth file |

Consequences for any comparison: the operational contract has information a learned detector lacks (the declared range
and the allowed values), so a perfect score on a fault the contract states is a ceiling check and not evidence of
general superiority; a comparison that mixes an operational contract with a learned detector must report this
difference. The operational contract is not the scientific GX baseline and is not part of the frozen benchmark.

Not done: the contract is not yet a stage of the Airflow DAG or the tracked pipeline, and no GX metric is exported to
Prometheus; the outcomes are events and a report.
