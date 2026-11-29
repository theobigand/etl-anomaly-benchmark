"""Operational data models over archived telemetry, queryable without live services (#170).

``ingest`` loads a telemetry archive (``telemetry_archive``, #169) into a DuckDB file. The base
tables hold one row per distinct observation and are keyed so that ingesting the same archive twice
changes nothing; ``workflow_run`` and ``task_attempt`` are views over them, so a count cannot be
inflated by a join. Grains, keys and timestamps: ``docs/roadmap/OPERATIONAL_MODELS.md``.

* ``log_event``: one distinct log event, ``event_id`` = digest of its timestamp and line.
* ``span``: one traced operation, ``(trace_id, span_id)``.
* ``metric_observation``: one sample of one series, ``(series_key, ts_ns)``.
* ``workflow_run``: one run, keyed by ``run_key`` = the orchestrator run id when known, else the
  pipeline run id. A run without either is not attributed to a run and is counted as such.
* ``task_attempt``: one ``run.started`` and what followed it, ``(run_key, attempt_no)``; an attempt
  with no terminal event has outcome ``unknown``, never a success.

A correlation identifier that is absent stays NULL and one that is ambiguous is reported as such
(``trace_link`` is ``none``, ``unique`` or ``ambiguous``); nothing is inferred. A counter is
aggregated by ``counter_increase`` (sum of increases, a drop is a reset), and a series with fewer
than two samples has no increase: absent telemetry is not a measured zero. The module reads no
benchmark view and sits outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from decimal import Decimal
from pathlib import Path
from typing import Any

import telemetry_archive as ta

SCHEMA_VERSION = 1
DDL = (
    "create table if not exists source_archive (source varchar, sha256 varchar, rows integer, "
    "archived_at varchar, primary key (source, sha256))",
    "create table if not exists log_event (event_id varchar primary key, ts_ns bigint, "
    "pipeline_run_id varchar, dag_run_id varchar, trace_id varchar, event varchar, level varchar, "
    "stage varchar, attempt integer, failure_class varchar, transient boolean, "
    "final_status varchar, source_sha256 varchar)",
    "create table if not exists span (trace_id varchar, span_id varchar, parent_span_id varchar, "
    "name varchar, start_ns bigint, end_ns bigint, status integer, source_sha256 varchar, "
    "primary key (trace_id, span_id))",
    "create table if not exists metric_observation (series_key varchar, metric varchar, "
    "ts_ns bigint, value double, source_sha256 varchar, primary key (series_key, ts_ns))",
    "create or replace view run_event as select *, "
    "coalesce(dag_run_id, pipeline_run_id) as run_key "
    "from log_event where event like 'run.%'",
    "create or replace view task_attempt as with started as ("
    "select run_key, ts_ns, row_number() over (partition by run_key order by ts_ns, event_id) "
    "as attempt_no, lead(ts_ns) over (partition by run_key order by ts_ns, event_id) as next_ts "
    "from run_event where event = 'run.started' and run_key is not null) "
    "select s.run_key, s.attempt_no, s.ts_ns as started_ns, t.ts_ns as ended_ns, "
    "coalesce(case t.event when 'run.completed' then 'completed' "
    "when 'run.failed' then 'failed' end, 'unknown') as outcome, t.failure_class, t.transient "
    "from started s left join lateral (select * from run_event e where e.run_key = s.run_key "
    "and e.event in ('run.completed', 'run.failed') and e.ts_ns >= s.ts_ns "
    "and (s.next_ts is null or e.ts_ns < s.next_ts) "
    "order by e.ts_ns, e.event_id limit 1) t on true",
    "create or replace view workflow_run as select run_key, count(*) as attempts, "
    "min(started_ns) as first_ns, max(coalesce(ended_ns, started_ns)) as last_ns, "
    "case when arg_max(outcome, attempt_no) = 'completed' then "
    "(case when count(*) > 1 then 'recovered' else 'completed' end) "
    "else arg_max(outcome, attempt_no) end as outcome from task_attempt group by run_key",
)


def connect(path: str | Path = ":memory:") -> Any:
    import duckdb

    con = duckdb.connect(str(path))
    for statement in DDL:
        con.execute(statement)
    return con


def series_key(metric: Mapping[str, str]) -> str:
    return json.dumps(dict(sorted(metric.items())), separators=(",", ":"))


def _event(row: dict[str, Any]) -> dict[str, Any] | None:
    try:
        body = json.loads(row["line"])
    except (ValueError, TypeError):
        return None
    if not isinstance(body, dict) or not isinstance(body.get("event"), str):
        return None
    return body


def _int(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _event_row(row: dict[str, Any], body: dict[str, Any], digest: str) -> tuple:
    event_id = hashlib.sha256(f"{row['timestamp']}|{row['line']}".encode()).hexdigest()[:32]
    return (
        event_id,
        row["timestamp"],
        body.get("pipeline_run_id"),
        body.get("dag_run_id"),
        body.get("trace_id"),
        body["event"],
        body.get("level"),
        body.get("stage"),
        _int(body.get("attempt")),
        body.get("failure_class"),
        body.get("transient") if isinstance(body.get("transient"), bool) else None,
        body.get("final_status"),
        digest,
    )


def ingest(con: Any, archive: str | Path) -> dict[str, int]:
    """Load a verified archive; rows already present are skipped. Returns the counts."""
    archive = Path(archive)
    problems = ta.verify(archive)
    if problems:
        raise ValueError(f"archive does not verify: {problems}")
    manifest = json.loads((archive / "manifest.json").read_text())
    report = {"read": 0, "added": 0, "unparsed": 0}
    for name, entry in manifest["sources"].items():
        digest = entry["sha256"]
        rows = ta.load(archive, name)
        before = _total(con)
        for row in rows:
            report["read"] += 1
            if name == "loki":
                body = _event(row)
                if body is None:
                    report["unparsed"] += 1
                    continue
                con.execute(
                    "insert into log_event values (?,?,?,?,?,?,?,?,?,?,?,?,?) "
                    "on conflict do nothing",
                    _event_row(row, body, digest),
                )
            elif name == "tempo":
                con.execute(
                    "insert into span values (?,?,?,?,?,?,?,?) on conflict do nothing",
                    (
                        row["trace_id"],
                        row["span_id"],
                        row["parent_span_id"] or None,
                        row["name"],
                        row["timestamp"],
                        row["end"],
                        row["status"],
                        digest,
                    ),
                )
            elif name == "prometheus":
                metric = row["metric"]
                con.execute(
                    "insert into metric_observation values (?,?,?,?,?) on conflict do nothing",
                    (
                        series_key(metric),
                        metric.get("__name__", ""),
                        int(Decimal(repr(row["timestamp"])) * 1_000_000_000),
                        row["value"],
                        digest,
                    ),
                )
        con.execute(
            "insert into source_archive values (?,?,?,?) on conflict do nothing",
            (name, digest, entry["rows"], entry["archived_at"]),
        )
        report["added"] += _total(con) - before
    return report


def _total(con: Any) -> int:
    return sum(
        con.execute(f"select count(*) from {t}").fetchone()[0]
        for t in ("log_event", "span", "metric_observation")
    )


def unattributed_events(con: Any) -> int:
    """Run events that carry neither an orchestrator nor a pipeline run id."""
    return con.execute("select count(*) from run_event where run_key is null").fetchone()[0]


def trace_links(con: Any) -> dict[str, str]:
    """Per run: ``unique`` for one trace id, ``ambiguous`` for several, ``none`` for no id."""
    rows = con.execute(
        "select run_key, count(distinct trace_id) from run_event where run_key is not null "
        "group by run_key"
    ).fetchall()
    return {k: "none" if n == 0 else "unique" if n == 1 else "ambiguous" for k, n in rows}


def counter_increase(con: Any, key: str) -> float | None:
    """Increase of a counter: the sum of rises, a drop being a reset; None below two samples."""
    values = [
        v
        for (v,) in con.execute(
            "select value from metric_observation where series_key = ? order by ts_ns", [key]
        ).fetchall()
    ]
    if len(values) < 2:
        return None
    total = 0.0
    for before, after in zip(values, values[1:], strict=False):
        total += after - before if after >= before else after
    return total
