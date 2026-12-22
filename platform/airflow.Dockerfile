# Airflow with the synthetic ELT and dbt environment in a virtual environment of its own (ADR-0002, ADR-0004,
# ADR-0005): the orchestrator's constraints and dbt's Jinja stack never share an interpreter. The tasks call
# the research tooling (mounted read-only at /opt/airflow/research) with that interpreter.
FROM apache/airflow:3.4.0
RUN python -m venv /home/airflow/etl-venv \
 && /home/airflow/etl-venv/bin/pip install --no-cache-dir \
    duckdb==2.0.1 pyarrow==25.0.0 dbt-core==1.12.7 dbt-duckdb==1.11.1 \
    opentelemetry-distro==0.66b2 opentelemetry-sdk==1.45.2 opentelemetry-exporter-otlp-proto-http==1.45.2 \
 && /home/airflow/etl-venv/bin/pip install --no-cache-dir \
    numpy==2.4.6 pandas==3.0.6 scipy==1.17.1 scikit-learn==1.9.1 pyod==3.6.7 structlog==26.1.0
# The last line: the pins of the project workflows (platform/workflow.sh), the versions of uv.lock.
