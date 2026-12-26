# Getting started from a fresh clone (#188)

Two separate environment families remain on purpose. The local project workflow uses `uv.lock`, while `environment.yml`
and the platform-specific Conda locks remain the immutable restoration record for sealed scientific results. DuckDB, dbt,
the PostgreSQL client and containers use optional platform environments, so they do not alter either environment family.

For a guided demonstration of the whole platform use `platform/demo.sh` ([PLATFORM.md](PLATFORM.md)); the steps below set the pieces up by hand.

## 1. Local project environment and scientific restoration

Follow the README with `make env`, `source .venv/bin/activate`, then `make test`. uv installs its managed Python 3.11.17 and
the exact scientific versions constrained in `pyproject.toml`. The hosted CI uses the Linux hash locks through
`verification/runner/install_locked.sh`. Reproduction of sealed results continues to use the historical Conda recipe or
platform lock because those files remain inputs to the archived scientific fingerprint.

## 2. Platform environments (verified on 2026-11-28 from a fresh clone)

Needs `git`, Python 3.11 and `uv` (or pip 25.1 or later, which also understands `--group`).

```
git clone <repository> && cd etl-anomaly-benchmark
uv venv ../elt --python 3.11
uv pip install --python ../elt/bin/python --group elt --group research        # DuckDB 2.0.1, PyArrow
../elt/bin/python research/elt_duckdb.py --out /tmp/elt-demo --rows 100       # prints the manifest with a run_id

uv venv ../dbt --python 3.11                                                   # dbt keeps its own environment (ADR-0005)
uv pip install --python ../dbt/bin/python --group dbt --group elt             # dbt-core 1.12.7, dbt-duckdb 1.11.1
../elt/bin/python research/dbt_runner.py --elt-out /tmp/elt-demo --dbt ../dbt/bin/dbt   # invocation id and lineage
```

Checked in a clone of the repository with these commands: the ELT wrote its manifest, `dbt_runner` ran the build and wrote
the record, and with `pytest pandas numpy` added to the ELT environment `PLATFORM_REQUIRE=1 pytest
research/tests/test_elt_duckdb.py research/tests/test_dbt_integration.py` (with `DBT_BIN` set to the dbt above) passed (25
and 9 tests). For PostgreSQL add `--group postgres` and set `PG_DSN` (`docs/roadmap/POSTGRES.md`). The hosted CI installs
the same pins from `verification/environment/linux-x86_64-py311.{elt,dbt,postgres}.lock.txt` with
`verification/runner/install_platform.sh`.

## 3. Services in containers (Docker, Apple Silicon or Linux)

The compose file `platform/compose.yaml` has one profile per component; each starts alone. Credentials come from the
environment and the scripts generate throwaway ones. See `docs/roadmap/COMPONENT_CHECKS.md` for every check, where it runs
and its result; the shortest useful ones:

```
platform/smoke.sh observability          # Prometheus, Loki, Tempo, Alloy, Grafana start, answer and shut down
platform/e2e_check.sh                    # the tracked pipeline under Airflow, read back from every backend
platform/spark_check.sh                  # the mart on Spark local mode against DuckDB
```

`e2e_check.sh` needs several images and a few GiB of memory (about 7 GiB for the Docker VM is enough on a 16 GiB Mac);
it removes its containers and volumes when it ends.

## 4. Reading order

`docs/roadmap/RESEARCH_ROADMAP.md` (current priorities), `docs/architecture/adr/` (one decision record per component),
`docs/roadmap/ELT.md`, `OBSERVABILITY_E2E.md`, `COMPONENT_CHECKS.md`.
