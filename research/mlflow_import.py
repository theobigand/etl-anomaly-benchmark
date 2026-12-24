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
EVALUATION = "operational/incident-evaluation"
#: only these sealed classes may be copied; anything confirmatory or unknown is refused
IMPORTABLE = ("exploratory", "pilot", "sensitivity")
#: directories of the durable store that are not completed campaigns
SKIPPED = ("aborted_", "replay-src-")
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
        if result.get("evidence_class") not in IMPORTABLE:
            raise ValueError(f"{path.parent.name}: evidence class is not importable")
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
                "etl.source_run": f"{directory.name}/{path.parent.name}/result.json",
                "etl.campaign": directory.name,
                "etl.config_sha256": result.get("config_sha256", ""),
                "etl.authorization_sha256": result.get("authorization_sha256", ""),
                "etl.evidence_class": result.get("evidence_class", ""),
                "etl.status": result.get("status", ""),
            },
        }


def campaigns(store: Path) -> list[Path]:
    """The completed campaigns of the durable store, in name order."""
    return sorted(
        d
        for d in store.iterdir()
        if d.is_dir() and not d.name.startswith(SKIPPED) and any(d.glob("*/result.json"))
    )


def verify(store: Path) -> dict[str, int]:
    """Compare every result file of the completed campaigns with the store's own manifests."""
    listed: dict[str, set[str]] = {}
    for manifest in sorted(store.glob("MANIFEST*.sha256")):
        for line in manifest.read_text().splitlines():
            digest, name = line.split(maxsplit=1)
            listed.setdefault(name.removeprefix("./"), set()).add(digest)
    counts = {"verified": 0, "not_in_manifest": 0}
    for campaign in campaigns(store):
        for path in sorted(campaign.glob("*/result.json")):
            name = path.relative_to(store).as_posix()
            if name not in listed:
                counts["not_in_manifest"] += 1
            elif listed[name] != {mlflow_link.sha256_file(path)}:
                raise ValueError(f"{name} differs from a manifest")
            else:
                counts["verified"] += 1
    return counts


def evaluation_records(directory: Path) -> Iterator[dict[str, Any]]:
    """Detection methods of one operational evaluation (``make aiops``), per pool and budget."""
    path = directory / "diagnosis.json"
    digest = mlflow_link.sha256_file(path)
    report = json.loads(path.read_text())
    for method, budgets in sorted(report["detection"]["methods"].items()):
        for budget, pools in sorted(budgets.items()):
            for pool, found in sorted(pools.items()):
                if pool == "against_best_simple":
                    continue
                yield {
                    "key": f"{digest}:{method}:{budget}:{pool}",
                    "name": f"{method}-{budget}-{pool}",
                    "params": {"method": method, "budget": budget, "pool": pool},
                    "metrics": {
                        k: float(found[k])
                        for k in ("recall", "false_per_1000_healthy_runs", "alert_precision")
                    },
                    "tags": {"etl.source_sha256": digest},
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
                f"{condition}.{name}": float(value)
                for condition, found in challenger.get("conditions", {}).items()
                for name, value in found.items()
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


def imported_keys(client: mlflow_link.MlflowRest, experiment_id: str) -> set[str]:
    return {_tags(r).get("etl.import_key", "") for r in existing(client, experiment_id)}


def publish(
    client: mlflow_link.MlflowRest,
    experiment: str,
    records: Iterator[dict[str, Any]],
    kind: str,
    have: set[str] | None = None,
) -> dict[str, int]:
    """Create the runs that are not there yet, identified by the digest of their source."""
    experiment_id = client.experiment(experiment)
    if have is None:
        have = imported_keys(client, experiment_id)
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
        have.add(record["key"])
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
    everything = commands.add_parser("stores")
    everything.add_argument("store", type=Path)
    evaluation = commands.add_parser("evaluation")
    evaluation.add_argument("directory", type=Path)
    read = commands.add_parser("compare")
    read.add_argument("study")
    read.add_argument("report", type=Path)
    read.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    client = mlflow_link.MlflowRest(args.url)
    client.timeout = 60.0  # listing every run of a large experiment takes more than the default
    if args.command == "sealed":
        result = publish(client, SCIENTIFIC, sealed_runs(args.directory), "scientific")
    elif args.command == "stores":
        result = {"manifest": verify(args.store)}
        have = imported_keys(client, client.experiment(SCIENTIFIC))
        for campaign in campaigns(args.store):
            result[campaign.name] = publish(
                client, SCIENTIFIC, sealed_runs(campaign), "scientific", have
            )
    elif args.command == "evaluation":
        result = publish(client, EVALUATION, evaluation_records(args.directory), "synthetic")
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
