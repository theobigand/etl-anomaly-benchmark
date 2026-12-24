"""Evaluate detection, correlation, diagnosis and prediction, and write the console records.

``analyse`` runs every method on simulated periods (``incident_world``) and writes one record per
alert of the serving detector. ``from_logs`` diagnoses the failures of real pipeline runs from
their structured logs. A diagnosis is a ranked candidate from correlated observations, never a
verified cause. Nothing here runs an action, and no result is pooled with another evidence class.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

import incident_abstain as abstain
import incident_correlation as corr
import incident_detect as idt
import incident_rca as rca
import incident_world as iw
import model_lifecycle as ml
import operational_features as of
import root_cause

PROVENANCE = "automatic diagnosis from correlated observations, not a verified cause"
DIAGNOSIS_VERSION = "dependency-graph signatures 1, abstention rule 2"
EPOCH_NS = 1_760_000_000 * 10**9
RUN_NS = 60 * 10**9
#: what a person can check first, by the component the diagnosis names; nothing here runs
STEPS = {
    "host": "Compare processor and memory use with the previous period; find what shares the host.",
    "source": "Check the producer: its error log, delivery rate and the rejected or repeated rows.",
    "broker": "Check the broker's health and error log before touching the consumers.",
    "processor": (
        "Read the processor's error log and how often it restarted; compare its batch duration."
    ),
    "warehouse": "Look for a blocking statement and lock waits before retrying the load.",
    "marts": "Run the data checks on the latest load.",
}
ABSTAIN_ADVICE = "Evidence is insufficient: investigate the signals by hand."
#: the causes research/root_cause.py names for job and pipeline failures
LIVE_ADVICE = {
    "dependency_failure": "Fix the upstream run it names before rerunning this one.",
    "retry_storm": "Find the first failed attempt; do not add retries before it is understood.",
    "unavailability": "Check the shared service used by the failing stage.",
    "timeout": "Compare the stage duration with its timeout; the run has since recovered.",
    "resource_pressure": "Compare memory use with the limit of the previous successful run.",
    "failure": "Read the first error log line of the failed stage and its trace.",
    "data_quality_check": "Read the rows the named check refused before reloading.",
}


def record(
    period: iw.Period,
    alert: tuple[int, int],
    others: Sequence[tuple[int, int]],
    model: Mapping[str, Any],
    ref: Mapping[str, Any],
    status_of_model: str,
) -> dict[str, Any]:
    """One console record for one alert, from what was observed up to ``rca.WAIT`` runs after it."""
    first, last = alert
    seen = rca.evidence(period.observed, ref, first, abstain.ADOPTED["persist"])
    answer = abstain.answer(seen, abstain.ADOPTED, abstain.WEIGHTS)
    kind = rca.type_rules(seen)
    lead = answer["order"][0] if answer["order"] else None
    named = answer["named"]
    for_it, against = [], []
    if lead:
        own, follow = rca.SIGNATURES[lead]
        for signal, direction in (own | follow).items():
            moved = seen["moved"].get(signal)
            if moved and (not direction or moved == direction):
                for_it.append(f"{signal} {'up' if moved > 0 else 'down'}")
            elif signal in own:
                against.append(f"{signal} unchanged")
        unexplained = [s for s in seen["moved"] if s not in own | follow]
        against += [f"{s} moved but is not explained" for s in unexplained]
    edges = sorted(rca._spread(seen, lead)[1]) if lead else []
    scores = [answer["scores"][c] for c in answer["order"][:2]]
    return {
        "event": "incident.diagnosed",
        "level": "warning",
        "incident_id": f"{period.pid}-{first:03d}",
        "pipeline_run_id": f"{period.pid}-{first:03d}",
        "observed_ns": EPOCH_NS + first * RUN_NS,
        "component": lead if named else "undetermined",
        "status": "diagnosed" if named else "insufficient_evidence",
        "leading_cause": kind["order"][0] if named and kind["order"] else "undetermined",
        "candidates": " ".join(f"{c}={answer['scores'][c]:.2f}" for c in answer["order"][:3]),
        "confidence_margin": round(scores[0] - (scores[1] if len(scores) > 1 else 0.0), 2)
        if scores
        else 0.0,
        "abstention_reason": answer["reason"],
        "also_suspected": answer["order"][1] if named and len(answer["order"]) > 1 else "",
        "evidence": "; ".join(for_it) or "; ".join(sorted(seen["moved"])),
        "contradicting": "; ".join(against),
        "missing_telemetry": " ".join(seen["blind"]),
        "propagation": " ".join(f"{a}>{b}" for a, b in edges) if named else "",
        "interacting": " ".join(
            f"{period.pid}-{a:03d}"
            for a, b in others
            if (a, b) != alert and a <= last + rca.WAIT and b >= first - rca.WAIT
        ),
        "recovery": "recovered" if last < iw.RUNS - 3 else "not recovered",
        "advice": STEPS[lead] if named else ABSTAIN_ADVICE,
        "model_version": model["version"],
        "model_status": status_of_model,
        "diagnosis_version": DIAGNOSIS_VERSION,
        "provenance": PROVENANCE,
    }


def console_lines(
    periods: Sequence[iw.Period], model: Mapping[str, Any], ref: Mapping[str, Any], status: str
) -> list[dict[str, Any]]:
    lines = []
    for period in periods:
        raised = idt.alerts(idt.score(model, period.observed) > model["threshold"])
        lines += [record(period, a, raised, model, ref, status) for a in raised]
    return sorted(lines, key=lambda r: (r["observed_ns"], r["incident_id"]))


def log_events(paths: Sequence[Path]) -> list[dict[str, Any]]:
    """The pipeline's JSON log lines as correlation events: nanosecond time and a run identifier."""
    events = []
    for path in paths:
        for line in path.read_text().splitlines():
            try:
                event = json.loads(line)
                at = datetime.fromisoformat(event["timestamp"])
                run = of.run_key(event)
                name = event["event"]
            except (ValueError, TypeError, KeyError):
                continue  # not a structured event line
            if run and name != "incident.diagnosed":
                events.append({**event, "timestamp": int(at.timestamp() * 1e9), "dag_run_id": run})
    return sorted(events, key=lambda e: (e["timestamp"], e["event"]))


def from_logs(paths: Sequence[Path]) -> list[dict[str, Any]]:
    """Console records for the failures of real pipeline runs, with their trace to open."""
    events = log_events(paths)
    lines = []
    for incident in corr.group(events):
        diagnosis = root_cause.diagnose(incident, events)
        lead = diagnosis["candidates"][0]["cause"]
        named = diagnosis["status"] == "diagnosed"
        status = diagnosis["status"]
        if not named and incident["failure_class"] == ["data_quality"]:
            # a check refused the data: that is what the log states, not an inference
            lead, named, status = "data_quality_check", True, "diagnosed"
        mine = [e for e in events if e["dag_run_id"] in incident["runs"]]
        traces = [e["trace_id"] for e in mine if e.get("trace_id") and e["event"] in corr.FAILED]
        checks = sorted({e["event"] for e in mine if e["event"].startswith("data.")})
        lines.append(
            {
                "event": "incident.diagnosed",
                "level": "warning",
                "incident_id": incident["incident_id"],
                "pipeline_run_id": mine[0].get("pipeline_run_id") or incident["runs"][0],
                "trace_id": traces[0] if traces else "",
                "observed_ns": incident["first_ns"],
                "component": diagnosis["component"] or "unknown",
                "status": status,
                "leading_cause": lead if named else "undetermined",
                "candidates": " ".join(
                    f"{c['cause']}={c['score']}" for c in diagnosis["candidates"][:3] if c["score"]
                ),
                "evidence": " ".join(
                    sorted({e["event"] for e in mine if e["event"] in corr.FAILED})
                ),
                "data_checks": " ".join(checks),
                "recovery": "recovered" if incident["recovered"] else "not recovered",
                "advice": LIVE_ADVICE[lead] if named else ABSTAIN_ADVICE,
                "model_version": "rules of research/root_cause.py",
                "provenance": PROVENANCE,
            }
        )
    return lines


def model_status(out: Path, version: str) -> str:
    """Qualified only when the lifecycle run next to the registry says so of this version."""
    path = out / "lifecycle.json"
    serving = json.loads(path.read_text())["serving"] if path.is_file() else {}
    if serving.get("version") == version and serving.get("qualified"):
        return "qualified"
    return "advisory: a person confirms each alert"


def analyse(
    out: Path, seed: int = 2026, transfer: bool = False, scale: float = 1.0
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """``transfer`` adds the families no method was developed on; run it once, on frozen code."""
    base = seed * 1000
    train = iw.generate("development", base + 1, round(200 * scale))
    validation = iw.generate("development", base + 2, round(200 * scale))
    pools = {"test": iw.generate("development", base + 3, round(300 * scale))}
    if transfer:
        pools["transfer"] = iw.generate("transfer", base + 4, round(200 * scale))
    detection, models = idt.study(train, validation, pools)
    ref = idt.reference(train)
    registry = ml.Registry(out / "registry")
    model, source = registry.serving(ml.train("rules", train, validation))
    report = {
        "evidence_class": "simulated operational scenario",
        "seed": seed,
        "serving": {"version": model["version"], "kind": model["kind"], "source": source},
        "detection": detection,
        "correlation": {k: idt.correlation(v, ref) for k, v in pools.items()},
        "diagnosis": {k: rca.diagnosis(train, v, model, ref) for k, v in pools.items()},
        "prediction": {k: rca.prediction(train, validation, v, ref) for k, v in pools.items()},
    }
    return report, console_lines(pools["test"], model, ref, model_status(out, model["version"]))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--from-logs", type=Path, nargs="+", help="diagnose these pipeline logs")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--transfer", action="store_true", help="also the unseen families")
    parser.add_argument("--log", type=Path, help="also append the console records to this log file")
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    if args.from_logs:
        report, lines = {"serving": "rules"}, from_logs(args.from_logs)
    else:
        report, lines = analyse(args.out, args.seed, args.transfer)
        text = json.dumps(report, indent=1, sort_keys=True) + "\n"
        (args.out / "diagnosis.json").write_text(text)
    text = "".join(json.dumps(r, sort_keys=True) + "\n" for r in lines)
    (args.out / "incidents.jsonl").write_text(text)
    if args.log:
        with args.log.open("a") as handle:
            handle.write(text)
    print(json.dumps({"incidents": len(lines), "serving": report["serving"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
