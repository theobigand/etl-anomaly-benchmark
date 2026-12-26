"""Family selection outside the test table, from stored runs (issue #525).

Protocol: docs/roadmap/FAMILY_SELECTION_PROTOCOL_2026-12-26.md. No detector is run.

    PYTHONPATH=research:. python -m tools.family_selection --store DIR --out FILE
"""

from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path
from typing import Any

import batch_statistics as bs
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FAMILIES = {
    "rules": ("zscore", "iqr"),
    "classical": ("iforest", "hbos", "ecod", "copod", "pca", "knn", "lof"),
    "neural": ("autoencoder", "vae", "deep_svdd", "dif", "ae1svm", "lunar"),
}
FIXED = {"rules": "zscore", "classical": "iforest", "neural": "autoencoder"}
TARGETS = ("exploratory_e5_2026-12-19", "exploratory_e6_2026-12-20")
POOL = ("exploratory_e1_2026-12-04", "exploratory_e3_2026-12-05")
CONTRASTS = (("rules", "classical"), ("classical", "neural"), ("rules", "neural"))
INJECTED = (("scale", 3.0), ("scale", 30.0), ("shift", 2.0), ("shift", 8.0))
REGISTERED = (("registered", 0.0),)  # the registered operator: a ten-fold scale fault
SEED = 42
TIMEOUT = 900.0  # the unit runs' registered limit, the cost charged to a run without a result

Recall = dict[tuple[str, tuple[str, float], str], float]  # (table, arm, detector)


def load(store: Path, studies: tuple[str, ...]) -> tuple[Recall, dict[str, list[float]]]:
    recall: Recall = {}
    seconds: dict[str, list[float]] = {}
    for study in studies:
        for path in sorted((store / study).glob("*/result.json")):
            result = json.loads(path.read_text())
            config = result["config"]
            if config["protocol"] != "P-TAB" or result["status"] != "completed":
                continue
            (group,) = config["groups"]
            key = (group, (config["operator"], float(config["severity"])), config["detector"])
            if key in recall:
                raise ValueError(f"two stored results for {key}")
            recall[key] = float(result["recall_at_k"])
            seconds.setdefault(config["detector"], []).append(result["runtime"]["seconds"])
    return recall, seconds


def score(recall: Recall, table: str, detector: str, arms: tuple, complete: list) -> float:
    """Mean recall over arms; a missing run is 0, or left out when ``complete`` arms are given."""
    used = [a for a in arms if (table, a) in complete] if complete else arms
    return float(np.mean([recall.get((table, a, detector), 0.0) for a in used]))


def pick(values: dict[str, float]) -> list[str]:
    top = max(values.values())
    return [d for d, v in values.items() if v >= top - 1e-12]


def family_values(
    values: dict[str, dict[str, float]],
    pool: dict[str, float] | None,
    target: str,
    others: list[str],
    members: tuple[str, ...],
) -> dict[str, float]:
    """One family's value on one target under the three selecting schemes."""
    nested = pick({d: float(np.mean([values[o][d] for o in others])) for d in members})
    here = values[target]
    out = {
        "nested": float(np.mean([here[d] for d in nested])),
        "retrospective_best": max(here[d] for d in members),
    }
    if pool is not None:
        out["external"] = float(np.mean([here[d] for d in pick({d: pool[d] for d in members})]))
    return out


def per_table(
    values: dict[str, dict[str, float]], pool: dict[str, float], clusters: dict[str, str]
) -> dict[str, dict[str, dict[str, float]]]:
    """table -> scheme -> family -> value."""
    out: dict[str, dict[str, dict[str, float]]] = {}
    for table in sorted(values):
        others = [o for o in values if clusters[o] != clusters[table]]
        schemes: dict[str, dict[str, float]] = {}
        for family, members in FAMILIES.items():
            here = values[table]
            schemes.setdefault("average", {})[family] = float(np.mean([here[d] for d in members]))
            schemes.setdefault("fixed", {})[family] = here[FIXED[family]]
            external = pool if all(d in pool for d in members) else None
            for name, value in family_values(values, external, table, others, members).items():
                schemes.setdefault(name, {})[family] = value
            subsets = [
                family_values(values, external, table, others, pair)
                for pair in itertools.combinations(members, 2)
            ]
            for name in subsets[0]:
                schemes.setdefault(f"{name}_of_two", {})[family] = float(
                    np.mean([s[name] for s in subsets])
                )
        out[table] = schemes
    return out


def summarise(tables: dict, clusters: dict[str, str]) -> list[dict[str, Any]]:
    names = sorted(tables)
    groups = [clusters[t] for t in names]
    out = []
    for scheme in tables[names[0]]:
        for family in tables[names[0]][scheme]:
            values = np.array([tables[t][scheme][family] for t in names])
            found = bs.cluster_bootstrap(values, groups, SEED)
            out.append(
                {"scheme": scheme, "family": family}
                | {k: found[k] for k in ("mean", "low", "high", "clusters")}
            )
        for first, second in CONTRASTS:
            if not {first, second} <= set(tables[names[0]][scheme]):
                continue
            diff = np.array([tables[t][scheme][first] - tables[t][scheme][second] for t in names])
            found = bs.cluster_bootstrap(diff, groups, SEED)
            out.append(
                {"scheme": scheme, "contrast": f"{first} - {second}"}
                | {k: found[k] for k in ("mean", "low", "high", "clusters")}
                | {"ahead": int((diff > 0).sum()), "behind": int((diff < 0).sum())}
            )
    return out


def analyse(recall: Recall, pool_recall: Recall, clusters: dict[str, str]) -> dict[str, Any]:
    detectors = [d for members in FAMILIES.values() for d in members]
    tables = sorted(clusters)
    pool_tables = sorted({t for t, _, _ in pool_recall})
    pool_members = [*FAMILIES["rules"], *FAMILIES["classical"]]
    report: dict[str, Any] = {
        "missing": sorted(
            [t, f"{a[0]} {a[1]:g}", d]
            for t in tables
            for a in (*INJECTED, *REGISTERED)
            for d in detectors
            if (t, a, d) not in recall
        )
    }
    selections = {
        "injected": (INJECTED, False),
        "injected_complete_cells": (INJECTED, True),
        "registered": (REGISTERED, False),
        **{f"{a[0]}_{a[1]:g}": ((a,), False) for a in INJECTED},
    }
    for name, (arms, complete_only) in selections.items():
        complete = (
            [(t, a) for t in tables for a in arms if all((t, a, d) in recall for d in detectors)]
            if complete_only
            else []
        )
        values = {t: {d: score(recall, t, d, arms, complete) for d in detectors} for t in tables}
        pool = {
            d: float(
                np.mean(
                    [
                        pool_recall[t, a, d]
                        for t in pool_tables
                        for a in arms
                        if (t, a, d) in pool_recall
                    ]
                )
            )
            for d in pool_members
        }
        found = per_table(values, pool, clusters)
        report[name] = summarise(found, clusters)
        if name.startswith("injected"):
            report[f"{name}_by_table"] = found
        if name == "injected":
            report["chosen_external"] = {
                f: pick({d: pool[d] for d in FAMILIES[f]}) for f in ("rules", "classical")
            }
            report["pool_tables"] = len(pool_tables)
    return report


def costs(seconds: dict[str, list[float]], missing: list[list[str]]) -> dict[str, dict]:
    """Run seconds per detector over completed runs, and with each missing run at the timeout."""
    out = {}
    for detector, values in sorted(seconds.items()):
        lost = sum(d == detector for _, _, d in missing)
        out[detector] = {
            "completed_runs": len(values),
            "runs_without_result": lost,
            "median_completed": float(np.median(values)),
            "mean_completed": float(np.mean(values)),
            "mean_with_timeouts": float((sum(values) + TIMEOUT * lost) / (len(values) + lost)),
        }
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    mapping = ROOT / "verification/evidence/exploratory-e5-non-uci-2026-12-19"
    clusters = json.loads((mapping / "group_cluster_mapping_worst_case.json").read_text())
    recall, seconds = load(args.store, TARGETS)
    pool_recall, _ = load(args.store, POOL)
    tables = {t for t, _, _ in recall}
    report = analyse(recall, pool_recall, {t: clusters["clusters"][t] for t in tables})
    report["seconds"] = costs(seconds, report["missing"])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
