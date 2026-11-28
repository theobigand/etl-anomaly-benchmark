# Faults injected into an actual pipeline stage (#149)

`research/pipeline_faults.py` takes the output of a synthetic ELT run (`docs/roadmap/ELT.md`), copies it to a directory of
its own and injects a registered mechanism of `fault_protocols` into the `raw` stage of the copy. The original is never
touched; the copy must not lie inside `verification/evidence`, `experiments/results` or `docs/thesis-remediation/evidence`.
The dbt stage then runs over the faulty copy and the result is recorded.

| Mechanism | What is injected | What a healthy pipeline is expected to show |
|---|---|---|
| `duplicate_rows` | copies of existing orders are appended | the unique test on the order key of `stg_orders` fails |
| `univariate_outlier` | the amount of some orders is multiplied (default factor 10) | the dbt mart no longer equals the DuckDB mart and its singular test fails |

```
# library only: pipeline_faults.run_faulted(elt_out, dest, mechanism, k, seed, dbt)
```

`<dest>/faults/fault_manifest.json` records the stage, mechanism, severity, seed, the SHA-256 and row count of the original
and of the changed data, the ground truth (positions of the faulty rows), the expected behaviour, the limitations, and
after `run_faulted` what dbt did (`failed_nodes`, `failure_class`, `noticed`). With the real dbt both mechanisms are
noticed and classified `data_quality` (`test_dbt_integration.py`, platform job).

Ground truth stays in the manifest. It is not logged, not a metric attribute, not an MLflow tag or parameter, and the
faulty copy is named by stage and mechanism; the telemetry filters of `obs_redaction` also remove the vocabulary of
injected faults from free text (`test_pipeline_faults.py` checks logs, names and the returned summary). The fault is
synthetic and is never described as a natural incident.

Limits: one stage, two mechanisms and dbt tests as the only detectors; no learned detector reads this data. A new
mechanism needs a scientific definition before it is added. The faulty runs are not wired into the Airflow DAG or the
tracked pipeline yet, so they do not appear in MLflow or the dashboards.
