"""Hybrid load pipelines and second batch injectors on the exposed batch-pilot clusters.

    PYTHONPATH=research:. python tools/hybrid_pilot.py run --store DIR --views DIR [--groups ...]
    PYTHONPATH=research:. python tools/hybrid_pilot.py report --store DIR --output JSON

Protocol: docs/roadmap/TEMPORAL_QUALITY_HYBRID_PROTOCOL_2026-12-23.md. One file per cluster holds
the score of every stage and hybrid on the same loads; a rerun skips finished clusters.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import warnings
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import alternative_injectors as ai
import hybrid_pipeline as hp
import numpy as np
import pipeline_batch as pb
import registry_units as ru
from sklearn.metrics import average_precision_score, roc_auc_score

from etl_benchmark.atomic import atomic_path
from tools import natural_analysis as na

EVIDENCE = Path("verification/evidence/hybrid-batch-2026-12-23")
STEP = "hybrid-pilot-2026-12-23"
STAGES = ("constraint_rules", "distribution_distance", "knn", "isolation_forest")
METHODS = (*STAGES, *hp.HYBRIDS)
BUDGETS = (0.05, 0.10)
FAULTS = (*pb.MECHANISMS, *ai.MECHANISMS)


def stream(clean, test_idx, mechanism, level, rng, ref, rejected):
    """The test loads with the registered share faulted by one mechanism, and the truth."""
    if mechanism in pb.MECHANISMS:
        return pb.deliver(clean, test_idx, mechanism, level, rng, ref, rejected=rejected)
    faulty = np.zeros(len(test_idx), dtype=bool)
    faulty[pb.draw(rng, len(test_idx), max(1, int(round(pb.FAULT_SHARE * len(test_idx)))))] = True
    out = []
    for position, i in enumerate(test_idx):
        batch = clean[i]
        if faulty[position]:
            try:
                batch = ai.apply(batch, mechanism, level, rng, pb.TIME)
                failed = ai.validate(clean[i], batch, mechanism, level, pb.TIME)
            except ai.Ineffective as error:
                failed = [str(error)]
            if failed:  # an ineffective load is not a fault: it is counted and left clean
                rejected.append({"mechanism": mechanism, "level": level, "failed": failed})
                batch, faulty[position] = clean[i], False
        out.append(batch)
    return out, faulty


def scores_of(ref, raw, fitted, seed, seconds) -> dict[str, np.ndarray]:
    out = {}
    for name in STAGES:
        clock = time.perf_counter()
        out[name] = pb.detector_scores(name, ref, raw, fitted, seed)
        seconds[name] = seconds.get(name, 0.0) + time.perf_counter() - clock
    return out


def run_table(table, seeds: Sequence[int] = pb.SEEDS) -> dict[str, Any]:
    warnings.filterwarnings("ignore")
    clean = pb.make_batches(table)
    ref_idx, val_idx, test_idx = pb.split_batches(len(clean))
    ref = pb.Reference([clean[i] for i in ref_idx])
    val_raw = pb.profile_stream(ref, [clean[i] for i in val_idx], clean[val_idx[0] - 1])
    seconds: dict[str, float] = {}
    rows, rejected = [], []
    for seed in seeds:
        fitted = pb.fit_learned(ref, seed, ("knn", "isolation_forest"))
        val = scores_of(ref, val_raw, fitted, seed, seconds)
        for name, stages in hp.HYBRIDS.items():
            val[name] = hp.combine([val[s] for s in stages], [val[s] for s in stages])
        for mechanism in FAULTS:
            for level in pb.LEVELS:
                rng = np.random.default_rng([seed, FAULTS.index(mechanism), level])
                loads, faulty = stream(clean, test_idx, mechanism, level, rng, ref, rejected)
                raw = pb.profile_stream(ref, loads, clean[test_idx[0] - 1])
                found = scores_of(ref, raw, fitted, seed, seconds)
                for name, stages in hp.HYBRIDS.items():
                    found[name] = hp.combine([val[s] for s in stages], [found[s] for s in stages])
                if not faulty.any():
                    continue
                for budget in BUDGETS:
                    flags = {m: hp.alerts(val[m], found[m], budget) for m in METHODS}
                    for method in METHODS:
                        only = None
                        if method in STAGES:
                            others = np.any([flags[s] for s in STAGES if s != method], axis=0)
                            only = float((flags[method] & ~others)[faulty].mean())
                        rows.append(
                            {
                                "seed": seed,
                                "mechanism": mechanism,
                                "level": level,
                                "budget": budget,
                                "method": method,
                                "roc_auc": float(roc_auc_score(faulty, found[method])),
                                "ap": float(average_precision_score(faulty, found[method])),
                                "recall": float(flags[method][faulty].mean()),
                                "false_alert_rate": float(flags[method][~faulty].mean()),
                                "only_this_stage": only,
                            }
                        )
    return {
        "batches": {"reference": len(ref_idx), "validation": len(val_idx), "test": len(test_idx)},
        "seconds": seconds,
        "rejected": rejected,
        "rows": rows,
    }


def report(store: Path) -> dict[str, Any]:
    import pandas as pd

    found = {p.stem: json.loads(p.read_text()) for p in sorted(store.glob("*.json"))}
    table = pd.DataFrame(
        [row | {"cluster": name} for name, part in found.items() for row in part.get("rows", [])]
    )
    metrics = ["roc_auc", "ap", "recall", "false_alert_rate", "only_this_stage"]
    per = table.groupby(["budget", "method", "cluster"])[metrics].mean()
    cells = per.groupby(level=[0, 1]).mean().reset_index()
    primary = []
    for budget in BUDGETS:
        for name, stages in hp.HYBRIDS.items():
            for stage in stages:
                row = {"budget": budget, "hybrid": name, "against": stage}
                for metric in ("roc_auc", "ap", "recall", "false_alert_rate"):
                    gap = per.loc[(budget, name), metric] - per.loc[(budget, stage), metric]
                    row[metric] = na.unit_interval(gap)
                primary.append(row)
    by_mechanism = (
        table[table["budget"] == BUDGETS[0]]
        .groupby(["method", "mechanism", "level", "cluster"])[["roc_auc", "recall"]]
        .mean()
        .groupby(level=[0, 1, 2])
        .mean()
        .reset_index()
    )
    cell = (
        table[table["budget"] == BUDGETS[0]]
        .groupby(["method", "mechanism", "level", "cluster"])[["roc_auc", "recall"]]
        .mean()
    )
    second = []
    for name, (first, _) in ai.MECHANISMS.items():
        for method in METHODS:
            for level in pb.LEVELS:
                row = {"second": name, "first": first, "method": method, "level": level}
                for metric in ("roc_auc", "recall"):
                    gap = cell.loc[(method, name, level), metric]
                    gap = gap - cell.loc[(method, first, level), metric]
                    row[metric] = na.unit_interval(gap)
                second.append(row)
    seconds = {
        s: float(np.mean([p["seconds"][s] for p in found.values() if "seconds" in p]))
        for s in STAGES
    }
    return {
        "status": "exploratory, exposed pilot clusters; injected faults",
        "clusters": len(table["cluster"].unique()),
        "failed_clusters": {n: p["error"] for n, p in found.items() if "error" in p},
        "rejected_injections": sum(len(p.get("rejected", [])) for p in found.values()),
        "stage_seconds_per_cluster": seconds,
        "cells": cells.to_dict("records"),
        "primary": primary,
        "second_against_first": second,
        "by_mechanism": by_mechanism.to_dict("records"),
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("run", "report"))
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--views", type=Path, default=Path("data/experimental"))
    parser.add_argument("--groups", nargs="*")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    if args.command == "report":
        text = json.dumps(report(args.store), indent=1, default=float)
        args.output.write_text(text.replace("NaN", "null") + "\n")
        return 0
    record = EVIDENCE / "authorization.json"
    groups = args.groups or json.loads(record.read_text())["groups"]
    ru.check_authorization(record, STEP, groups)
    audit = json.loads((ru.EVIDENCE / "batch_eligibility.json").read_text())["groups"]
    args.store.mkdir(parents=True, exist_ok=True)
    for group in groups:
        path = args.store / f"{group.replace(':', '_')}.json"
        if path.exists():
            continue
        try:
            table, info = ru.load_group(group, audit[group], args.views)
            result = {"id": group, **info, **run_table(table)}
        except Exception as error:  # a failed cluster stays in the denominator
            result = {"id": group, "error": f"{type(error).__name__}: {error}"}
        with atomic_path(path) as partial:
            partial.write_text(json.dumps(result, sort_keys=True) + "\n")
        print(group, "failed" if "error" in result else "done", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
