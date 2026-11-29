"""Archive telemetry from the observability backends for analysis without live services (#169).

``archive`` runs a list of ``Source`` entries, each a query against Loki, Tempo or Prometheus (or
any callable that returns records), and writes one JSON-lines file per source plus
``manifest.json``. The manifest records, per source: the backend and its query, the window asked
for, the archive time, the schema (field names), the time range of the events it holds, the
sampling (the limit of the query and whether it was reached), the drops, the versions, the SHA-256
and the row count, the retention note and the access used. ``verify`` recomputes digests and
counts and checks the schema without any service; ``load`` reads a source back.

The archive is read-only with respect to the backends: it uses their query APIs and never scrapes
a dashboard, and no credential is stored. Ground truth never enters it: a record whose field names
or text values name a ground-truth concept (``obs_redaction.audit`` vocabulary) is dropped and
counted in ``drops``, and secrets are scrubbed before writing. A query that fails is an
``InfrastructureFailure`` and nothing is written for it; a partial archive is never presented as
complete (``truncated`` says that the limit was reached). Synthetic and operational data only; no
benchmark view. The module sits outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

import hashlib
import json
import shutil
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import elt_duckdb
import obs_failures
import obs_redaction

RETENTION = "kept with the repository evidence; the backends keep 2 to 48 hours (compose profile)"
ACCESS = "read-only query API of the backend on the loopback interface, no credential"
SCHEMA_VERSION = 1


@dataclass(frozen=True)
class Source:
    """One archived query: ``fetch`` returns the records and whether the limit was reached."""

    name: str
    backend: str
    query: str
    fetch: Callable[[], tuple[list[dict[str, Any]], bool]]
    limit: int = 0
    event_time: str = "timestamp"
    versions: dict[str, str] = field(default_factory=dict)


def _get(url: str, timeout: float = 15.0) -> Any:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return json.load(response)
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise obs_failures.InfrastructureFailure(
            f"telemetry backend unreachable: {type(error).__name__}", transient=True
        ) from error


def loki(base: str, query: str, start_ns: int, end_ns: int, limit: int = 1000) -> Source:
    """Log lines of a LogQL query in a window, oldest first."""

    def fetch() -> tuple[list[dict[str, Any]], bool]:
        url = f"{base}/loki/api/v1/query_range?" + urllib.parse.urlencode(
            {
                "query": query,
                "start": start_ns,
                "end": end_ns,
                "limit": limit,
                "direction": "forward",
            }
        )
        records = []
        for stream in _get(url).get("data", {}).get("result", []):
            for stamp, line in stream["values"]:
                records.append({"timestamp": int(stamp), "stream": stream["stream"], "line": line})
        records.sort(key=lambda r: r["timestamp"])
        return records, len(records) >= limit

    return Source("loki", "loki", query, fetch, limit, "timestamp")


def tempo(base: str, trace_ids: Sequence[str]) -> Source:
    """The spans of named traces (found by identifier, never by dashboard)."""

    def fetch() -> tuple[list[dict[str, Any]], bool]:
        records = []
        for trace in trace_ids:
            for batch in _get(f"{base}/api/traces/{trace}").get("batches", []):
                for scope in batch.get("scopeSpans", []):
                    for span in scope.get("spans", []):
                        records.append(
                            {
                                "timestamp": int(span["startTimeUnixNano"]),
                                "trace_id": trace,
                                "span_id": span["spanId"],
                                "parent_span_id": span.get("parentSpanId", ""),
                                "name": span["name"],
                                "end": int(span["endTimeUnixNano"]),
                                "status": span.get("status", {}).get("code", 0),
                            }
                        )
        records.sort(key=lambda r: (r["timestamp"], r["span_id"]))
        return records, False

    return Source("tempo", "tempo", f"traces {', '.join(trace_ids)}", fetch, 0, "timestamp")


def prometheus(base: str, query: str, start: float, end: float, step: float) -> Source:
    """The samples of a PromQL range query."""

    def fetch() -> tuple[list[dict[str, Any]], bool]:
        url = f"{base}/api/v1/query_range?" + urllib.parse.urlencode(
            {"query": query, "start": start, "end": end, "step": step}
        )
        records = []
        for series in _get(url).get("data", {}).get("result", []):
            for stamp, value in series["values"]:
                records.append(
                    {"timestamp": float(stamp), "metric": series["metric"], "value": float(value)}
                )
        records.sort(key=lambda r: (r["timestamp"], json.dumps(r["metric"], sort_keys=True)))
        return records, False

    return Source("prometheus", "prometheus", query, fetch, 0, "timestamp")


def _clean(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int]:
    """Records free of ground-truth vocabulary, secrets scrubbed, and the number dropped."""
    kept, dropped = [], 0
    for record in records:
        flat = {k: v for k, v in record.items() if isinstance(v, str)}
        flat.update({f"stream.{k}": v for k, v in (record.get("stream") or {}).items()})
        flat.update({f"metric.{k}": v for k, v in (record.get("metric") or {}).items()})
        if obs_redaction.GROUND_TRUTH.search(json.dumps(record)) or any(
            obs_redaction.GROUND_TRUTH_NAME.search(name.split(".")[-1]) for name in flat
        ):
            dropped += 1
            continue
        kept.append(json.loads(obs_redaction.scrub(json.dumps(record))))
    return kept, dropped


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def archive(
    sources: Sequence[Source], out: Path, window: tuple[float, float], now: datetime | None = None
) -> dict:
    """Write every source and the manifest under ``out`` (replaced whole); return the manifest."""
    out = elt_duckdb.check_output_dir(Path(out))
    taken = (now or datetime.now(UTC)).isoformat()
    work = out.with_name(out.name + ".partial")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    try:
        entries = {}
        for source in sources:
            records, reached = source.fetch()
            kept, dropped = _clean(records)
            path = work / f"{source.name}.jsonl"
            path.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in kept))
            stamps = [r[source.event_time] for r in kept]
            entries[source.name] = {
                "backend": source.backend,
                "query": source.query,
                "window": {"start": window[0], "end": window[1]},
                "archived_at": taken,
                "schema": sorted({key for r in kept for key in r}),
                "event_time": {
                    "field": source.event_time,
                    "min": min(stamps) if stamps else None,
                    "max": max(stamps) if stamps else None,
                },
                "sampling": {"limit": source.limit or None, "truncated": reached},
                "drops": dropped,
                "versions": source.versions,
                "rows": len(kept),
                "sha256": _digest(path),
                "retention": RETENTION,
                "access": ACCESS,
            }
        manifest = {"schema_version": SCHEMA_VERSION, "sources": entries}
        (work / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
        shutil.rmtree(out, ignore_errors=True)
        work.rename(out)
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)
        raise
    return manifest


def verify(directory: Path) -> list[str]:
    """Problems found by recomputing digests, counts and schemas; none means verified."""
    directory = Path(directory)
    manifest = json.loads((directory / "manifest.json").read_text())
    problems = []
    for name, entry in manifest["sources"].items():
        path = directory / f"{name}.jsonl"
        if not path.is_file():
            problems.append(f"{name}: file missing")
            continue
        if _digest(path) != entry["sha256"]:
            problems.append(f"{name}: digest differs")
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        if len(rows) != entry["rows"]:
            problems.append(f"{name}: {len(rows)} rows, manifest says {entry['rows']}")
        if sorted({key for r in rows for key in r}) != entry["schema"]:
            problems.append(f"{name}: schema differs from the manifest")
    return problems


def load(directory: Path, name: str) -> list[dict[str, Any]]:
    """The records of one archived source, read from the file only."""
    return [
        json.loads(line) for line in (Path(directory) / f"{name}.jsonl").read_text().splitlines()
    ]
