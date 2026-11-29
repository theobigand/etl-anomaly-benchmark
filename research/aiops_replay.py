"""Replay archived synthetic telemetry through the AIOps pipeline and track the run (#184).

``replay`` reads a catalog directory (``incident_catalog``) with no live service. It feeds the
events in time order in steps (one per distinct failure time), and at each step groups the
failures known so far, so the timeline shows when each incident record first existed and how it
grew: a replay of inference, not a rerun of the generator. At the end it diagnoses every record
and writes ``replay.json`` (the telemetry digest, the configuration, the timeline and the
diagnoses, never the manifest) and, separately, ``evaluation.json`` (the comparison with the
manifest, produced only after the replay).

The run is tracked through ``mlflow_link.track`` as a ``synthetic`` run: artifacts are referenced
by digest, and when MLflow cannot be reached the replay still completes and the link row is stored
as untracked, so the demo needs no live service. Nothing here claims production effectiveness: the
data is the synthetic collection and the scope is the exploratory one of ``AIOPS_PROTOCOL.md``.
Outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import incident_catalog as ic
import incident_correlation as icr
import mlflow_link
import root_cause as rc


def _timeline(events: list[dict[str, Any]], gap_s: float) -> list[dict[str, Any]]:
    steps = sorted({e["timestamp"] for e in events if e["event"] in icr.FAILED})
    seen: dict[str, int] = {}
    timeline = []
    for step in steps:
        known = icr.group([e for e in events if e["timestamp"] <= step], gap_s)
        for record in known:
            seen.setdefault(record["incident_id"], step)
        timeline.append(
            {
                "at_ns": step,
                "incidents_known": len(known),
                "new": sorted(i for i, first in seen.items() if first == step),
            }
        )
    return timeline


def replay(
    catalog: Path,
    out: Path,
    client: mlflow_link.MlflowRest,
    table: mlflow_link.LinkTable,
    gap_s: float = 30.0,
) -> dict[str, Any]:
    """Replay ``catalog`` and write ``replay.json`` and ``evaluation.json`` under ``out``."""
    catalog, out = Path(catalog), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    problems = ic.verify_catalog(catalog)  # the digest only; no label is read yet
    if problems:
        raise ValueError("; ".join(problems))
    events = ic.detector_view(catalog)
    digest = hashlib.sha256((catalog / "telemetry" / "events.jsonl").read_bytes()).hexdigest()
    incidents = icr.group(events, gap_s)
    diagnoses = [rc.diagnose(i, events) for i in incidents]
    replay_record = {
        "telemetry_sha256": digest,
        "config": {"gap_s": gap_s, "min_score": rc.MIN_SCORE, "margin": rc.MARGIN},
        "timeline": _timeline(events, gap_s),
        "incidents": incidents,
        "diagnoses": diagnoses,
    }
    replay_path = out / "replay.json"
    replay_path.write_text(json.dumps(replay_record, indent=1, sort_keys=True) + "\n")
    manifest = ic.evaluation_labels(catalog)
    evaluation = {
        "telemetry_sha256": digest,
        "grouping": icr.score(incidents, manifest),
        "diagnosis": rc.evaluate(diagnoses, incidents, manifest),
    }
    evaluation_path = out / "evaluation.json"
    evaluation_path.write_text(json.dumps(evaluation, indent=1, sort_keys=True) + "\n")
    with mlflow_link.track(
        client,
        table,
        experiment="aiops-replay",
        run_name=f"replay-{digest[:8]}",
        kind="synthetic",
        params={"gap_s": str(gap_s), "telemetry_sha256": digest[:16]},
        metrics={
            "scenarios_total": float(evaluation["grouping"]["injected"]),
            "incidents_recorded": float(evaluation["grouping"]["predicted"]),
            "diagnosed": float(evaluation["diagnosis"]["diagnosed"]),
        },
        artifacts={"replay": replay_path, "evaluation": evaluation_path},
    ):
        pass
    return {"replay": replay_record, "evaluation": evaluation}
