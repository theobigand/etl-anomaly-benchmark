"""Correlate, diagnose and anticipate incidents of the synthetic scenarios (#356, #360, #361).

Four root-cause families are compared on the same held-out runs. Rules and a nearest-centroid
model name a cause kind; a topological and a causal method locate a component on the known stage
graph. Every family may abstain. Deduplication and propagation are measured on the scenario
catalog, whose dependency failures name their upstream run. Prediction uses only observations made
before the onset.

A diagnosis is a ranked candidate from correlated observations, never a verified cause. Nothing here
runs an action. Synthetic operational data only; no result is pooled with another evidence class.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

import incident_catalog as ic
import incident_correlation as corr
import model_lifecycle as ml
import multimodal_fusion as mf
import numpy as np
import operational_corpus as oc
import operational_features as of
import root_cause
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score

STAGES = oc.STAGES  # ingest -> validate -> transform -> load: the known dependency chain
PROVENANCE = "automatic diagnosis from correlated observations, not a verified cause"
#: (cause kind, feature group, feature, threshold, score): a rule fires when the value exceeds it
RULES = (
    ("schema_mismatch", "data_quality", "schema_drift_columns", 0.0, 1.0),
    ("missing_values_spike", "data_quality", "null_fraction", 0.05, 0.9),
    ("duplicate_records", "data_quality", "duplicate_fraction", 0.04, 0.9),
    ("constraint_violation", "data_quality", "constraint_fail_rate", 0.04, 0.9),
    ("relational_integrity_failure", "data_quality", "constraint_fail_rate", 0.04, 0.5),
    ("freshness_lag", "data_quality", "freshness_lag_s", 900.0, 0.8),
    ("distribution_shift", "data_quality", "psi_numeric_shift", 0.2, 0.8),
    ("retry_storm", "metrics", "retries", 2.0, 0.85),
    ("resource_pressure", "metrics", "mem_pct", 75.0, 0.7),
    ("delay", "metrics", "duration_s", 18.0, 0.5),
    ("failure", "traces", "span_error", 0.0, 0.4),
)
#: advice only, keyed by the leading cause; nothing here executes anything
ADVICE = {
    "schema_mismatch": "Compare the delivered columns with the source contract before reloading.",
    "missing_values_spike": "Inspect the quarantined rows and the producer of the empty fields.",
    "duplicate_records": "Check for a redelivery and the deduplication key of the load.",
    "constraint_violation": "Read the rejected keys and verify the referenced rows exist.",
    "relational_integrity_failure": "Verify the load order of parent and child tables.",
    "freshness_lag": "Check the upstream schedule and the age of the newest record.",
    "distribution_shift": "Confirm with the data owner whether the change is expected.",
    "retry_storm": "Find the first failed attempt; do not add retries before it is understood.",
    "resource_pressure": "Compare memory use with the limit of the previous successful run.",
    "delay": "Compare stage durations with recent runs to find the slow stage.",
    "failure": "Read the first error log line of the failed stage and its trace.",
}
#: the causes research/root_cause.py names for job and pipeline failures
LIVE_ADVICE = {
    "dependency_failure": "Fix the upstream run it names before rerunning this one.",
    "retry_storm": ADVICE["retry_storm"],
    "unavailability": "Check the shared service used by the failing stage.",
    "timeout": "Compare the stage duration with its timeout; the run has since recovered.",
    "resource_pressure": ADVICE["resource_pressure"],
    "failure": ADVICE["failure"],
    "data_quality_check": "Read the rows the named check refused before reloading.",
}
ABSTAIN_ADVICE = "Evidence is insufficient: investigate the signals by hand."
MARGIN = 0.1


def signals(view: Mapping[str, Sequence[Mapping[str, Any]]]) -> dict[str, list[dict[str, Any]]]:
    """Time-ordered observations of each episode that depart from a healthy run."""
    found: dict[str, list[dict[str, Any]]] = {}

    def add(record: Mapping[str, Any], modality: str, name: str, stage: str | None) -> None:
        found.setdefault(record["episode_id"], []).append(
            {"t": record["timestamp"], "modality": modality, "name": name, "stage": stage}
        )

    for r in view["logs"]:
        if r["event"] in ("stage.failed", "stage.retrying"):
            add(r, "logs", r["event"], r.get("stage"))
    for r in view["spans"]:
        if r.get("status_error"):
            add(r, "traces", "span.error", r["span_name"].rsplit(".", 1)[-1])
    for group, key in (("metrics", "metrics"), ("data_quality", "data_quality")):
        for r in view[key]:
            for _, g, name, limit, _ in RULES:
                if g == group and float(r.get(name, 0.0)) > limit:
                    add(r, group, name, None)
    return {
        k: sorted({tuple(s.items()): s for s in v}.values(), key=lambda s: (s["t"], s["name"]))
        for k, v in found.items()
    }


def ranked(scores: Mapping[str, float]) -> dict[str, Any]:
    """Candidates by score; abstain when nothing scores or the two best are too close."""
    order = sorted(((v, k) for k, v in scores.items() if v > 0), key=lambda p: (-p[0], p[1]))
    clear = bool(order) and (len(order) == 1 or round(order[0][0] - order[1][0], 9) >= MARGIN)
    return {
        "status": "diagnosed" if clear else "insufficient_evidence",
        "candidates": [{"cause": k, "score": round(float(v), 3)} for v, k in order[:3]],
    }


def by_rules(row: Mapping[str, Any]) -> dict[str, Any]:
    scores: dict[str, float] = {}
    for kind, group, name, limit, weight in RULES:
        if row[group][name] > limit:
            scores[kind] = max(scores.get(kind, 0.0), weight)
    return ranked(scores)


class Centroids:
    """Nearest class centroid on standardised features; far or ambiguous runs are not named."""

    def __init__(self, rows: ml.Rows, labels: ml.Labels) -> None:
        x = ml.matrix(rows)
        self.mean = x.mean(axis=0)
        self.std = np.where(x.std(axis=0) > 1e-9, x.std(axis=0), 1.0)
        kinds = [labels[r["episode_id"]]["fault_kind"] for r in rows]
        z = (x - self.mean) / self.std
        self.centres = {
            k: z[[i for i, kind in enumerate(kinds) if kind == k]].mean(axis=0)
            for k in sorted(set(kinds))
        }
        own = [float(np.linalg.norm(z[i] - self.centres[k])) for i, k in enumerate(kinds)]
        self.radius = float(np.quantile(own, 0.95))

    def __call__(self, row: Mapping[str, Any]) -> dict[str, Any]:
        z = (ml.matrix([row])[0] - self.mean) / self.std
        distance = {k: float(np.linalg.norm(z - c)) for k, c in self.centres.items()}
        weight = {k: float(np.exp(-d)) for k, d in distance.items()}
        total = sum(weight.values())
        result = ranked({k: w / total for k, w in weight.items()})
        if min(distance.values()) > self.radius:
            result["status"] = "insufficient_evidence"  # unlike anything seen in training
        return result


def by_topology(found: Sequence[Mapping[str, Any]]) -> str | None:
    """The most upstream stage that shows a signal."""
    seen = [s["stage"] for s in found if s["stage"] in STAGES]
    return min(seen, key=STAGES.index) if seen else None


def by_causal_graph(found: Sequence[Mapping[str, Any]]) -> str | None:
    """The one stage that explains every staged signal on the known chain, if it is unique.

    On a chain a fault reaches only later stages, so the earliest signalled stage explains all of
    them. It is rejected when a later stage signalled before it: effects do not precede causes.
    """
    staged = [s for s in found if s["stage"] in STAGES]
    if not staged:
        return None
    root = min(staged, key=lambda s: STAGES.index(s["stage"]))
    return root["stage"] if root["t"] <= min(s["t"] for s in staged) else None


def rca(rows: ml.Rows, labels: ml.Labels, found: Mapping[str, list]) -> dict[str, Any]:
    """Accuracy, coverage and abstention of each family on the held-out incidents."""
    train = [r for r in rows if r["split"] == "train" and labels[r["episode_id"]]["is_incident"]]
    test = [r for r in rows if r["split"] == "test" and labels[r["episode_id"]]["is_incident"]]
    centroids = Centroids(train, labels)
    out: dict[str, Any] = {"incidents": len(test), "kind": {}, "component": {}}
    for name, method in (("rules", by_rules), ("statistical", centroids)):
        results = [(method(r), labels[r["episode_id"]]["fault_kind"]) for r in test]
        named = [(d, k) for d, k in results if d["status"] == "diagnosed"]
        top3 = [k in [c["cause"] for c in d["candidates"]] for d, k in results]
        out["kind"][name] = {
            "coverage": len(named) / len(test),
            "accuracy_when_named": sum(d["candidates"][0]["cause"] == k for d, k in named)
            / max(1, len(named)),
            "correct_of_all": sum(d["candidates"][0]["cause"] == k for d, k in named) / len(test),
            "top3_of_all": sum(top3) / len(test),
        }
    for name, method in (("topological", by_topology), ("causal", by_causal_graph)):
        results = [
            (method(found.get(r["episode_id"], [])), labels[r["episode_id"]]["stage"]) for r in test
        ]
        named = [(got, stage) for got, stage in results if got]
        out["component"][name] = {
            "coverage": len(named) / len(test),
            "accuracy_when_named": sum(g == s for g, s in named) / max(1, len(named)),
            "correct_of_all": sum(g == s for g, s in named) / len(test),
        }
    return out


def prediction(rows: ml.Rows, labels: ml.Labels) -> dict[str, Any]:
    """Can the observations made before the onset anticipate the incident? Against two baselines."""
    names = ("prev_duration_s", "prev_mem_pct", "prev_warn_count", "prev_null_fraction")
    split = {s: [r for r in rows if r["split"] == s] for s in ("train", "val", "test")}
    x = {s: np.array([[r["pre_onset"][n] for n in names] for r in v]) for s, v in split.items()}
    y = {s: ml.truth(v, labels) for s, v in split.items()}
    model = LogisticRegression(max_iter=1000).fit(x["train"], y["train"])
    scores = {
        "logistic": {s: model.predict_proba(x[s])[:, 1] for s in x},
        "previous_duration": {s: x[s][:, 0] for s in x},
    }
    gradual = np.array(
        [labels[r["episode_id"]]["fault_kind"] == "progressive_degradation" for r in split["test"]]
    )
    out: dict[str, Any] = {"base_rate": float(y["test"].mean())}
    for name, s in scores.items():
        limit = np.quantile(s["val"][y["val"] == 0], 1.0 - ml.BUDGET, method="higher")
        flagged = s["test"] > limit
        out[name] = {
            "average_precision": float(average_precision_score(y["test"], s["test"])),
            "recall": float(flagged[y["test"] == 1].mean()),
            "recall_gradual": float(flagged[gradual].mean()) if gradual.any() else None,
            "recall_other": float(flagged[(y["test"] == 1) & ~gradual].mean()),
            "false_alert_rate": float(flagged[y["test"] == 0].mean()),
        }
    return out


def catalog_incidents(out: Path, seed: int) -> dict[str, Any]:
    """Deduplication and propagation on the scenario catalog (dependency failures included)."""
    directory = out / f"catalog-{seed}"
    if not directory.is_dir():
        ic.generate(seed, [k for k in ic.KINDS for _ in range(2)], directory)
    events = ic.detector_view(directory)
    incidents = corr.group(events)
    episodes = corr.episodes(events)
    for incident in incidents:
        chain = sorted((episodes[r] for r in incident["runs"]), key=lambda e: e["first_ns"])
        incident["propagation"] = [
            {"run": e["run"], "stage": e["stage"], "upstream": e["upstream"], "t": e["first_ns"]}
            for e in chain
        ]
    return {
        "failed_events": sum(e["event"] in corr.FAILED for e in events),
        "incidents": incidents,
        "grouping": corr.score(incidents, ic.evaluation_labels(directory)),
    }


def console_lines(
    model: Mapping[str, Any], rows: ml.Rows, found: Mapping[str, list]
) -> list[dict[str, Any]]:
    """One record per run the serving model flags, in time order, for the read-only console."""
    flagged = ml.score(model, rows) > model["threshold"]
    lines = []
    for row, score, hit in zip(rows, ml.score(model, rows), flagged, strict=True):
        if not hit:
            continue
        seen = found.get(row["episode_id"], [])
        diagnosis = by_rules(row)
        lead = diagnosis["candidates"][0]["cause"] if diagnosis["candidates"] else None
        named = diagnosis["status"] == "diagnosed"
        lines.append(
            {
                "event": "incident.diagnosed",
                "level": "warning",
                "incident_id": f"inc-{row['episode_id']}",
                "pipeline_run_id": row["run_ids"][0],
                "observed_ns": row["decision_ns"],
                "pipeline": row["topology"],
                "component": by_causal_graph(seen) or "unknown",
                "status": diagnosis["status"],
                "leading_cause": lead if named else "undetermined",
                "candidates": " ".join(
                    f"{c['cause']}={c['score']}" for c in diagnosis["candidates"]
                ),
                "evidence": " ".join(f"{s['modality']}:{s['name']}" for s in seen),
                "advice": ADVICE[lead] if named else ABSTAIN_ADVICE,
                "score": round(float(score), 4),
                "model_version": model["version"],
                "provenance": PROVENANCE,
            }
        )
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


def analyse(out: Path, seed: int = 2026) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    rows, labels = ml.corpus(out, seed)
    found = signals(oc.detector_view(out / f"corpus-{seed}"))
    part = {s: [r for r in rows if r["split"] == s] for s in ("train", "val", "test")}
    registry = ml.Registry(out / "registry")
    model, source = registry.serving(ml.train("rules", part["train"], part["val"], labels))
    catalog = catalog_incidents(out, seed)
    fusion = mf.evaluate_corpus(out / f"corpus-{seed}")
    report = {
        "evidence_class": "synthetic operational scenario",
        "seed": seed,
        "serving": {"version": model["version"], "source": source},
        "detection": ml.evaluate(model, part["test"], labels),
        "modalities": {
            name: config["strategies"]["calibrated_score_mean"]["test"]
            for name, config in fusion["configurations"].items()
        },
        "leakage_findings": fusion["leakage_findings"],
        "root_cause": rca(rows, labels, found),
        "prediction": prediction(rows, labels),
        "catalog": {
            "failed_events": catalog["failed_events"],
            "incident_records": len(catalog["incidents"]),
            "grouping": catalog["grouping"],
            "propagated": [i["propagation"] for i in catalog["incidents"] if len(i["runs"]) > 1],
        },
    }
    return report, console_lines(model, part["test"], found)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--from-logs", type=Path, nargs="+", help="diagnose these pipeline logs")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--log", type=Path, help="also append the console records to this log file")
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    if args.from_logs:
        report, lines = {"serving": "rules"}, from_logs(args.from_logs)
    else:
        report, lines = analyse(args.out, args.seed)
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
