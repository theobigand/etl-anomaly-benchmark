# Data observability metrics (#165)

`research/data_observability.py` measures, from a Parquet stage of the synthetic ELT, whether the data looks as declared,
and records the measurements as bounded operational metrics (`obs_metrics`, OpenTelemetry, optional and failure-proof).
Synthetic data only; the measurements describe one stage of one run and are not alert rates.

| Measurement | Metric | Unit | Meaning and denominator |
|---|---|---|---|
| rows | `etl.data.rows` | `{row}` | rows of the stage |
| null rate | `etl.data.null_rate` (label `column`) | ratio | missing values of a declared column over the rows of the stage |
| duplicate key rate | `etl.data.duplicate_key_rate` | ratio | rows whose key repeats an earlier row over the rows of the stage |
| freshness | `etl.data.freshness` | seconds | now minus the newest timestamp of the stage, never negative; undefined when every timestamp is missing |
| volume change | `etl.data.volume_change` | ratio | rows over the rows of the previous run; undefined without a previous run |
| schema drift | `etl.data.schema_drift` | columns | declared columns missing, plus extra columns, plus columns of another type |

An undefined measurement is not recorded. All six are histograms (one observation per run and stage), because a run is a
short-lived process and these are readings, not counts that add up.

**Bounded labels.** The only label is `column`, and only the columns declared in `EXPECTED` appear (an extra column counts
as schema drift but gets no series). No run, trace or dataset identifier and no row value is a label; `obs_metrics`
refuses any other attribute.

**Tested on fixtures** (`research/tests/test_data_observability.py`): clean stage, repeated keys, freshness with and without
a future timestamp, missing timestamps, volume change with and without a previous run, a missing, an extra and a retyped
column, an empty stage, the catalog and the registration of every metric with its unit.

Wired (#167): the tracked pipeline measures the raw stage after the ELT stage, records the histograms and keeps the scalars
(schema drift, duplicate key rate, freshness) as MLflow run metrics and in its summary; the live stack shows them in
Prometheus (`OBSERVABILITY_E2E.md`, scenario 10). Not done: no Grafana panel reads them and no alert uses them. The previous run's row count has to be supplied by the caller. No false-alert rate is inferred from logs.
