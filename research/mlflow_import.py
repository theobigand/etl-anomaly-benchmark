"""Derived MLflow copy of sealed runs, tuning records and operational model versions (#355).

MLflow is a place to explore and compare, never the evidence: every run carries the digest of the
record it was copied from, the source files are only read, and a second import adds nothing.
``compare`` reads the tracked runs back and fails when their count differs from the committed study
report. Scientific and operational records live in separate experiments and are tagged apart.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

import mlflow_link

SCIENTIFIC = "scientific/sealed-runs"
TUNING = "scientific/tuning-records"
OPERATIONAL = "operational/incident-model"
NOTICE = "derived copy for exploration; the sealed record is authoritative"
PARAMS = (
    "protocol",
    "detector",
    "variant",
    "preprocessing",
    "operator",
    "severity",
    "budget",
    "category",
    "faults",
    "seed",
    "mode",
    "study",
    "purpose",
)


def sealed_runs(directory: Path) -> Iterator[dict[str, Any]]:
    """One record per run directory of a sealed campaign; the files are only read."""
    paths = sorted(directory.glob("*/result.json"))
    if not paths:
        raise ValueError(f"no sealed run below {directory}")
    for path in paths:
        result = json.loads(path.read_text())
        config = result["config"]
        params = {k: str(config[k]) for k in PARAMS if k in config}
        params["group"] = ",".join(config.get("groups", []))
        metrics = {
            name: float(value)
            for name, value in (
                ("recall_at_k", result.get("recall_at_k")),
                ("max_recall", result.get("max_recall")),
                ("seconds", result.get("runtime", {}).get("seconds")),
                ("peak_rss_mb", result.get("runtime", {}).get("peak_rss_mb")),
            )
            if value is not None
        }
        digest = mlflow_link.sha256_file(path)
        yield {
            "key": digest,
            "name": path.parent.name,
            "params": params,
            "metrics": metrics,
            "tags": {
                "etl.source_sha256": digest,
                "etl.config_sha256": result.get("config_sha256", ""),
                "etl.authorization_sha256": result.get("authorization_sha256", ""),
                "etl.evidence_class": result.get("evidence_class", ""),
                "etl.status": result.get("status", ""),
            },
        }


def tuning_records(path: Path) -> Iterator[dict[str, Any]]:
    """One record per detector, cluster and configuration of a committed tuning study."""
    digest = mlflow_link.sha256_file(path)
    for detector, cells in sorted(json.loads(path.read_text())["cells"].items()):
        for index, cell in enumerate(cells["cluster"]):
            for variant in ("default", "tuned"):
                params = {"detector": detector, "cluster_index": str(index), "variant": variant}
                if variant == "tuned":
                    params |= {f"best.{k}": str(v) for k, v in cell["best_params"].items()}
                yield {
                    "key": f"{digest}:{detector}:{index}:{variant}",
                    "name": f"{detector}-{index}-{variant}",
                    "params": params,
                    "metrics": {
                        name: float(cell[f"{name}_{variant}"])
                        for name in ("auc", "fit_seconds", "score_seconds", "peak_mb")
                    },
                    "tags": {"etl.source_sha256": digest, "etl.source_file": path.name},
                }


def model_versions(registry: Path) -> Iterator[dict[str, Any]]:
    """The promotion history of the operational model registry, with its gate evidence."""
    state = json.loads((registry / "registry.json").read_text())
    for index, event in enumerate(state["history"]):
        challenger = event.get("evidence", {}).get("challenger", {})
        yield {
            "key": f"{event['champion']}:{index}:{event['action']}",
            "name": f"{index}-{event['action']}-{event['champion']}",
            "params": {"action": event["action"], "model_version": event["champion"]},
            "metrics": {
                k: float(challenger[k])
                for k in ("recall", "false_alert_rate", "ms_per_run")
                if k in challenger
            },
            "tags": {"etl.source_sha256": event["champion"]},
        }


def existing(client: mlflow_link.MlflowRest, experiment_id: str) -> list[dict[str, Any]]:
    """Every run of one experiment, as MLflow returns it."""
    found: list[dict[str, Any]] = []
    token = None
    while True:
        body = {"experiment_ids": [experiment_id], "max_results": 1000}
        if token:
            body["page_token"] = token
        page = client._call("POST", "runs/search", body)
        found += page.get("runs", [])
        token = page.get("next_page_token")
        if not token:
            return found


def _tags(run: Mapping[str, Any]) -> dict[str, str]:
    return {t["key"]: t["value"] for t in run["data"].get("tags", [])}


def publish(
    client: mlflow_link.MlflowRest,
    experiment: str,
    records: Iterator[dict[str, Any]],
    kind: str,
) -> dict[str, int]:
    """Create the runs that are not there yet, identified by the digest of their source."""
    experiment_id = client.experiment(experiment)
    have = {_tags(r).get("etl.import_key") for r in existing(client, experiment_id)}
    counts = {"imported": 0, "already_present": 0}
    for record in records:
        if record["key"] in have:
            counts["already_present"] += 1
            continue
        now = int(time.time() * 1000)
        run_id = client.create_run(experiment_id, record["name"], now)
        tags = record["tags"] | {
            "etl.import_key": record["key"],
            "etl.kind": kind,
            "etl.notice": NOTICE,
        }
        client.log_batch(run_id, tags, record["params"], record["metrics"], now)
        client.end_run(run_id, "FINISHED", now)
        counts["imported"] += 1
    return counts


def compare(client: mlflow_link.MlflowRest, study: str, report: Path) -> dict[str, Any]:
    """Recall by detector from the tracked runs of one study, checked against its report."""
    runs = [
        r
        for r in existing(client, client.experiment(SCIENTIFIC))
        if any(p["key"] == "study" and p["value"] == study for p in r["data"]["params"])
    ]
    expected = json.loads(report.read_text())["completed_runs"]
    if len(runs) != expected:
        raise ValueError(f"{len(runs)} tracked runs, the report aggregates {expected}")
    by_detector: dict[str, list[float]] = {}
    for run in runs:
        params = {p["key"]: p["value"] for p in run["data"]["params"]}
        for metric in run["data"].get("metrics", []):
            if metric["key"] == "recall_at_k":
                by_detector.setdefault(params["detector"], []).append(metric["value"])
    return {
        "study": study,
        "runs": len(runs),
        "report_completed_runs": expected,
        "note": "unweighted means over tracked runs, for exploration; not the registered estimand",
        "recall_at_k": {
            d: {"runs": len(v), "mean": round(sum(v) / len(v), 6)}
            for d, v in sorted(by_detector.items())
        },
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--url", default="http://127.0.0.1:55000")
    commands = parser.add_subparsers(dest="command", required=True)
    campaign = commands.add_parser("sealed")
    campaign.add_argument("directory", type=Path)
    tuning = commands.add_parser("tuning")
    tuning.add_argument("file", type=Path)
    models = commands.add_parser("models")
    models.add_argument("registry", type=Path)
    read = commands.add_parser("compare")
    read.add_argument("study")
    read.add_argument("report", type=Path)
    read.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    client = mlflow_link.MlflowRest(args.url)
    if args.command == "sealed":
        result = publish(client, SCIENTIFIC, sealed_runs(args.directory), "scientific")
    elif args.command == "tuning":
        result = publish(client, TUNING, tuning_records(args.file), "scientific")
    elif args.command == "models":
        result = publish(client, OPERATIONAL, model_versions(args.registry), "synthetic")
    else:
        result = compare(client, args.study, args.report)
        if args.out:
            args.out.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(json.dumps(result, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
