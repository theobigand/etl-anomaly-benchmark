"""Ingest the project's own job records into DuckDB, idempotently and allow-listed (#466).

Sources are named explicitly, never discovered: job ledgers (``tools.jobs``), campaign attempt
logs, structured job events and seal status files, all below one ``root``. Only the fields below
are read into a row; commands, stderr text, free-text reasons and absolute paths are never stored.
Every row is ``project_operational`` evidence. A line that fits no known shape is counted in
``rejected``, so a denominator never silently shrinks. Ingesting the same files again changes
nothing; a line that changed under its key is an error, because the sources are append-only.

Usage: python research/telemetry_jobs.py --db FILE --root DIR SOURCE...
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

EVIDENCE = "project_operational"
_TOKEN = re.compile(r"[A-Za-z0-9_.:\-]{1,128}")
_EVENTS = re.compile(r"(run|stage|artifact|dependency|data)\.[a-z_]{1,40}")
STATUSES = (
    "ok",
    "completed",
    "failed",
    "over_budget",
    "deferred",
    "duplicate",
    "refused",
    "timeout",
)
_LEDGER = {"id", "status", "of", "attempt", "run_dir", "returncode", "peak_bytes"} | {
    "scratch_kept",
    "error",
    "reasons",
}
_CAMPAIGN = {"config", "digest", "returncode", "status", "stderr", "peak_scratch_bytes"} | {
    "scratch_kept"
}
#: exception names a stderr text is searched for, in this order
_ERRORS = (
    ("ProtocolError", "protocol_error"),
    ("MemoryError", "memory_error"),
    ("TypeError", "type_error"),
    ("ValueError", "value_error"),
    ("KeyError", "key_error"),
    ("OSError", "os_error"),
)
TABLES = {
    "job_attempt": (
        ("source", "line_no"),
        "source varchar, line_no integer, digest varchar, evidence_class varchar, "
        "kind varchar, batch varchar, job_id varchar, attempt integer, status varchar, "
        "returncode integer, failure_class varchar, peak_scratch_bytes bigint, study varchar, "
        "protocol varchar, detector varchar, category varchar, run_ref varchar",
    ),
    "job_event": (
        ("digest",),
        "source varchar, line_no integer, digest varchar, evidence_class varchar, "
        "ts timestamp, event varchar, batch varchar, job_id varchar, attempt integer, "
        "final_status varchar, failure_class varchar, returncode integer, duration_s double, "
        "trace_id varchar, run_ref varchar",
    ),
    "job_seal": (
        ("run_ref",),
        "source varchar, digest varchar, evidence_class varchar, run_ref varchar, status varchar",
    ),
    "job_rejected": (
        ("source", "line_no"),
        "source varchar, line_no integer, digest varchar, reason varchar",
    ),
}


class TelemetryError(Exception):
    pass


def _token(value: Any) -> str | None:
    """An identifier with no path separator, space or free text, else nothing."""
    return value if isinstance(value, str) and _TOKEN.fullmatch(value) else None


def _whole(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _number(value: Any) -> float | None:
    return float(value) if isinstance(value, int | float) and not isinstance(value, bool) else None


def _run_ref(value: Any, root: Path) -> str | None:
    """A run directory as a path below ``root``; anything outside it is not recorded."""
    if not isinstance(value, str) or not value:
        return None
    path = Path(value)
    path = (path if path.is_absolute() else root / path).resolve()
    return path.relative_to(root).as_posix() if path.is_relative_to(root) else None


def failure_class(status: str, returncode: int | None, stderr: str) -> str | None:
    """Why an attempt did not succeed, from a closed list."""
    if status in ("ok", "completed", "duplicate"):
        return None
    if status in ("deferred", "over_budget", "timeout"):
        return status
    if returncode is not None and returncode < 0:
        return "signal"
    for name, label in _ERRORS:
        if name in stderr:
            return label
    if returncode == 2 or status == "refused":
        return "refused"
    return "unclassified"


def _classify(record: dict[str, Any], root: Path) -> tuple[str, dict[str, Any]] | None:
    """The table and allow-listed columns for one JSON line, or None for an unknown shape."""
    keys = set(record)
    if "event" in keys and "pipeline_run_id" in keys:
        stamp = record.get("timestamp")
        if not _EVENTS.fullmatch(str(record["event"])) or not isinstance(stamp, str):
            return None
        return "job_event", {
            "ts": stamp.removesuffix("Z"),
            "event": record["event"],
            "batch": _token(record["pipeline_run_id"]),
            "job_id": _token(record.get("stage")),
            "attempt": _whole(record.get("attempt")),
            "final_status": _token(record.get("final_status")),
            "failure_class": _token(record.get("failure_class")),
            "returncode": _whole(record.get("returncode")),
            "duration_s": _number(record.get("duration_s")),
            "trace_id": _token(record.get("trace_id")),
            "run_ref": _run_ref(record.get("run_dir") or record.get("attempt_dir"), root),
        }
    status = record.get("status")
    if status not in STATUSES:
        return None
    ledger = "id" in keys and keys <= _LEDGER
    if not ledger and not ("digest" in keys and keys <= _CAMPAIGN):
        return None
    job = _token(record["id"] if ledger else record["digest"])
    if job is None:
        return None
    config = {} if ledger else record.get("config")
    config = config if isinstance(config, dict) else {}
    returncode = _whole(record.get("returncode"))
    stderr = record.get("stderr") or record.get("error") or ""
    return "job_attempt", {
        "kind": "ledger" if ledger else "campaign",
        "job_id": job,
        "attempt": _whole(record.get("attempt")),
        "status": status,
        "returncode": returncode,
        "failure_class": failure_class(status, returncode, str(stderr)),
        "peak_scratch_bytes": _whole(record.get("peak_bytes", record.get("peak_scratch_bytes"))),
        **{name: _token(config.get(name)) for name in ("study", "protocol", "detector")},
        "category": _token(config.get("category")),
        "run_ref": _run_ref(record.get("run_dir"), root),
    }


def _digest(*parts: str) -> str:
    return hashlib.sha256("\0".join(parts).encode()).hexdigest()


def rows_of(path: Path, root: Path) -> Iterator[tuple[str, dict[str, Any]]]:
    """``(table, row)`` for every line of one source; ``path`` must lie below ``root``."""
    root = root.resolve()
    path = path.resolve()
    if not path.is_relative_to(root):
        raise TelemetryError(f"source outside the root: {path.name}")
    source = path.relative_to(root).as_posix()
    base = {"source": source, "evidence_class": EVIDENCE}
    text = path.read_text(errors="replace")
    if path.name == "STATUS.json":
        status = json.loads(text).get("status")
        if status not in ("ok", "failed"):
            raise TelemetryError(f"unknown seal status in {source}")
        ref = path.parent.relative_to(root).as_posix()
        yield "job_seal", {**base, "digest": _digest(ref, status), "run_ref": ref, "status": status}
        return
    batch = path.stem if path.stem != "attempts" else path.parent.name
    attempts: dict[str, int] = {}
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            record = None
        found = _classify(record, root) if isinstance(record, dict) else None
        if found is None:
            reason = "not_json" if record is None else "unknown_shape"
            rejected = {"source": source, "line_no": number, "digest": _digest(line)}
            yield "job_rejected", {**rejected, "reason": reason}
            continue
        table, row = found
        row = {**base, "line_no": number, "digest": _digest(source, line), **row}
        if table == "job_attempt":
            if row["kind"] == "campaign":
                row["batch"] = path.parent.name
                attempts[row["job_id"]] = row["attempt"] = attempts.get(row["job_id"], 0) + 1
            else:
                row["batch"] = batch
        yield table, row


def ingest(con: Any, sources: Sequence[Path], root: Path) -> dict[str, int]:
    """Insert what is new from ``sources`` into the telemetry tables; return rows added."""
    added = {}
    for table, (key, columns) in TABLES.items():
        con.execute(
            f"create table if not exists {table} ({columns}, primary key ({','.join(key)}))"
        )
        added[table] = 0
    for path in sources:
        for table, row in rows_of(path, root):
            key = TABLES[table][0]
            where = " and ".join(f"{name} = ?" for name in key)
            old = con.execute(
                f"select digest from {table} where {where}", [row[name] for name in key]
            ).fetchone()
            if old is not None:
                if old[0] != row["digest"]:
                    raise TelemetryError(f"{row['source']}: a line already ingested has changed")
                continue
            names = ",".join(row)
            marks = ",".join("?" * len(row))
            con.execute(f"insert into {table} ({names}) values ({marks})", list(row.values()))
            added[table] += 1
    return added


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("sources", type=Path, nargs="+")
    args = parser.parse_args(argv)
    import duckdb

    con = duckdb.connect(str(args.db))
    try:
        print(json.dumps(ingest(con, args.sources, args.root), sort_keys=True))
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
