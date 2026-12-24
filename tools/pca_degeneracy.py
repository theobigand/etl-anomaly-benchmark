"""Find stored principal-component runs whose scores are rounding noise, and what rests on them.

    PYTHONPATH=research:.:src python tools/pca_degeneracy.py --store DIR --output JSON

A run is noise when its largest score is below ``NOISE``: the detector standardises its columns,
so a real reconstruction error is many orders of magnitude larger. Nothing is rerun or rewritten;
contrasts are recomputed from the stored runs with and without those runs.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import campaign_analysis as ca
import pandas as pd
import pilot_analysis as pa

from tools import performance_map as pm

ROOT = Path(__file__).resolve().parents[1]
NOISE = 1e-18
SEED = 207645263
EVIDENCE = ROOT / "verification/evidence"
#: study -> (store directories, cluster mapping)
STUDIES = {
    "pilot": (("pilot_merged_replay_2026-12-04",), None),  # recomputed by pilot_contrast
    "e1": (("exploratory_e1_2026-12-04",), None),
    "e2": (("exploratory_e2_2026-12-04",), "exploratory-e2-structural-2026-12-04"),
    "e3": (("exploratory_e3_2026-12-05",), "exploratory-e3-new-clusters-2026-12-05"),
    "e4": (("exploratory_e4_2026-12-06",), "exploratory-e4-small-sources-2026-12-06"),
    "e5": (("exploratory_e5_2026-12-19",), "exploratory-e5-non-uci-2026-12-19"),
}


def largest_score(run: Path) -> float:
    with (run / "scores.csv").open() as handle:
        return max(float(row["score"]) for row in csv.DictReader(handle))


def scan(store: Path) -> list[dict[str, Any]]:
    """Every stored principal-component run with its largest score."""
    found = []
    for config in sorted(store.glob("*/*/config.json")):
        body = json.loads(config.read_text())
        if body.get("detector") != "pca" or not (config.parent / "scores.csv").exists():
            continue
        top = largest_score(config.parent)
        result = json.loads((config.parent / "result.json").read_text())
        found.append(
            {
                "store": config.parent.parent.name,
                "run": config.parent.name,
                "protocol": body["protocol"],
                "group": body["groups"][0],
                "operator": body.get("operator", "registered"),
                "severity": body.get("severity", 0.0),
                "largest_score": top,
                "noise": top < NOISE,
                "recall_at_k": result.get("recall_at_k"),
                "chance": result["k"] / result["partitions"]["test_units"],
            }
        )
    return found


def without(runs: list[dict[str, Any]], bad: set[str]) -> list[dict[str, Any]]:
    return [r for r in runs if r["config_sha256"][:16] not in bad]


def contrasts(store: Path, names: Sequence[str], mapping: str, bad: set[str]) -> list[dict]:
    """Per arm: cluster mean of rules minus learned detectors, stored and without noise runs."""
    body = json.loads((EVIDENCE / mapping / "group_cluster_mapping.json").read_text())
    runs = [r for name in names for r in ca.load_runs(store / name)]
    both = [
        ca.arm_reports(chosen, body["clusters"], body["curators"], SEED)
        for chosen in (runs, without(runs, bad))
    ]
    rows = []
    for arm, held in both[0].items():
        other = both[1][arm]
        if held["differences"] == other["differences"]:
            continue
        row: dict[str, Any] = {"arm": "|".join(map(str, arm))}
        for label, value in (("stored", held), ("without_noise", other)):
            diffs = value["differences"]
            row[label] = {
                "clusters": value["n_clusters"],
                "mean": sum(diffs.values()) / len(diffs) if diffs else None,
                "ci95": value["analysis"]["bootstrap_ci95"] if value["analysis"] else None,
            }
        rows.append(row)
    return rows


def pilot_contrast(store: Path, bad: set[str]) -> dict[str, Any]:
    body = json.loads((EVIDENCE / "pilot_2026-12-04/group_cluster_mapping.json").read_text())
    runs = ca.load_runs(store / "pilot_merged_replay_2026-12-04")
    out = {}
    for label, chosen in (("stored", runs), ("without_noise", without(runs, bad))):
        diffs = pa.cluster_differences(pa.participations(chosen), body["clusters"])
        out[label] = {"clusters": len(diffs), "mean": sum(diffs.values()) / len(diffs)}
    return out


def map_effect(ledger: pd.DataFrame, bad: set[str]) -> list[dict[str, Any]]:
    """Mean ROC area of the principal-component method in the tabular maps, stored and without."""
    runs = pm.base_runs(ledger)
    kept = runs[~((runs["method"] == "pca") & runs["run"].isin(bad))]
    out = []
    for label, table in (("stored", runs), ("without_noise", kept)):
        per = pm.per_cluster(table)
        pca = per[per["method"] == "pca"].groupby("operator")["auroc"].agg(["mean", "count"])
        out += [
            {"rows": label, "mechanism": m, "mean": float(v["mean"]), "clusters": int(v["count"])}
            for m, v in pca.iterrows()
        ]
    return out


def report(store: Path, ledger: Path) -> dict[str, Any]:
    found = scan(store)
    noise = [r for r in found if r["noise"]]
    bad = {r["run"] for r in noise}
    body: dict[str, Any] = {
        "status": "retrospective sensitivity of stored runs; no detector was run",
        "noise_below": NOISE,
        "stored_runs": len(found),
        "noise_runs": len(noise),
        "largest_noise_score": max((r["largest_score"] for r in noise), default=None),
        "smallest_other_score": min(r["largest_score"] for r in found if not r["noise"]),
        "noise": noise,
        "stored_runs_by_store": pd.Series([r["store"] for r in found]).value_counts().to_dict(),
        "contrasts": {
            name: contrasts(store, names, mapping, bad)
            for name, (names, mapping) in STUDIES.items()
            # without a noise run a study's contrasts are unchanged by construction
            if mapping and any(r["store"] in names for r in noise)
        },
        "pilot_contrast": pilot_contrast(store, bad),
        "performance_map_pca": map_effect(pd.read_csv(ledger, low_memory=False), bad),
    }
    return body


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    ledger = args.store / "evidence_ledger_2026-12-23/ledger.csv.gz"
    body = report(args.store, ledger)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(body, indent=1) + "\n")
    print(body["stored_runs"], body["noise_runs"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
