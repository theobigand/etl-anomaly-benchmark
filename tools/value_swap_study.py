"""Values that are legal for their column and wrong for their row.

Protocol: docs/roadmap/VALID_VALUE_SWAP_PROTOCOL_2026-12-27.md. Exploratory, exposed tables only.

    python -m tools.value_swap_study run --group G --runs DIR... --store S
    python -m tools.value_swap_study report --store S --out FILE
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import protocol_engine as pe
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import KFold

from tools import external_generator_study as eg
from tools.knowledge_study import interval

FIT_CAP, COLUMNS, BUDGET = 5000, 8, 0.01
LEARNED = ("iforest", "knn", "autoencoder")
RULES = ("generic", "train_rules", "domain_train")
ARMS = (*((r, "rule_baseline") for r in RULES), *(("encoded", d) for d in LEARNED))


def eligible(train: pd.DataFrame) -> list[str]:
    return [
        c
        for c in train.columns
        if train[c].dtype.kind not in "iuf" and 2 <= train[c].nunique() <= 50
    ]


def swap(
    test: pd.DataFrame, train: pd.DataFrame, column: str, seed: int, count: int
) -> tuple[pd.DataFrame, list[str]]:
    """Replace ``count`` present values by another level drawn from the training frequencies."""
    rng = np.random.default_rng(seed)
    old = test[column].astype(object).to_numpy().copy()
    frequencies = train[column].astype(object).value_counts()
    present = np.flatnonzero(test[column].notna().to_numpy())
    rows = np.sort(rng.choice(present, size=min(count, len(present)), replace=False))
    for row in rows:
        other = frequencies.drop(old[row], errors="ignore")
        old[row] = rng.choice(other.index.to_numpy(), p=(other / other.sum()).to_numpy())
    out = test.copy()
    out[column] = pd.Series(old, index=test.index, name=column).astype(test[column].dtype)
    return out, [str(test.index[row]) for row in rows]


class Encoder:
    """Ordinal codes learned on the training rows; unseen and missing values are -1."""

    def __init__(self, train: pd.DataFrame) -> None:
        self.levels = {
            c: pd.Index(train[c].dropna().astype(str).unique())
            for c in train.columns
            if train[c].dtype.kind not in "iuf"
        }

    def __call__(self, frame: pd.DataFrame) -> pd.DataFrame:
        out = {}
        for c in frame.columns:
            if c in self.levels:
                codes = self.levels[c].get_indexer(frame[c].astype(str))
                out[c] = np.where(frame[c].isna(), -1, codes)
            else:
                out[c] = pd.to_numeric(frame[c], errors="coerce").to_numpy(dtype=float)
        return pd.DataFrame(out, index=frame.index)


def model(seed: int) -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(random_state=seed)


def surprise(fitted: Any, x: pd.DataFrame, y: np.ndarray) -> np.ndarray:
    """Minus the log probability of the observed code; an unknown code is maximally surprising."""
    probability = fitted.predict_proba(x)
    position = pd.Index(fitted.classes_).get_indexer(y)
    observed = np.where(position >= 0, probability[np.arange(len(y)), position], 0.0)
    return -np.log(np.clip(observed, 1e-12, 1.0))


def rank_against(reference: np.ndarray, values: np.ndarray) -> np.ndarray:
    return np.searchsorted(np.sort(reference), values, side="left") / (len(reference) + 1)


def lift(x: pd.DataFrame, y: np.ndarray, seed: int) -> float:
    wrong = 0
    for fit, hold in KFold(3, shuffle=True, random_state=seed).split(x):
        if len(np.unique(y[fit])) < 2:
            wrong += int((y[hold] != y[fit][0]).sum())
        else:
            wrong += int(
                (model(seed).fit(x.iloc[fit], y[fit]).predict(x.iloc[hold]) != y[hold]).sum()
            )
    majority = int((y != pd.Series(y).mode()[0]).sum())
    return max(0.0, 1 - wrong / majority) if majority else 0.0


def recall(scores: np.ndarray, index: pd.Index, truth: list[str]) -> float:
    series = pd.Series(scores, index=[str(i) for i in index])
    alerts = pe.us.select_alerts(series, pe.us.alert_count(len(series), BUDGET))
    return pe.us.recall_at_k(alerts, truth)


def run(group: str, directories: list[Path], store: Path) -> None:
    store.mkdir(parents=True, exist_ok=True)
    raw = eg.load(group)
    parts, summary = pe.partition_units("P-TAB", raw, pe.get_profile("registered").fractions)
    train, validation, test = parts["train"], parts["validation"], parts["test"]
    count = pe.registered_positives(summary.test_units, BUDGET, "registered")
    encode = Encoder(train)
    columns = eligible(train)
    log = store / f"runs_{group}.jsonl"
    done = set()
    if log.exists():
        done = {(r["seed"], r["column"]) for r in map(json.loads, log.read_text().splitlines())}
    for directory in directories:
        seed = eg.seeds(directory, group)
        rng = np.random.default_rng(seed)
        drawn = [columns[i] for i in sorted(rng.permutation(len(columns))[:COLUMNS])]
        if all((seed, c) in done for c in drawn):
            continue
        sample = train if len(train) <= FIT_CAP else train.sample(n=FIT_CAP, random_state=seed)
        sample_x, validation_x = encode(sample), encode(validation)
        fitted = {}
        for c in columns:
            y = sample_x[c].to_numpy()
            if len(np.unique(y)) < 2:
                continue
            m = model(seed).fit(sample_x.drop(columns=c), y)
            reference = surprise(m, validation_x.drop(columns=c), validation_x[c].to_numpy())
            fitted[c] = (m, reference)
        print(group, seed, len(fitted), "conditional models", flush=True)
        for column in drawn:
            if (seed, column) in done:
                continue
            injected, truth = swap(test, train, column, seed, count)
            x = encode(injected)
            row_score = np.zeros(len(x))
            told = None
            for c, (m, reference) in fitted.items():
                s = surprise(m, x.drop(columns=c), x[c].to_numpy())
                u = rank_against(reference, s) + 1e-9 * s
                row_score = np.maximum(row_score, u)
                if c == column:
                    told = s
            found = {
                "conditional": recall(row_score, x.index, truth),
                "told_column": None if told is None else recall(told, x.index, truth),
            }
            for arm, detector in ARMS:
                try:
                    result = eg.evaluate(
                        arm, detector, raw, seed, count, (injected, truth), operator="valid_swap"
                    )["recall"]
                except Exception as error:  # a failure stays in the denominator
                    print(group, column, arm, detector, type(error).__name__, error, flush=True)
                    result = None
                found[arm if detector == "rule_baseline" else detector] = result
            y = sample_x[column].to_numpy()
            row = {
                "group": group,
                "seeds": directory.name,
                "seed": seed,
                "column": column,
                "rows": len(truth),
                "lift": lift(sample_x.drop(columns=column), y, seed),
                "recall": found,
            }
            with log.open("a") as handle:
                handle.write(json.dumps(row) + "\n")


def band(value: float) -> str:
    return "predictable" if value >= 0.5 else "unpredictable" if value < 0.1 else "partly"


def per_table(cells: pd.DataFrame) -> pd.DataFrame:
    values = cells[["conditional", "told_column", *RULES, *LEARNED]].astype(float)
    values["learned"] = values[list(LEARNED)].fillna(0.0).mean(axis=1)
    values[[*RULES, "conditional"]] = values[[*RULES, "conditional"]].fillna(0.0)
    return values.groupby(cells["group"]).mean()


def summary_of(table: pd.DataFrame) -> dict[str, Any]:
    out: dict[str, Any] = {"tables": len(table), "recall": table.mean().to_dict()}
    if len(table) >= 3:
        for name, other in (("minus_learned", "learned"), ("minus_domain", "domain_train")):
            out[f"conditional_{name}"] = interval((table["conditional"] - table[other]).tolist())
    return out


def report(store: Path) -> dict[str, Any]:
    rows = [
        json.loads(line)
        for log in sorted(store.glob("runs_*.jsonl"))
        for line in log.read_text().splitlines()
    ]
    cells = pd.DataFrame(
        [{k: v for k, v in r.items() if k != "recall"} | r["recall"] for r in rows]
    )
    cells["band"] = cells["lift"].map(band)
    out: dict[str, Any] = {"runs": len(cells), "seeds": {}}
    for name, chosen in cells.groupby("seeds"):
        out["seeds"][name] = {"all": summary_of(per_table(chosen))} | {
            b: summary_of(per_table(part)) | {"columns": len(part)}
            for b, part in chosen.groupby("band")
        }
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mode", choices=("run", "report"))
    parser.add_argument("--runs", type=Path, nargs="+")
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--group")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if args.mode == "run":
        run(args.group, args.runs, args.store)
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report(args.store), indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
