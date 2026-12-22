"""One table of every stored experimental run, rebuilt from the durable store (post hoc).

Nothing is fitted or rewritten. Each row is read from a run directory (``config.json``,
``result.json``, ``ground_truth.json``, ``scores.csv``); ranking metrics are recomputed from the
stored scores and the recorded recall is checked against the stored alerts and truth. Attempt logs
give the outcomes that left no result. Aborted attempts and source exports are not read.

    PYTHONPATH=research:. python tools/evidence_ledger.py --store DIR --output DIR
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import campaign_runner as cr
import ground_truth as gt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
COVERAGE = ROOT / "verification/evidence/coverage/group_coverage_matrix_2026-12-06.json"
#: two series of one pilot; only the runs linked from the merged view are its estimate
SUPERSEDED = ("pilot_rule_v1_2026-12-04", "pilot_rule_v2_rerun_2026-12-04")
MERGED_VIEW = "pilot_merged_replay_2026-12-04"
SKIPPED_PREFIXES = ("aborted", "replay-src")
FACTORS = {
    "operator": "registered",
    "severity": 0.0,
    "prevalence": 0.0,
    "contamination": 0.0,
    "label_definition": "intended",
    "preprocessing": "pooled",
    "profile": "registered",
    "fit_cap": 0,
    "representation": "typed",
    "rule_set": "train_constraints",
    "variant": "default",
}
METRICS = ("auroc", "average_precision", "precision_at_budget", "false_alert_rate")


def method_of(config: dict[str, Any]) -> str:
    """The detector, or the rule set when the detector is the rule baseline."""
    if config["detector"] != "rule_baseline":
        return config["detector"]
    return "rules:" + config.get("rule_set", FACTORS["rule_set"])


def read_run(path: Path) -> dict[str, Any]:
    """One row from a run directory; raises when the stored files disagree with each other."""
    result = json.loads((path / "result.json").read_text())
    config = result["config"]
    truth = json.loads((path / "ground_truth.json").read_text())
    scores = pd.read_csv(path / "scores.csv", dtype={"unit": str}).set_index("unit")["score"]
    found = gt.metrics(scores, truth["truth"], truth["alerts"])
    recall = len(set(truth["alerts"]) & set(truth["truth"])) / len(truth["truth"])
    return {
        "digest": result["config_sha256"],
        "run": path.name,
        "study": config["study"],
        "purpose": config.get("purpose", ""),
        "protocol": config["protocol"],
        "group": "+".join(config.get("groups", [])),
        "category": config.get("category", ""),
        "detector": config["detector"],
        "method": method_of(config),
        "seed": config.get("seed", 0),
        "budget": config.get("budget"),
        **{key: config.get(key, default) for key, default in FACTORS.items()},
        "units_scored": result.get("units_scored"),
        "positives": result.get("positives"),
        "k": result.get("k"),
        "recall": result["recall_at_k"],
        "recall_matches_stored_alerts": abs(recall - result["recall_at_k"]) < 1e-9,
        "effective": bool(result.get("checks", {}).get("injection_effective", False)),
        "seconds": result.get("runtime", {}).get("seconds"),
        **{key: found[key] for key in METRICS},
    }


def _row(job: tuple[str, Path]) -> dict[str, Any]:
    directory, path = job
    try:
        return {"directory": directory, **read_run(path)}
    except Exception as error:  # an unreadable run is listed, never dropped
        return {"directory": directory, "run": path.name, "error": f"{type(error).__name__}"}


def origin(group: str, coverage: dict[str, dict]) -> dict[str, str]:
    """Cluster and curator: the coverage matrix, else the table is its own cluster.

    Later OpenML tables are analysed as separate clusters of one catalogue; their independence is
    not shown.
    """
    if group in coverage:
        row = coverage[group]
        return {key: row.get(key, "") for key in ("cluster", "curator", "domain")} | {
            "cluster_basis": "coverage matrix"
        }
    if group.startswith("openml_"):
        return {"cluster": group, "curator": "openml", "domain": "", "cluster_basis": "own table"}
    return {"cluster": "", "curator": "", "domain": "", "cluster_basis": "unknown"}


def attempts(directory: Path) -> dict[str, Any]:
    """Outcome counts of the logged attempts, and the last outcome of every attempted run."""
    last: dict[str, str] = {}
    count = 0
    for log in sorted(directory.rglob("attempts*.jsonl")):
        for line in log.read_text().splitlines():
            entry = json.loads(line)
            count += 1
            last[entry["digest"]] = cr.outcome_of(entry["status"], entry.get("stderr", ""))
    return {"attempts": count, "attempted_runs": len(last), "last": dict(Counter(last.values()))}


def run_directories(store: Path) -> list[Path]:
    return [
        d for d in sorted(store.iterdir()) if d.is_dir() and not d.name.startswith(SKIPPED_PREFIXES)
    ]


def build(store: Path, workers: int = 4) -> tuple[pd.DataFrame, dict[str, Any]]:
    coverage = {r["group"]: r for r in json.loads(COVERAGE.read_text())["rows"]}
    jobs: list[tuple[str, Path]] = []
    logged: dict[str, dict[str, Any]] = {}
    other: list[str] = []
    for directory in run_directories(store):
        found = [p.parent for p in sorted(directory.rglob("result.json"))]
        jobs += [(directory.name, p) for p in found]
        logged[directory.name] = attempts(directory)
        if not found:
            other.append(directory.name)
    with ProcessPoolExecutor(workers) as pool:
        rows = list(pool.map(_row, jobs, chunksize=50))
    table = pd.DataFrame(rows)
    unreadable = table[table["digest"].isna()] if "error" in table else table.iloc[:0]
    table = table[table["digest"].notna()].copy()
    found_origin = [origin(g, coverage) for g in table["group"]]
    for column in ("cluster", "curator", "domain", "cluster_basis"):
        table[column] = [o[column] for o in found_origin]
    view = store / MERGED_VIEW
    linked = {p.resolve() for p in view.iterdir() if p.is_symlink()} if view.is_dir() else set()
    table["superseded"] = [
        d in SUPERSEDED and (store / d / run).resolve() not in linked
        for d, run in zip(table["directory"], table["run"], strict=True)
    ]
    used = table[~table["superseded"]]
    studies = []
    for name, part in table.groupby("directory"):
        studies.append(
            {
                "directory": name,
                "stored_results": len(part),
                "distinct_digests": int(part["digest"].nunique()),
                **logged[name],
                "groups": int(part["group"].nunique()),
                "clusters": int(part["cluster"].replace("", None).nunique()),
                "curators": int(part["curator"].replace("", None).nunique()),
                "methods": int(part["method"].nunique()),
                "protocols": sorted(part["protocol"].unique()),
                "superseded_runs": int(part["superseded"].sum()),
            }
        )
    summary = {
        "analysis": "post hoc reconciliation of stored runs; injected evidence",
        "stored_results": len(table),
        "stored_results_used": len(used),
        "distinct_configurations_used": int(used["digest"].nunique()),
        "configurations_stored_in_two_directories": int(used["digest"].duplicated().sum()),
        "unreadable": len(unreadable),
        "recall_mismatches": int((~table["recall_matches_stored_alerts"].astype(bool)).sum()),
        "groups": int(used["group"].nunique()),
        "clusters": int(used["cluster"].replace("", None).nunique()),
        "curators": int(used["curator"].replace("", None).nunique()),
        "groups_without_cluster": sorted(used.loc[used["cluster"] == "", "group"].unique()),
        "clusters_by_basis": {
            k: int(v) for k, v in used.groupby("cluster_basis")["cluster"].nunique().items()
        },
        "methods": sorted(used["method"].unique()),
        "mechanisms": sorted(used["operator"].unique()),
        "by_protocol": {k: int(v) for k, v in used["protocol"].value_counts().items()},
        "studies": studies,
        "directories_without_run_results": other,
    }
    return table, summary


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args(argv)
    table, summary = build(args.store, args.workers)
    args.output.mkdir(parents=True, exist_ok=True)
    table.to_csv(args.output / "ledger.csv.gz", index=False)
    (args.output / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
    brief = {k: v for k, v in summary.items() if not isinstance(v, list | dict)}
    print(json.dumps(brief))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
