"""Combine stored detector scores (COMBINATION_PROTOCOL_2026-12-24). Post hoc, no refit.

    PYTHONPATH=research:. python tools/combination_study.py --ledger CSV --store DIR \
        --descriptors JSON --output JSON
"""

from __future__ import annotations

import argparse
import json
import math
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import combination as cb
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from tools import performance_map as pm
from tools import selection_poc as sp

RULES_METHOD = "rules:train_constraints"
BUDGET = 0.01
MEASURES = ("auroc", "average_precision", "recall", "false_alerts")
KEYS = ["cluster", "group", "operator", "severity", "seed"]
FIXED = ("knn", "mean_rank", "best_fixed_other_curators", "selector")


def measures(label: np.ndarray, score: np.ndarray) -> dict[str, float]:
    k = max(1, math.ceil(BUDGET * len(label)))
    top = np.argsort(-np.nan_to_num(score, nan=-np.inf), kind="stable")[:k]
    hit = int(label[top].sum())
    filled = np.nan_to_num(score, nan=np.nanmin(score) - 1)
    return {
        "auroc": float(roc_auc_score(label, filled)),
        "average_precision": float(average_precision_score(label, filled)),
        "recall": hit / int(label.sum()),
        "false_alerts": (k - hit) / int((~label).sum()),
    }


def block(job: tuple[dict[str, Any], dict[str, tuple[str, float]]]) -> dict[str, Any]:
    """One (dataset, mechanism, severity, seed): every policy on the same stored rows."""
    key, members = job
    scores, truths = {}, []
    for method, (folder, _) in members.items():
        run = Path(folder)
        truths.append(frozenset(json.loads((run / "ground_truth.json").read_text())["truth"]))
        table = pd.read_csv(run / "scores.csv", dtype={"unit": str}).set_index("unit")["score"]
        scores[method] = table
    units = scores[pm.CORE[0]].index
    if len(set(truths)) != 1 or any(set(s.index) != set(units) for s in scores.values()):
        return key | {"error": "members disagree on truth or units"}
    label = np.array([u in truths[0] for u in units])
    if not label.any() or label.all():
        return key | {"error": "one class only"}
    frame = pd.DataFrame({m: s.reindex(units) for m, s in scores.items()})
    core = frame[list(pm.CORE)]
    found = {m: measures(label, core[m].to_numpy(dtype=float)) for m in pm.CORE}
    for rule in cb.RULES:
        found[rule] = measures(label, cb.combine(core, rule).to_numpy())
    if RULES_METHOD in frame:
        found["rule_then_knn"] = measures(
            label, cb.screened(frame[RULES_METHOD], frame["knn"]).to_numpy()
        )
    seconds = sum(members[m][1] for m in pm.CORE)
    return key | {"found": found, "seconds": seconds, "knn_seconds": members["knn"][1]}


def jobs(ledger: pd.DataFrame, store: Path) -> tuple[list[tuple], dict[str, int]]:
    runs = pm.base_runs(ledger)
    runs = runs[runs["operator"].isin(pm.BREADTH_MECHANISMS)]
    runs = runs[runs["method"].isin((*pm.CORE, RULES_METHOD))]
    runs = runs.sort_values(["directory", "run"]).drop_duplicates([*KEYS, "method"])
    out, incomplete = [], 0
    for found, part in runs.groupby(KEYS):
        members = {
            r.method: (str(store / r.directory / r.run), float(r.seconds or 0.0))
            for r in part.itertuples()
        }
        if set(pm.CORE) <= set(members):
            out.append((dict(zip(KEYS, found, strict=True)), members))
        else:
            incomplete += 1
    return out, {"blocks": len(out), "blocks_missing_a_member": incomplete}


def per_cluster(blocks: list[dict[str, Any]]) -> pd.DataFrame:
    """One row per (cluster, policy): runs averaged within a mechanism, then over mechanisms."""
    rows = [
        {"cluster": b["cluster"], "operator": b["operator"], "policy": policy, **values}
        for b in blocks
        for policy, values in b["found"].items()
    ]
    table = pd.DataFrame(rows)
    by_mechanism = table.groupby(["cluster", "policy", "operator"])[list(MEASURES)].mean()
    return by_mechanism.groupby(level=["cluster", "policy"]).mean().reset_index()


def add_choices(table: pd.DataFrame, curator: pd.Series, chosen: pd.DataFrame) -> pd.DataFrame:
    """The best fixed member of other curators, the existing selector and the labelled bound."""
    indexed = table.set_index(["cluster", "policy"])
    auroc = indexed["auroc"].unstack("policy")[list(pm.CORE)]
    extra = []
    for cluster in auroc.index:
        others = auroc[curator.loc[auroc.index] != curator.loc[cluster]]
        picks = {
            "best_fixed_other_curators": others.mean().idxmax(),
            "best_member_with_labels": auroc.loc[cluster].idxmax(),
        }
        if cluster in chosen.index:
            picks["selector"] = chosen.loc[cluster, "choice"]
        for name, member in picks.items():
            extra.append(
                {"cluster": cluster, "policy": name, **indexed.loc[(cluster, member)].to_dict()}
            )
    return pd.concat([table, pd.DataFrame(extra)], ignore_index=True)


def report(table: pd.DataFrame, curator: pd.Series) -> dict[str, Any]:
    wide = {m: table.pivot(index="cluster", columns="policy", values=m) for m in MEASURES}
    bound = wide["auroc"]["best_member_with_labels"]
    policies = {}
    for name in wide["auroc"].columns:
        have = wide["auroc"][name].dropna().index
        row: dict[str, Any] = {m: pm.interval(wide[m].loc[have, name].to_numpy()) for m in MEASURES}
        row["regret_auroc"] = pm.interval(
            (bound.loc[have] - wide["auroc"].loc[have, name]).to_numpy()
        )
        for base in FIXED:
            for m in ("auroc", "average_precision"):
                gap = (wide[m][name] - wide[m][base]).dropna()
                row[f"{m}_minus_{base}"] = pm.interval(gap.to_numpy())
        policies[name] = row
    return {
        "status": "exploratory, post hoc, injected faults; protocol of 2026-12-23",
        "budget": BUDGET,
        "clusters": int(len(wide["auroc"])),
        "curators": int(curator.loc[wide["auroc"].index].nunique()),
        "policies": policies,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--descriptors", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args(argv)
    ledger = pd.read_csv(args.ledger, low_memory=False)
    todo, counts = jobs(ledger, args.store)
    with ProcessPoolExecutor(args.workers) as pool:
        blocks = list(pool.map(block, todo, chunksize=10))
    good = [b for b in blocks if "found" in b]
    table = per_cluster(good)
    runs = pm.base_runs(ledger)
    curator = runs.groupby("cluster")["curator"].first()
    described = json.loads(args.descriptors.read_text())["descriptors"]
    wide = sp.mean_by_method(sp.complete_table(pm.per_cluster(runs)))
    properties = pm.cluster_descriptors(runs, described).reindex(wide.index)
    chosen = sp.select(wide, properties[list(sp.dd.NAMES)], curator.loc[wide.index])
    out = report(add_choices(table, curator, chosen), curator)
    out |= counts | {"blocks_refused": len(blocks) - len(good)}
    out["seconds"] = {
        "all_members": float(np.mean([b["seconds"] for b in good])),
        "knn": float(np.mean([b["knn_seconds"] for b in good])),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: out[k] for k in ("blocks", "blocks_refused", "clusters", "curators")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
