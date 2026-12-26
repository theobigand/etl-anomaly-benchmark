"""Where the domain-rule advantage comes from: constraint source and constraint class.

Protocol: docs/roadmap/KNOWLEDGE_SOURCE_PROTOCOL_2026-12-26.md.

    PYTHONPATH=research:src:. python -m tools.knowledge_study \
        --runs DIR [DIR ...] --store DIR --out FILE
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import domain_rules as dru
import numpy as np
import pandas as pd
import protocol_engine as pe
import unit_executor as ux

from etl_benchmark.atomic import atomic_path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "verification/evidence/confirmatory_registry_2026-12-19"
VIEWS = ROOT / "data/experimental"
SIZES = (100, 500, 2000)
SEED_BOOTSTRAP = 20261226


def variants() -> list[tuple[str, tuple[str, ...]]]:
    """(source, classes scored) for every arm of the protocol."""
    every = dru.CLASSES
    out = [(source, every) for source in ("full", "train", *(f"train_{n}" for n in SIZES))]
    for source in ("full", "train"):
        for name in every:
            out.append((source, (name,)))
            out.append((source, tuple(c for c in every if c != name)))
    return out


def evaluate(config: dict[str, Any], raw: pd.DataFrame, source: str, classes: tuple[str, ...]):
    """One run of the engine with the constraint table and classes replaced."""
    seen: dict[str, float] = {}
    original = pe._tabular_rule_scores

    def scores(rule_set: str, fit_part: Any, injected: pd.DataFrame, domain: pd.DataFrame):
        if source.startswith("train"):
            domain = fit_part
            if source != "train":
                n = min(int(source.removeprefix("train_")), len(fit_part))
                domain = fit_part.sample(n=n, random_state=config["seed"])
        violations = dru.DomainOracleRules(domain).fit().violations(injected)
        total = sum(violations[name] for name in classes)
        seen["flagged"] = total > 0
        seen["index"] = [str(i) for i in injected.index]
        return pd.Series(np.asarray(total, dtype=float), index=seen["index"])

    pe._tabular_rule_scores = scores
    try:
        result = pe.evaluate_data(
            "P-TAB",
            raw,
            seed=config["seed"],
            faults=config["faults"],
            budget=config["budget"],
            use_rule_baseline=True,
            operator=config["operator"],
            severity=config["severity"],
            rule_set="domain_oracle",
        )
    finally:
        pe._tabular_rule_scores = original
    faulty = set(result["detail"]["truth"])
    healthy = [f for i, f in zip(seen["index"], seen["flagged"], strict=True) if i not in faulty]
    return result["recall_at_k"], float(np.mean(healthy))


def stored_runs(directory: Path) -> list[dict[str, Any]]:
    """Configuration and stored recall (None when the fault did not apply) of every planned run."""
    out: dict[str, dict[str, Any]] = {}
    for log in sorted(directory.glob("attempts*.jsonl")):
        for line in log.read_text().splitlines():
            entry = json.loads(line)
            digest, config = entry["digest"], entry["config"]
            result = directory / digest[:16] / "result.json"
            recall = None
            if entry["status"] == "completed":
                recall = json.loads(result.read_text())["recall_at_k"]
            out[digest] = {"config": config, "recall": recall, "status": entry["status"]}
    return list(out.values())


def interval(values: list[float]) -> dict[str, float]:
    """Mean over tables with a 90% cluster-bootstrap interval."""
    array = np.asarray(values)
    draws = np.random.default_rng(SEED_BOOTSTRAP).integers(0, len(array), (10_000, len(array)))
    low, high = np.quantile(array[draws].mean(axis=1), [0.05, 0.95])
    return {"mean": float(array.mean()), "lo90": float(low), "hi90": float(high), "n": len(array)}


def summarise(rows: list[dict[str, Any]], encoded: dict[tuple[str, str], float]) -> dict[str, Any]:
    frame = pd.DataFrame(rows)
    frame["arm"] = frame["source"] + "|" + frame["classes"]
    table = frame.groupby(["arm", "group"])[["recall", "healthy_flagged"]].mean()
    arms = {
        arm: {k: float(v) for k, v in table.loc[arm].mean().items()}
        for arm in table.index.get_level_values(0).unique()
    }
    recall = table["recall"].unstack("group")
    groups = sorted(recall.columns)
    pairs = frame[["group", "operator"]].drop_duplicates().itertuples(index=False)
    by_table: dict[str, list[float]] = {}
    for group, operator in pairs:
        by_table.setdefault(group, []).append(encoded[group, operator])
    every = "+".join(dru.CLASSES)

    def diff(first: str, second: str) -> dict[str, float]:
        return interval([recall.loc[first, g] - recall.loc[second, g] for g in groups])

    contrasts = {
        "full_minus_train": diff(f"full|{every}", f"train|{every}"),
        "full_minus_encoded": interval(
            [recall.loc[f"full|{every}", g] - np.mean(by_table[g]) for g in groups]
        ),
        "train_minus_encoded": interval(
            [recall.loc[f"train|{every}", g] - np.mean(by_table[g]) for g in groups]
        ),
    }
    for n in SIZES:
        contrasts[f"train_minus_train_{n}"] = diff(f"train|{every}", f"train_{n}|{every}")
    for source in ("full", "train"):
        for name in dru.CLASSES:
            left = "+".join(c for c in dru.CLASSES if c != name)
            contrasts[f"{source}_loss_without_{name}"] = diff(
                f"{source}|{every}", f"{source}|{left}"
            )
    return {"arms": arms, "contrasts": contrasts}


def study(directory: Path, store: Path) -> dict[str, Any]:
    planned = stored_runs(directory)
    oracle = [r for r in planned if r["config"].get("rule_set") == "domain_oracle"]
    encoded_runs: dict[tuple[str, str], list[float]] = {}
    for run in planned:
        config = run["config"]
        if config.get("representation") == "encoded" and run["status"] == "completed":
            key = (config["groups"][0], config["operator"])
            encoded_runs.setdefault(key, []).append(run["recall"])
    encoded = {key: float(np.mean(v)) for key, v in encoded_runs.items()}
    tables: dict[str, pd.DataFrame] = {}
    rows, skipped = [], []
    for run in oracle:
        config = run["config"]
        group = config["groups"][0]
        if run["recall"] is None:
            skipped.append({"group": group, "operator": config["operator"]})
            continue
        if group not in tables:
            tables[group] = ux.load_real("P-TAB", group, config["category"], EVIDENCE, VIEWS)[0]
        for source, classes in variants():
            recall, flagged = evaluate(config, tables[group], source, classes)
            if source == "full" and classes == dru.CLASSES and recall != run["recall"]:
                raise SystemExit(f"reproduction gate failed: {group} {config['operator']}")
            rows.append(
                {
                    "group": group,
                    "operator": config["operator"],
                    "source": source,
                    "classes": "+".join(classes),
                    "recall": recall,
                    "healthy_flagged": flagged,
                }
            )
        print(group, config["operator"], flush=True)
    with atomic_path(store / f"{directory.name}_rows.csv") as temporary:
        pd.DataFrame(rows).to_csv(temporary, index=False)
    return {
        "runs": directory.name,
        "reproduced": len(rows) // len(variants()),
        "not_applicable": skipped,
        **summarise(rows, encoded),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=Path, nargs="+", required=True)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    args.store.mkdir(parents=True, exist_ok=True)
    report = {"studies": [study(directory, args.store) for directory in args.runs]}
    with atomic_path(args.out) as temporary:
        Path(temporary).write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
