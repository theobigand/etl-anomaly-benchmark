"""The workload families of the engine comparison (#332), once per engine.

Protocol: ``docs/roadmap/ENGINE_PROTOCOL.md``. Every engine reads the same seeded Parquet files and
returns a small table of integers and text, so equal results are exactly equal. A pass is ``load``
(files into the engine's own representation) then ``process``. Synthetic data only.
"""

from __future__ import annotations

import hashlib
import io
import json
from collections.abc import Sequence
from decimal import Decimal
from pathlib import Path
from typing import Any

SQL_ENGINES = ("duckdb", "spark", "postgres")
ENGINES = ("pandas", *SQL_ENGINES)
ARRANGEMENTS = ("etl", "elt", "hybrid")
WIDE = 30
BATCHES = 100
SPLIT = "arrangement"
#: tables each family loads before processing; families reading during processing list none
TABLES: dict[str, tuple[str, ...]] = {
    "wide_aggregation": ("wide",),
    "large_join": ("fact", "dim"),
    "skewed_join": ("fact", "dim"),
    "window": ("fact",),
    "nested": ("nested",),
    "partitioned": (),
    "upsert": ("target", "delta"),
    "quality_profile": ("fact",),
    "stream_windows": (),
    "relational_ingest": ("raw", "customers"),
    SPLIT: (),
}
FAMILIES = tuple(TABLES)


def engines_of(family: str) -> tuple[str, ...]:
    return ARRANGEMENTS if family == SPLIT else ENGINES


def digest(rows: Sequence[Sequence[Any]]) -> str:
    """SHA-256 of the sorted rows with every number as an integer."""

    def value(v: Any) -> Any:
        if v is None or isinstance(v, str):
            return v
        if isinstance(v, float | Decimal) and v != int(v):
            raise ValueError(f"a result value is not an integer: {v!r}")
        return int(v)

    clean = sorted(([value(v) for v in row] for row in rows), key=json.dumps)
    return hashlib.sha256(json.dumps(clean).encode()).hexdigest()


# --- data ---------------------------------------------------------------------------------------


def generate(out: Path, family: str, rows: int, seed: int) -> Path:
    """Write the input files of one family and size; an existing directory is reused."""
    import duckdb

    final = out / f"{family}_{rows}_s{seed}"
    if final.exists():
        return final
    part = final.with_name(final.name + ".part")
    part.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()

    def h(salt: int, modulus: int) -> str:
        return f"(hash(i * 1000003 + {salt + seed * 7919}) % {modulus})::bigint"

    def write(name: str, select: str, count: int = rows, partition: str = "") -> None:
        target = part / name if partition else part / f"{name}.parquet"
        option = f", partition_by ({partition}), overwrite_or_ignore" if partition else ""
        con.execute(
            f"copy (select {select} from range({count}) t(i)) to '{target}' "
            f"(format parquet{option})"
        )

    keys = max(10, rows // 10)
    skew = f"case when {h(2, 100)} < 80 then 1 else {h(3, keys)} end"
    fact = (
        f"i::bigint as id, {skew if family == 'skewed_join' else h(1, keys)} as k, "
        f"{h(4, max(10, rows // 100))} as cust, (i * 3 + {h(5, 7200)})::bigint as ts, "
        f"{h(6, 100000)} as amount, case when {h(7, 50)} = 0 then null else {h(8, 9)} end as qty, "
        f"(1 + {h(9, 12)})::bigint as month"
    )
    if family == "wide_aggregation":
        columns = ", ".join(f"{h(100 + c, 10000)} as c{c}" for c in range(WIDE))
        write("wide", f"{h(1, 1000)} as g, {columns}")
    elif family in ("large_join", "skewed_join"):
        write("fact", fact)
        write("dim", "i::bigint as k, 'group-' || (i % 100) as grp", keys)
    elif family in ("window", "quality_profile"):
        write("fact", fact)
    elif family == "partitioned":
        write("fact", fact, partition="month")
    elif family == "nested":
        items = ", ".join(
            f"{{'sku': {h(10 + n, 500)}, 'qty': 1 + {h(20 + n, 5)}, 'price': {h(30 + n, 9999)}}}"
            for n in range(3)
        )
        write("nested", f"i::bigint as id, list_slice([{items}], 1, 1 + {h(9, 3)}) as items")
    elif family == "upsert":
        write("target", f"i::bigint as id, {h(6, 100000)} as amount")
        # a tenth of the target size: every other row updates a key, the others are new
        write(
            "delta",
            f"(case when i % 2 = 0 then i * 10 else {rows} + i end)::bigint as id, "
            f"{h(11, 100000)} as amount",
            rows // 10,
        )
    elif family == "stream_windows":
        for batch in range(BATCHES):
            size = max(1, rows // BATCHES)
            write(
                f"batch_{batch:03d}",
                f"(({batch * size} + i) * 3 - {h(5, 7200)} + 7200)::bigint as ts, "
                f"{h(6, 100000)} as amount",
                size,
            )
    else:  # relational ingestion and the arrangements share the raw order rows
        customers = max(10, rows // 100)
        # one row in a hundred: unknown customer, negative amount, or a repeat of the row before
        repeat = f"(case when {h(12, 100)} = 0 and i > 0 then i - 1 else i end)"
        inner = (
            f"{repeat}::bigint as id, "
            f"case when hash({repeat} + {seed}) % 100 = 0 then -1 "
            f"else (hash({repeat} * 3 + {seed}) % {customers})::bigint end as cust, "
            f"case when hash({repeat} * 5 + {seed}) % 100 = 0 then -5 "
            f"else (hash({repeat} * 7 + {seed}) % 100000)::bigint end as amount"
        )
        write("raw", inner)
        write("customers", "i::bigint as cust, 'tier-' || (i % 3) as tier", customers)
    con.close()
    part.rename(final)
    return final


# --- the shared SQL ------------------------------------------------------------------------------


def query(family: str, engine: str) -> str:
    """The processing statement of a family that is one query."""
    if family == "wide_aggregation":
        parts = ", ".join(f"sum(c{c}), min(c{c}), max(c{c})" for c in range(0, WIDE, 3))
        return f"select g, count(*), {parts} from wide group by g"
    if family in ("large_join", "skewed_join"):
        return (
            "select d.grp, count(*), sum(f.amount) from fact f join dim d on f.k = d.k "
            "group by d.grp"
        )
    if family == "window":
        return (
            "select count(*), sum(running), sum(case when place <= 3 then amount else 0 end) from ("
            "select amount, sum(amount) over (partition by cust order by ts, id rows between "
            "unbounded preceding and current row) as running, row_number() over "
            "(partition by cust order by amount desc, id) as place from fact) t"
        )
    if family == "nested":
        source = {
            "duckdb": "select unnest(items, recursive := true) from nested",
            "spark": "select inline(items) from nested",
            "postgres": "select (e->>'sku')::bigint as sku, (e->>'qty')::bigint as qty, "
            "(e->>'price')::bigint as price from nested, jsonb_array_elements(items) e",
        }[engine]
        return f"select sku % 50, count(*), sum(qty), sum(qty * price) from ({source}) x group by 1"
    if family == "partitioned":
        return "select month, count(*), sum(amount) from fact where month in (3, 4) group by month"
    if family == "quality_profile":
        return " union all ".join(
            f"select '{c}' as name, count(*) - count({c}), count(distinct {c}), min({c}), max({c}) "
            "from fact"
            for c in ("id", "k", "cust", "ts", "amount", "qty", "month")
        )
    raise ValueError(f"{family} is not a single query")


ACCEPTED_ROWS = (
    "select id, cust, amount from raw where amount >= 0 and cust in (select cust from customers)"
)
WINDOW_OF = "ts - ts % 3600"


def merge_batch(source: str) -> str:
    """Upsert one micro-batch into the window state (DuckDB and PostgreSQL)."""
    return (
        f"insert into state select {WINDOW_OF}, count(*), sum(amount) from {source} group by 1 "
        "on conflict (w) do update set n = state.n + excluded.n, "
        "total = state.total + excluded.total"
    )


INGESTED = (
    "select (select count(*) from orders), (select sum(amount) from orders), "
    "(select count(*) from raw) - (select count(*) from orders)"
)
CONSTRAINED = (
    "create table ref_customers (cust bigint primary key)",
    "create table orders (id bigint primary key, cust bigint references ref_customers (cust), "
    "amount bigint check (amount >= 0))",
)
STATE = "create table state (w bigint primary key, n bigint, total bigint)"
UPSERT = (
    "insert into serving select * from delta "
    "on conflict (id) do update set amount = excluded.amount"
)
UPSERTED = "select count(*), sum(id), sum(amount) from serving"


# --- engines -------------------------------------------------------------------------------------


class Pandas:
    def __init__(self, data: Path) -> None:
        import pandas as pd

        self.pd, self.data, self.frames = pd, data, {}

    def load(self, family: str) -> None:
        self.frames = {t: self.pd.read_parquet(self.data / f"{t}.parquet") for t in TABLES[family]}

    def process(self, family: str) -> list[Sequence[Any]]:
        pd, f = self.pd, self.frames
        if family == "wide_aggregation":
            spec = {
                f"{how}{c}": (f"c{c}", how)
                for c in range(0, WIDE, 3)
                for how in ("sum", "min", "max")
            }
            out = f["wide"].groupby("g").agg(n=("c0", "size"), **spec).reset_index()
            return out.values.tolist()
        if family in ("large_join", "skewed_join"):
            joined = f["fact"][["k", "amount"]].merge(f["dim"], on="k")
            out = joined.groupby("grp").amount.agg(["size", "sum"]).reset_index()
            return out.values.tolist()
        if family == "window":
            frame = f["fact"].sort_values(["cust", "ts", "id"])
            running = frame.groupby("cust").amount.cumsum()
            top = frame.sort_values(["cust", "amount", "id"], ascending=[True, False, True])
            top = top.groupby("cust").head(3)
            return [[len(frame), running.sum(), top.amount.sum()]]
        if family == "nested":
            items = pd.DataFrame(f["nested"]["items"].explode().tolist())
            items["total"] = items.qty * items.price
            out = items.groupby(items.sku % 50).agg(
                n=("sku", "size"), qty=("qty", "sum"), total=("total", "sum")
            )
            return out.reset_index().values.tolist()
        if family == "partitioned":
            frame = pd.read_parquet(self.data / "fact", filters=[("month", "in", [3, 4])])
            out = frame.groupby(frame.month.astype("int64")).amount.agg(["size", "sum"])
            return out.reset_index().values.tolist()
        if family == "upsert":
            merged = pd.concat([f["target"], f["delta"]]).drop_duplicates("id", keep="last")
            return [[len(merged), merged.id.sum(), merged.amount.sum()]]
        if family == "quality_profile":
            frame = f["fact"]
            return [
                [c, frame[c].isna().sum(), frame[c].nunique(), frame[c].min(), frame[c].max()]
                for c in ("id", "k", "cust", "ts", "amount", "qty", "month")
            ]
        if family == "stream_windows":
            state = None
            for path in sorted(self.data.glob("batch_*.parquet")):
                batch = pd.read_parquet(path)
                part = batch.groupby(batch.ts - batch.ts % 3600).amount.agg(["size", "sum"])
                state = part if state is None else state.add(part, fill_value=0)
            return state.reset_index().values.tolist()
        raw, customers = f["raw"], f["customers"]
        good = raw[(raw.amount >= 0) & raw.cust.isin(customers.cust)].drop_duplicates("id")
        return [[len(good), good.amount.sum(), len(raw) - len(good)]]

    def close(self) -> None:
        self.frames = {}


class DuckDB:
    def __init__(self, data: Path) -> None:
        import duckdb

        self.data = data
        self.con = duckdb.connect(config={"threads": 4, "memory_limit": "3GB"})

    def _reset(self) -> None:
        for name, kind in self.con.execute(
            "select table_name, table_type from information_schema.tables"
        ).fetchall():
            self.con.execute(
                f"drop {'view' if kind == 'VIEW' else 'table'} if exists {name} cascade"
            )

    def load(self, family: str) -> None:
        self._reset()
        for t in TABLES[family]:
            self.con.execute(f"create table {t} as from '{self.data / (t + '.parquet')}'")

    def process(self, family: str) -> list[Sequence[Any]]:
        run = self.con.execute
        if family == "partitioned":
            run(
                f"create view fact as from read_parquet('{self.data}/fact/*/*.parquet', "
                "hive_partitioning = true)"
            )
        if family == "upsert":
            run("create table serving (id bigint primary key, amount bigint)")
            run("insert into serving from target")
            run(UPSERT)
            return run(UPSERTED).fetchall()
        if family == "stream_windows":
            run(STATE)
            for path in sorted(self.data.glob("batch_*.parquet")):
                run(merge_batch(f"'{path}'"))
            return run("select * from state").fetchall()
        if family == "relational_ingest":
            for statement in CONSTRAINED:
                run(statement)
            run("insert into ref_customers select cust from customers")
            run(f"insert into orders {ACCEPTED_ROWS} on conflict do nothing")
            return run(INGESTED).fetchall()
        return run(query(family, "duckdb")).fetchall()

    def close(self) -> None:
        self.con.close()


class Spark:
    def __init__(self, data: Path) -> None:
        from pyspark.sql import SparkSession

        self.data = data
        self.session = (
            SparkSession.builder.master("local[4]")
            .appName("etl-engine-comparison")
            .config("spark.driver.memory", "3g")
            .config("spark.sql.shuffle.partitions", "8")
            .config("spark.ui.enabled", "false")
            .config("spark.ui.showConsoleProgress", "false")
            .getOrCreate()
        )
        self.session.sparkContext.setLogLevel("ERROR")

    def load(self, family: str) -> None:
        self.session.catalog.clearCache()
        for t in TABLES[family]:
            frame = self.session.read.parquet(str(self.data / f"{t}.parquet")).cache()
            frame.count()
            frame.createOrReplaceTempView(t)

    def process(self, family: str) -> list[Sequence[Any]]:
        spark = self.session
        rows = lambda sql: [tuple(r) for r in spark.sql(sql).collect()]  # noqa: E731
        if family == "partitioned":
            spark.read.parquet(str(self.data / "fact")).createOrReplaceTempView("fact")
        if family == "upsert":
            # no table format with merge here: keep the newest row of each key
            return rows(
                "select count(*), sum(id), sum(amount) from (select id, amount, row_number() over "
                "(partition by id order by v desc) as place from (select *, 0 as v from target "
                "union all select *, 1 as v from delta) u) t where place = 1"
            )
        if family == "stream_windows":
            state = None
            for path in sorted(self.data.glob("batch_*.parquet")):
                spark.read.parquet(str(path)).createOrReplaceTempView("batch")
                part = spark.sql(
                    f"select {WINDOW_OF} as w, count(*) as n, sum(amount) as total "
                    "from batch group by 1"
                )
                if state is not None:
                    part = state.union(part).groupBy("w").sum("n", "total").toDF("w", "n", "total")
                state = part.coalesce(1).localCheckpoint()
            return [tuple(r) for r in state.collect()]
        if family == "relational_ingest":
            return rows(
                "with orders as (select distinct * from (" + ACCEPTED_ROWS + ") a) "
                "select (select count(*) from orders), (select sum(amount) from orders), "
                "(select count(*) from raw) - (select count(*) from orders)"
            )
        return rows(query(family, "spark"))

    def close(self) -> None:
        self.session.stop()


class Postgres:
    def __init__(self, data: Path, dsn: str) -> None:
        import psycopg

        self.data = data
        self.con = psycopg.connect(dsn, autocommit=True)
        for setting in ("work_mem = '256MB'", "max_parallel_workers_per_gather = 3"):
            self.con.execute(f"set {setting}")
        self.con.execute("set client_min_messages = warning")

    def _reset(self) -> None:
        self.con.execute("drop schema if exists bench cascade")
        self.con.execute("create schema bench")
        self.con.execute("set search_path = bench")

    def copy(self, table: str, source: Any) -> None:
        """Create ``table`` from an Arrow table and fill it with COPY."""
        import pyarrow as pa
        import pyarrow.csv as csv

        columns, arrays = [], []
        for field in source.schema:
            column = source[field.name]
            if pa.types.is_list(field.type):
                kind = "jsonb"
                column = pa.array([json.dumps(v) for v in column.to_pylist()], pa.string())
            elif pa.types.is_integer(field.type) or pa.types.is_dictionary(field.type):
                kind, column = "bigint", column.cast(pa.int64())
            else:
                kind = "text"
            columns.append(f"{field.name} {kind}")
            arrays.append(column)
        self.con.execute(f"create table {table} ({', '.join(columns)})")
        buffer = io.BytesIO()
        csv.write_csv(
            pa.table(arrays, names=source.schema.names),
            buffer,
            csv.WriteOptions(include_header=False),
        )
        with self.con.cursor().copy(f"copy {table} from stdin with (format csv)") as copy:
            view = buffer.getbuffer()
            for start in range(0, len(view), 1 << 20):
                copy.write(view[start : start + (1 << 20)])

    def _read(self, name: str) -> Any:
        import pyarrow.parquet as pq

        return pq.read_table(self.data / name)

    def load(self, family: str) -> None:
        self._reset()
        for t in TABLES[family]:
            self.copy(t, self._read(f"{t}.parquet"))
        if TABLES[family]:
            self.con.execute("analyze")

    def process(self, family: str) -> list[Sequence[Any]]:
        def run(sql: str) -> Any:
            return self.con.execute(sql)

        if family == "partitioned":
            # every partition is loaded: this server prunes only tables partitioned by hand
            self.copy("fact", self._read("fact"))
            run("analyze")
        if family == "upsert":
            run("create table serving (id bigint primary key, amount bigint)")
            run("insert into serving select * from target")
            run(UPSERT)
            return run(UPSERTED).fetchall()
        if family == "stream_windows":
            run(STATE)
            for path in sorted(self.data.glob("batch_*.parquet")):
                run("drop table if exists batch")
                self.copy("batch", self._read(path.name))
                run(merge_batch("batch"))
            return run("select * from state").fetchall()
        if family == "relational_ingest":
            for statement in CONSTRAINED:
                run(statement)
            run("insert into ref_customers select cust from customers")
            run(f"insert into orders {ACCEPTED_ROWS} on conflict do nothing")
            return run(INGESTED).fetchall()
        return run(query(family, "postgres")).fetchall()

    def close(self) -> None:
        self.con.close()


class Arrangement(Postgres):
    """One pipeline to a serving table in PostgreSQL: where the transformation happens differs."""

    def __init__(self, data: Path, dsn: str, kind: str) -> None:
        super().__init__(data, dsn)
        self.kind = kind

    def load(self, family: str) -> None:
        self._reset()

    def process(self, family: str) -> list[Sequence[Any]]:
        import pyarrow as pa

        run = self.con.execute
        raw, customers = self.data / "raw.parquet", self.data / "customers.parquet"
        if self.kind == "etl":  # transform outside, load the finished result
            import pandas as pd

            orders, names = pd.read_parquet(raw), pd.read_parquet(customers)
            orders = orders[(orders.amount >= 0) & orders.cust.isin(names.cust)]
            joined = orders.drop_duplicates("id").merge(names, on="cust")
            result = joined.groupby("tier").amount.agg(["size", "sum"]).reset_index()
            result.columns = ["tier", "orders", "amount"]
            self.copy("serving", pa.Table.from_pandas(result, preserve_index=False))
        else:
            self.copy("customers", self._read("customers.parquet"))
            if self.kind == "elt":  # load as delivered, transform in the target
                self.copy("raw", self._read("raw.parquet"))
                run("analyze")
                source = f"(select distinct * from ({ACCEPTED_ROWS}) a)"
            else:  # hybrid: validate and deduplicate outside, join and aggregate in the target
                import duckdb

                con = duckdb.connect(config={"threads": 4, "memory_limit": "2GB"})
                clean = con.execute(
                    f"select distinct * from '{raw}' where amount >= 0 "
                    f"and cust in (select cust from '{customers}')"
                ).to_arrow_table()
                con.close()
                self.copy("clean", clean)
                run("analyze")
                source = "clean"
            run(
                "create table serving as select c.tier as tier, count(*) as orders, "
                f"sum(o.amount) as amount from {source} o join customers c using (cust) group by 1"
            )
        return run("select * from serving").fetchall()


def engine(name: str, data: Path, dsn: str | None) -> Any:
    if name == "pandas":
        return Pandas(data)
    if name == "duckdb":
        return DuckDB(data)
    if name == "spark":
        return Spark(data)
    if not dsn:
        raise ValueError(f"{name} needs a PostgreSQL DSN")
    return Postgres(data, dsn) if name == "postgres" else Arrangement(data, dsn, name)
