"""Operational fault scenarios with an independent ground-truth manifest (#175).

``generate`` builds a reproducible synthetic operational history from a seed: background runs that
succeed and a set of bounded faults, each of a kind in ``KINDS``. It writes two separate trees
under ``out``:

* ``telemetry/events.jsonl``: what a detector or a diagnostic may read. One JSON event per line in
  the platform's event schema (``run.started``, ``run.failed``, ``stage.failed`` ...), with
  nanosecond timestamps. It carries no scenario identifier, no fault kind and none of the
  ground-truth vocabulary (``obs_redaction``): a fault shows only through its events.
* ``ground_truth/incident_manifest.json``: one record per injected incident (scenario id, kind,
  component, the runs it affected, its time window, the expected number of incidents) and the
  digest of the telemetry it belongs to. Only ``evaluation_labels`` reads it; ``detector_view``
  never does.

An incident is the injected fault, not a log line: a retry storm of many failed attempts, or an
outage that fails several runs, is one incident in the manifest, and a fault that causes a
downstream failure records that run as affected by the same incident, not as a second one. No
natural incident is invented and log severity is not ground truth. Seeded synthetic data only; the
module reads no benchmark view and sits outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import elt_duckdb
import numpy as np
import obs_redaction

SCHEMA_VERSION = 1
SCENARIO_ID = re.compile(r"s\d{3}")
SECOND = 1_000_000_000
KINDS = (
    "failure",
    "timeout",
    "retry_storm",
    "delay",
    "unavailability",
    "resource_pressure",
    "dependency_failure",
)
COMPONENTS = ("ingest", "transform", "load", "validate")
MANIFEST_FIELDS = (
    "scenario_id",
    "kind",
    "component",
    "runs",
    "start_ns",
    "end_ns",
    "incidents",
)


def _event(ts: int, event: str, run: str, **fields: Any) -> dict[str, Any]:
    return {"timestamp": ts, "schema_version": 1, "event": event, "dag_run_id": run, **fields}


def _success(ts: int, run: str, seconds: float) -> list[dict[str, Any]]:
    seconds = round(seconds, 3)  # the event time and the reported duration agree
    return [
        _event(ts, "run.started", run),
        _event(ts + int(seconds * SECOND), "run.completed", run, duration_s=seconds),
    ]


def _failed(ts: int, run: str, component: str, cls: str, transient: bool, **extra: Any) -> list:
    return [
        _event(ts, "run.started", run),
        _event(
            ts + 2 * SECOND,
            "stage.failed",
            run,
            stage=component,
            failure_class=cls,
            transient=transient,
            **extra,
        ),
        _event(ts + 3 * SECOND, "run.failed", run, failure_class=cls, transient=transient),
    ]


def _scenario(kind: str, ts: int, index: int, component: str, rng: Any) -> tuple[list, list[str]]:
    """Events of one incident starting at ``ts`` and the runs it affected."""
    run = f"r{index:03d}"
    if kind == "failure":
        return _failed(ts, run, component, "processing", False), [run]
    if kind == "timeout":
        events = _failed(ts, run, component, "infrastructure", True, delay_s=30.0)
        return events + _success(ts + 40 * SECOND, run, 4.0)[1:], [run]
    if kind == "retry_storm":
        events: list[dict[str, Any]] = []
        for attempt in range(int(rng.integers(4, 8))):
            events += _failed(ts + attempt * 10 * SECOND, run, component, "infrastructure", True)
        return events, [run]
    if kind == "delay":
        return _success(ts, run, float(rng.uniform(300, 500))), [run]
    if kind == "unavailability":
        runs = [f"{run}-{i}" for i in range(int(rng.integers(2, 5)))]
        events = []
        for i, name in enumerate(runs):
            events += _failed(ts + i * 5 * SECOND, name, component, "infrastructure", True)
        return events, runs
    if kind == "resource_pressure":
        events = _failed(ts, run, component, "infrastructure", True, delay_s=60.0)
        return events, [run]
    up, down = f"{run}-up", f"{run}-down"
    events = _failed(ts, up, component, "infrastructure", False)
    events += _failed(ts + 6 * SECOND, down, "load", "processing", False, upstream=up)
    return events, [up, down]


def generate(seed: int, kinds: Sequence[str], out: Path, background: int = 12) -> dict[str, Any]:
    """Write the telemetry and the manifest under ``out`` (replaced whole); return the manifest."""
    unknown = [k for k in kinds if k not in KINDS]
    if unknown:
        raise ValueError(f"unknown fault kind: {unknown}")
    out = elt_duckdb.check_output_dir(Path(out))
    rng = np.random.default_rng(seed)
    events: list[dict[str, Any]] = []
    for i in range(background):
        events += _success(i * 600 * SECOND, f"ok{i:03d}", float(rng.uniform(3, 6)))
    incidents = []
    for index, kind in enumerate(kinds):
        component = COMPONENTS[int(rng.integers(len(COMPONENTS)))]
        ts = (background + 2 + index * 3) * 600 * SECOND
        scenario, runs = _scenario(kind, ts, index, component, rng)
        events += scenario
        stamps = [e["timestamp"] for e in scenario]
        incidents.append(
            {
                "scenario_id": f"s{index:03d}",
                "kind": kind,
                "component": component,
                "runs": runs,
                "start_ns": min(stamps),
                "end_ns": max(stamps),
                "incidents": 1,
            }
        )
    events.sort(key=lambda e: (e["timestamp"], e["event"], e["dag_run_id"]))
    lines = "".join(json.dumps(e, sort_keys=True) + "\n" for e in events)
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "seed": seed,
        "telemetry_sha256": hashlib.sha256(lines.encode()).hexdigest(),
        "incidents": incidents,
    }
    work = out.with_name(out.name + ".partial")
    _write(work, lines, manifest)
    _replace(work, out)
    return manifest


def _write(work: Path, lines: str, manifest: dict[str, Any]) -> None:
    import shutil

    shutil.rmtree(work, ignore_errors=True)
    (work / "telemetry").mkdir(parents=True)
    (work / "ground_truth").mkdir()
    (work / "telemetry" / "events.jsonl").write_text(lines)
    (work / "ground_truth" / "incident_manifest.json").write_text(
        json.dumps(manifest, indent=1, sort_keys=True) + "\n"
    )


def _replace(work: Path, out: Path) -> None:
    import shutil

    shutil.rmtree(out, ignore_errors=True)
    work.rename(out)


def detector_view(directory: Path) -> list[dict[str, Any]]:
    """The events a detector may read; it never opens the ground-truth tree."""
    path = Path(directory) / "telemetry" / "events.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()]


def verify_catalog(directory: Path) -> list[str]:
    """Problems with a catalog directory (digest, schema) without returning any label."""
    base = Path(directory)
    manifest = json.loads((base / "ground_truth" / "incident_manifest.json").read_text())
    problems = []
    digest = hashlib.sha256((base / "telemetry" / "events.jsonl").read_bytes()).hexdigest()
    if digest != manifest["telemetry_sha256"]:
        problems.append("the manifest does not describe this telemetry (digest differs)")
    return problems + [f"invalid manifest: {p}" for p in validate_manifest(manifest)]


def evaluation_labels(directory: Path) -> dict[str, Any]:
    """The manifest, for evaluation only; refused when it does not match its telemetry."""
    problems = verify_catalog(directory)
    if problems:
        raise ValueError("; ".join(problems))
    path = Path(directory) / "ground_truth" / "incident_manifest.json"
    return json.loads(path.read_text())


def validate_manifest(manifest: dict[str, Any]) -> list[str]:
    """Schema problems of a manifest; none means valid."""
    problems = []
    if manifest.get("schema_version") != SCHEMA_VERSION:
        problems.append("schema_version")
    seen = set()
    for record in manifest.get("incidents", []):
        sid = record.get("scenario_id", "?")
        if set(record) != set(MANIFEST_FIELDS):
            problems.append(f"{sid}: fields differ from the schema")
            continue
        if sid in seen:
            problems.append(f"{sid}: duplicate scenario id")
        seen.add(sid)
        if record["kind"] not in KINDS:
            problems.append(f"{sid}: unknown kind")
        if not record["runs"]:
            problems.append(f"{sid}: no affected run")
        if record["end_ns"] < record["start_ns"]:
            problems.append(f"{sid}: window ends before it starts")
        if record["incidents"] != 1:
            problems.append(f"{sid}: a scenario is one incident")
    return problems


def audit_telemetry(events: Sequence[dict[str, Any]]) -> list[str]:
    """Ground-truth vocabulary, scenario ids or fault kinds found in the detector's events."""
    findings = []
    for event in events:
        findings += obs_redaction.audit({k: v for k, v in event.items() if k != "timestamp"})
        findings += [
            f"{name}: names a fault kind or scenario"
            for name, value in event.items()
            if isinstance(value, str) and (value in KINDS or SCENARIO_ID.fullmatch(value))
        ]
    return findings
