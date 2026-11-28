# PostgreSQL relational store and integrity experiments (#145)

`research/pg_relational.py` is a synthetic experiment on disposable PostgreSQL databases (PostgreSQL 18.7, psycopg 3.3.9,
ADR-0006). It reads no benchmark view, fits no detector and changes no ledger count or scientific result.

1. A source database named `etl_src_<token>` gets a parent and a child table under a real foreign key. The synthetic rows
   have the shape of the P-REL runner, with two natural orphans among the children.
2. **Both outcome classes of the load are recorded**: rows accepted and rows the key rejects (each in its own savepoint,
   so a refused row does not undo the others). The report has `loaded` and `rejected`.
3. **The integrity fault runs only on an isolated copy**: `CREATE DATABASE etl_copy_<token> TEMPLATE etl_src_<token>`; there
   the registered `break_foreign_key` points some child rows at an absent parent, the key is added back and must be
   refused, and the orphans found must equal the injected rows. The source is checked afterwards (`source_unchanged`).
4. Both databases are dropped at the end, also when a step fails.

Isolation is enforced in code: every database name must match `etl_` and a token, a fault is refused on a name without the
`etl_copy_` prefix or equal to the source, and only the administrative connection creates or drops databases. Reports and
events hold counts and class names only: no SQL text, no query parameter, no row value and no connection string.

```
uv pip install "psycopg[binary]==3.3.9"                     # the `postgres` group of pyproject.toml
docker compose -f platform/compose.yaml --profile relational up -d --wait   # POSTGRES_PASSWORD must be set
PG_DSN=postgresql://etl:$POSTGRES_PASSWORD@127.0.0.1:55432/etl python research/pg_relational.py --seed 1 --faults 5
```

The `platform` CI job installs psycopg from `verification/environment/linux-x86_64-py311.postgres.lock.txt` and runs the
live tests against a PostgreSQL service container (`make verify-platform`); the tests that need no server run in the
routine suite.

Not done here: loading the pipeline's marts into PostgreSQL, transaction-isolation experiments beyond the load, and
operational metrics from the database (no PostgreSQL exporter is part of the stack).
