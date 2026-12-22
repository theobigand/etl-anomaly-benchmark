# Platform issues closed on the synthetic path: objective against delivery

Compared on 2026-12-22 (#308, platform part only). The closed issues are not reopened; what their objective names and
their criteria did not require is listed with the open issue that carries it, or as carried by none.

| Issue | Delivered | Narrower than the objective | Carried by |
|---|---|---|---|
| #146 dbt models | three models and tests on the synthetic orders | no models tied to benchmark outputs there | #341: `platform/dbt_warehouse` over committed summaries, ledgers, the catalog and project telemetry |
| #148 Airflow | a synthetic DAG with retry and failure; the DAG run id reaches the logs | no DAG for detectors, fault scenarios or result generation as experiment work; orchestration never authorizes a campaign | none for detector DAGs, by decision |
| #164 telemetry integration | correlation through the platform's wrappers | Spark's own metric sinks, dbt's structured log events, Airflow traces and logs | #349 added PostgreSQL metrics; the rest by none |
| #168 MLflow linkage | link table verified on a synthetic run | no scientific run is linked in MLflow | #341: published estimates reach their stored runs without MLflow |
| #170 operational models | log, span, metric, attempt and run models with grain and uniqueness tests | no incident, alert or score fact | incidents: #360 and #363; alert and score facts: none |
| #185 KPI models | a KPI catalog with denominators and a warehouse parity test | the AIOps indicators are reported as not available | #356 for the AIOps benchmark they depend on |
