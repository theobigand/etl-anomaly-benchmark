# Apache Superset over the DuckDB warehouse (BI decision record). The DuckDB version is the one that writes the file.
FROM apache/superset:6.1.0-py311
USER root
RUN uv pip install --python /app/.venv/bin/python duckdb==2.0.1 duckdb-engine==0.17.0
USER superset
