"""Separate rule and model alert channels at a fixed budget (issue #524).

Protocol: docs/roadmap/ALERT_CHANNELS_PROTOCOL_2026-12-26.md.

    PYTHONPATH=research:. python -m tools.alert_channels score --retained DIR --store DIR
    PYTHONPATH=research:. python -m tools.alert_channels report ... --out FILE
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
import warnings
from pathlib import Path
from typing import Any

import batch_statistics as bs
import numpy as np
import pipeline_batch as pb
import registry_units as ru

from etl_benchmark.atomic import atomic_path
from tools import hybrid_followup as hf
from tools import hybrid_pilot as pilot

BUDGETS = (0.05, 0.10)
MODELS = ("isolation_forest", "knn")
RULES = "constraint_rules"
ALONE = (RULES, "distribution_distance", *MODELS)
SEED = 42


def cutoff(clean: np.ndarray, k: int) -> float:
    """At most ``k`` clean scores lie strictly above the returned value."""
    return float(np.sort(clean)[::-1][k]) if k < len(clean) else -math.inf


def split(
    rules_clean: np.ndarray,
    model_clean: np.ndarray,
    faulted: list[tuple[np.ndarray, np.ndarray, np.ndarray]],
    budget: int,
) -> tuple[int, int]:
    """(rules, model) alert counts: union within budget, best mean validation recall."""
    best, chosen = None, (0, 0)
    for k_rules in range(budget + 1):
        cut_rules = cutoff(rules_clean, k_rules)
        for k_model in range(budget + 1):
            cut_model = cutoff(model_clean, k_model)
            used = int(((rules_clean > cut_rules) | (model_clean > cut_model)).sum())
            if used > budget:
                continue
            found = [
                float(((r > cut_rules) | (m > cut_model))[faulty].mean())
                for r, m, faulty in faulted
            ]
            key = (round(float(np.mean(found)), 12), -used, k_rules)
            if best is None or key > best:
                best, chosen = key, (k_rules, k_model)
    return chosen


def score_validation(table: Any, arm: str, held: dict[str, Any]) -> dict[str, Any]:
    """Scores of faulted validation loads; refuses a cluster whose clean scores moved."""
    warnings.filterwarnings("ignore")
    clean = hf.make_loads(table, arm)
    ref_idx, val_idx, _ = pb.split_batches(len(clean))
    ref = pb.Reference([clean[i] for i in ref_idx])
    val_raw = pb.profile_stream(ref, [clean[i] for i in val_idx], clean[val_idx[0] - 1])
    cache: dict[int, dict] = {}
    seconds: dict[str, float] = {}
    cells, fit_seconds, scored = [], 0.0, 0
    for seed, stored in held["per_seed"].items():
        clock = time.perf_counter()
        fitted = pb.fit_learned(ref, int(seed), ("knn", "isolation_forest"))
        fit_seconds += time.perf_counter() - clock
        for name, values in pilot.scores_of(ref, val_raw, fitted, int(seed), {}).items():
            if not np.allclose(values, stored["validation"][name], rtol=0, atol=1e-9):
                raise ValueError(f"clean validation scores of {name}, seed {seed}, differ")
        for mechanism in pilot.FAULTS:
            for level in pb.LEVELS:
                rng = np.random.default_rng([int(seed), pilot.FAULTS.index(mechanism), level, 1])
                loads, faulty = pilot.stream(clean, val_idx, mechanism, level, rng, ref, [])
                changed = np.array([not loads[p].equals(clean[i]) for p, i in enumerate(val_idx)])
                raw = hf.profiles(ref, loads, clean, val_idx[0], cache)
                found = pilot.scores_of(ref, raw, fitted, int(seed), seconds)
                scored += len(loads)
                cells.append(
                    {
                        "seed": int(seed),
                        "mechanism": mechanism,
                        "level": level,
                        "effective": np.flatnonzero(faulty & changed).tolist(),
                        "scores": {k: v.tolist() for k, v in found.items()},
                    }
                )
    return {
        "cells": cells,
        "seconds_per_load": {k: v / scored for k, v in seconds.items()},
        "fit_seconds_per_seed": fit_seconds / len(held["per_seed"]),
    }


def _mask(positions: list[int], size: int) -> np.ndarray:
    out = np.zeros(size, dtype=bool)
    out[positions] = True
    return out


def cluster_rows(held: dict[str, Any], validation: dict[str, Any]) -> list[dict[str, Any]]:
    """One row per seed, test cell, budget and policy."""
    rows = []
    size = held["batches"]["test"]
    for seed, stored in held["per_seed"].items():
        clean = {k: np.asarray(v) for k, v in stored["validation"].items()}
        n = len(clean[RULES])
        faulted = [
            (c["mechanism"], {k: np.asarray(v) for k, v in c["scores"].items()},
             _mask(c["effective"], n))
            for c in validation["cells"]
            if str(c["seed"]) == seed and c["effective"]
        ]  # fmt: skip
        cells = [c for c in held["cells"] if str(c["seed"]) == seed]
        for budget in BUDGETS:
            k = math.floor(budget * n + 1e-9)
            chosen: dict[tuple[str, str | None], tuple[int, int]] = {}
            for model in MODELS:
                for left_out in (None, *pilot.FAULTS):
                    chosen[model, left_out] = split(
                        clean[RULES],
                        clean[model],
                        [(s[RULES], s[model], f) for m, s, f in faulted if m != left_out],
                        k,
                    )
            for cell in cells:
                test = {k_: np.asarray(v) for k_, v in cell["scores"].items()}
                faulty = _mask(cell["effective"], size)
                if not faulty.any() or faulty.all():
                    continue
                flags: dict[str, tuple[np.ndarray, np.ndarray | None, tuple | None]] = {
                    name: (test[name] > cutoff(clean[name], k), None, None) for name in ALONE
                }
                p = hf.hp.conformal_p
                for name, stages in hf.hp.HYBRIDS.items():
                    values = p([clean[s] for s in stages], [test[s] for s in stages])
                    flags[name] = (values <= budget, None, None)
                for model in MODELS:
                    for label, left_out in (
                        ("channels", None),
                        ("channels_lomo", cell["mechanism"]),
                    ):
                        k_rules, k_model = chosen[model, left_out]
                        by_rules = test[RULES] > cutoff(clean[RULES], k_rules)
                        by_model = test[model] > cutoff(clean[model], k_model)
                        flags[f"{label}_{model}"] = (
                            by_rules | by_model,
                            (by_rules, by_model),
                            (k_rules, k_model),
                        )
                reference = flags[RULES][0]
                for policy, (flag, parts, counts) in flags.items():
                    row = {
                        "seed": int(seed),
                        "mechanism": cell["mechanism"],
                        "level": cell["level"],
                        "budget": budget,
                        "policy": policy,
                        "recall": float(flag[faulty].mean()),
                        "false_alert_rate": float(flag[~faulty].mean()),
                        "found_not_by_rules": float((flag & ~reference)[faulty].mean()),
                        "lost_from_rules": float((reference & ~flag)[faulty].mean()),
                    }
                    if parts is not None:
                        by_rules, by_model = parts
                        row |= {
                            "rules_only": float((by_rules & ~by_model)[faulty].mean()),
                            "model_only": float((by_model & ~by_rules)[faulty].mean()),
                            "both": float((by_rules & by_model)[faulty].mean()),
                            "model_share": counts[1] / max(1, sum(counts)),
                        }
                    rows.append(row)
    return rows


def interval(values: list[float], names: list[str]) -> dict[str, float]:
    found = bs.cluster_bootstrap(np.asarray(values), names, SEED)
    return {k: found[k] for k in ("mean", "low", "high", "clusters")}


def summarise(rows: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    """Means over clusters and paired differences from rules alone, overall and by mechanism."""
    names = sorted(rows)
    out = []
    for budget in BUDGETS:
        for mechanism in (None, *pilot.FAULTS):
            chosen = {
                c: [
                    r
                    for r in rows[c]
                    if r["budget"] == budget and mechanism in (None, r["mechanism"])
                ]
                for c in names
            }
            present = [c for c in names if chosen[c]]
            if len(present) < 2:
                continue
            means: dict[str, dict[str, dict[str, float]]] = {}
            for c in present:
                for r in chosen[c]:
                    bucket = means.setdefault(r["policy"], {}).setdefault(c, {})
                    for metric, value in r.items():
                        if metric not in ("seed", "mechanism", "level", "budget", "policy"):
                            bucket.setdefault(metric, []).append(value)
            for policy, by_cluster in sorted(means.items()):
                row: dict[str, Any] = {
                    "budget": budget,
                    "mechanism": mechanism or "all",
                    "policy": policy,
                }
                for metric in by_cluster[present[0]]:
                    row[metric] = interval(
                        [float(np.mean(by_cluster[c][metric])) for c in present], present
                    )
                for metric in ("recall", "false_alert_rate"):
                    row[f"{metric}_minus_rules"] = interval(
                        [
                            float(np.mean(by_cluster[c][metric]))
                            - float(np.mean(means[RULES][c][metric]))
                            for c in present
                        ],
                        present,
                    )
                out.append(row)
    return out


def by_dataset(rows: dict[str, list[dict[str, Any]]]) -> dict[str, dict[str, list[float]]]:
    """Per cluster and ``budget|policy``: mean recall and false-alert rate."""
    out: dict[str, dict[str, list[float]]] = {}
    for cluster, found in rows.items():
        cells: dict[str, list] = {}
        for r in found:
            key = f"{r['budget']}|{r['policy']}"
            cells.setdefault(key, []).append((r["recall"], r["false_alert_rate"]))
        out[cluster] = {k: np.mean(v, axis=0).tolist() for k, v in cells.items()}
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("score", "report"))
    parser.add_argument("--retained", type=Path, required=True)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--views", type=Path, default=Path("data/experimental"))
    parser.add_argument("--arms", nargs="+", default=list(hf.ARMS))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    audit = json.loads((ru.EVIDENCE / "batch_eligibility.json").read_text())["groups"]
    record = json.loads((hf.EVIDENCE / "authorization.json").read_text())
    report: dict[str, Any] = {}
    for arm in args.arms:
        target = args.store / arm
        target.mkdir(parents=True, exist_ok=True)
        allowed = record["pilot_groups" if arm == "replay" else "long_groups"]
        rows, costs, failed = {}, {}, {}
        for group in allowed:  # exactly the groups of the registered earlier study
            stem = group.replace(":", "_")
            held = json.loads((args.retained / arm / f"{stem}.json").read_text())
            path = target / f"{stem}.json"
            if "error" in held:
                failed[group] = held["error"]
                continue
            if args.command == "score" and not path.exists():
                clock = time.perf_counter()
                try:
                    table, _ = ru.load_group(group, audit[group], args.views)
                    result = score_validation(table, arm, held)
                except Exception as error:  # a failed cluster stays listed
                    result = {"error": f"{type(error).__name__}: {error}"}
                with atomic_path(path) as partial:
                    partial.write_text(json.dumps(result, sort_keys=True) + "\n")
                print(arm, group, round(time.perf_counter() - clock), flush=True)
            if args.command == "report":
                validation = json.loads(path.read_text())
                if "error" in validation:
                    failed[group] = validation["error"]
                    continue
                rows[group] = cluster_rows(held, validation)
                costs[group] = {
                    k: validation[k] for k in ("seconds_per_load", "fit_seconds_per_seed")
                }
        if args.command == "report":
            report[arm] = {
                "failed": failed,
                "costs": costs,
                "by_dataset": by_dataset(rows),
                "summary": summarise(rows),
            }
    if args.command == "report":
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
