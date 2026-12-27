"""The four-condition comparison with faults from a library written by others (issue #538).

Protocol: docs/roadmap/EXTERNAL_GENERATOR_PROTOCOL_2026-12-27.md. One process per table; runs
append to STORE and are skipped when already there.

    PYTHONPATH=research:src:. python -m tools.external_generator_study run --group G \\
        --runs DIR... --store STORE --generator-python PATH
    PYTHONPATH=research:src:. python -m tools.external_generator_study report \\
        --runs DIR... --store STORE --out FILE
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import domain_rules as dru
import numpy as np
import pandas as pd
import protocol_engine as pe
import unit_executor as ux

from tools.knowledge_study import EVIDENCE, VIEWS, interval, stored_runs

GENERATOR = Path(__file__).with_name("external_generator") / "generate.py"
LEARNED = ("iforest", "knn", "autoencoder")
RULES = {
    "generic": "ge_generic",
    "train_rules": "train_constraints",
    "domain_full": "domain_oracle",
    "domain_train": "domain_oracle",
}
ARMS = (
    *((name, "rule_baseline") for name in RULES),
    *((rep, d) for rep in ("numeric_only", "encoded") for d in LEARNED),
)
KINDS = {
    "numeric": ("AddDelta", "Outlier", "WrongUnit"),
    "text": ("CategorySwap", "Extraneous", "Mojibake", "Replace", "Typo"),
    "missing": ("MissingValue",),
}
INTERNAL_KINDS = {
    "numeric": ("scale", "shift"),
    "text": ("invalid_category", "malformed_format"),
    "missing": ("disguised_missing",),
}
CONTRASTS = {
    "encoded_minus_numeric": ("encoded", "numeric_only"),
    "encoded_minus_generic": ("encoded", "generic"),
    "domain_full_minus_generic": ("domain_full", "generic"),
    "domain_train_minus_encoded": ("domain_train", "encoded"),
}


def payload(test: pd.DataFrame, seed: int, count: int) -> dict[str, Any]:
    columns = []
    for name in test.columns:
        series = test[name]
        kind = {"i": "int", "u": "int", "f": "float"}.get(series.dtype.kind, "text")
        values = [None if pd.isna(v) else v for v in series.astype(object).tolist()]
        columns.append({"name": str(name), "kind": kind, "values": values})
    return {"seed": seed, "count": count, "columns": columns}


def same(a: Any, b: Any) -> bool:
    return (pd.isna(a) and pd.isna(b)) or (not pd.isna(a) and not pd.isna(b) and a == b)


def apply(test: pd.DataFrame, entry: dict[str, Any]) -> tuple[pd.DataFrame, list[str]]:
    """The library's values in its masked cells only; the labels are the rows that changed."""
    column = entry["column"]
    old = test[column].astype(object).to_numpy()
    changed = [
        (row, value)
        for row, value in zip(entry.get("rows", []), entry.get("values", []), strict=True)
        if not same(old[row], np.nan if value is None else value)
    ]
    out = test.copy()
    if changed:
        values = old.copy()
        for row, value in changed:
            values[row] = np.nan if value is None else value
        # back to the narrowest type pandas reads from the values, as a reloaded table would
        out[column] = pd.Series(values, index=test.index, name=column).infer_objects()
    return out, [str(test.index[row]) for row, _ in changed]


def evaluate(
    arm: str,
    detector: str,
    raw: pd.DataFrame,
    seed: int,
    faults: int,
    injection: tuple[pd.DataFrame, list[str]] | None,
    operator: str = "external",
    severity: float = 0.0,
) -> dict[str, Any]:
    """One engine run; ``injection`` replaces the engine's own fault when given."""
    originals = pe._inject_test, pe._validate_injection, pe._tabular_rule_scores
    rule = detector == "rule_baseline"

    def rule_scores(rule_set: str, fit_part: Any, injected: Any, domain: Any) -> pd.Series:
        return originals[2](
            rule_set, fit_part, injected, fit_part if arm == "domain_train" else domain
        )

    if injection is not None:
        pe._inject_test = lambda *_: (injection[0].copy(), list(injection[1]))
        pe._validate_injection = lambda *_: None
    pe._tabular_rule_scores = rule_scores
    cap = {} if arm.startswith("domain") else {"fit_cap": 5000}
    try:
        result = pe.evaluate_data(
            "P-TAB",
            raw,
            None if rule else ux.make_detector(detector, seed),
            seed=seed,
            faults=faults,
            budget=0.01,
            use_rule_baseline=rule,
            operator=operator,
            severity=severity,
            representation="typed" if rule else arm,
            rule_set=RULES[arm] if rule else "train_constraints",
            **cap,
        )
    finally:
        pe._inject_test, pe._validate_injection, pe._tabular_rule_scores = originals
    return {"recall": result["recall_at_k"], "positives": result["positives"]}


def seeds(directory: Path, group: str) -> int:
    found = {
        r["config"]["seed"] for r in stored_runs(directory) if r["config"]["groups"][0] == group
    }
    (seed,) = found
    return seed


def load(group: str) -> pd.DataFrame:
    return ux.load_real("P-TAB", group, "C2a", EVIDENCE, VIEWS)[0]


def gate(directory: Path, group: str, raw: pd.DataFrame) -> list[dict[str, Any]]:
    """Reproduce the stored ``scale`` runs of one table through this module's code path."""
    out = []
    for run in stored_runs(directory):
        config = run["config"]
        if config["groups"][0] != group or config["operator"] != "scale":
            continue
        detector = config["detector"]
        if detector == "rule_baseline":
            arm = {v: k for k, v in RULES.items() if k != "domain_train"}[config["rule_set"]]
        else:
            arm = config["representation"]
        found = evaluate(
            arm,
            detector,
            raw,
            config["seed"],
            config["faults"],
            None,
            operator="scale",
            severity=config["severity"],
        )
        out.append(
            {"arm": arm, "detector": detector, "stored": run["recall"], "found": found["recall"]}
        )
    return out


def run(group: str, directories: list[Path], store: Path, python: Path) -> None:
    store.mkdir(parents=True, exist_ok=True)
    raw = load(group)
    checked = gate(directories[0], group, raw)
    (store / f"gate_{group}.json").write_text(json.dumps(checked, indent=1) + "\n")
    wrong = [c for c in checked if c["found"] != c["stored"]]
    print(group, "gate", len(checked), "runs,", len(wrong), "differ", flush=True)
    if any(c["detector"] == "rule_baseline" for c in wrong):
        raise SystemExit("reproduction gate failed on rules")
    profile = pe.get_profile("registered")
    parts, summary = pe.partition_units("P-TAB", raw, profile.fractions)
    test = parts["test"]
    count = pe.registered_positives(summary.test_units, 0.01, "registered")
    log = store / f"runs_{group}.jsonl"
    done = set()
    if log.exists():
        for line in log.read_text().splitlines():
            row = json.loads(line)
            done.add((row["seeds"], row["type"], row["draw"], row["arm"], row["detector"]))
    for directory in directories:
        seed = seeds(directory, group)
        generated = store / f"generated_{group}_{seed}.json"
        if not generated.exists():
            source = store / f"input_{group}_{seed}.json"
            source.write_text(json.dumps(payload(test, seed, count)))
            subprocess.run([str(python), str(GENERATOR), str(source), str(generated)], check=True)
            source.unlink()
        for entry in json.loads(generated.read_text()):
            dirty, truth = apply(test, entry)
            key = (directory.name, entry["type"], entry["draw"])
            base = {
                "seeds": directory.name,
                "group": group,
                "type": entry["type"],
                "draw": entry["draw"],
                "column": entry["column"],
                "requested": count,
                "changed": len(truth),
            }
            for arm, detector in ARMS:
                if (*key, arm, detector) in done:
                    continue
                row = base | {"arm": arm, "detector": detector}
                if not truth:
                    row |= {"recall": None, "reason": entry.get("error", "no cell changed")}
                else:
                    try:
                        row |= evaluate(arm, detector, raw, seed, len(truth), (dirty, truth))
                    except Exception as error:  # the protocol counts a failed run with recall 0
                        row |= {"recall": 0.0, "failed": f"{type(error).__name__}: {error}"[:300]}
                with log.open("a") as handle:
                    handle.write(json.dumps(row) + "\n")
            print(group, directory.name[-5:], entry["type"], entry["draw"], len(truth), flush=True)


def by_kind(cells: pd.DataFrame, kinds: dict[str, tuple[str, ...]]) -> pd.DataFrame:
    """Recall per arm (rows) and table (columns): mean within a kind, then over the kinds."""
    lookup = {t: kind for kind, types in kinds.items() for t in types}
    kept = cells.assign(kind=cells["type"].map(lookup)).dropna(subset=["kind"])
    per = kept.groupby(["arm", "group", "kind", "detector"])["recall"].mean()
    return per.groupby(["arm", "group", "kind"]).mean().groupby(["arm", "group"]).mean().unstack()


def contrasts(external: pd.DataFrame, internal: pd.DataFrame) -> dict[str, Any]:
    groups = sorted(external.columns)
    out = {}
    for name, (first, second) in CONTRASTS.items():
        inside = internal.loc[first, groups] - internal.loc[second, groups]
        outside = external.loc[first, groups] - external.loc[second, groups]
        out[name] = {
            "external": interval(outside.tolist()),
            "internal": interval(inside.tolist()),
            "external_minus_internal": interval((outside - inside).tolist()),
        }
    return out


def internal_cells(directory: Path, store: Path) -> pd.DataFrame:
    """The stored 2026-12-21 runs, plus the training-row domain rules of the knowledge study."""
    rows = []
    for run_ in stored_runs(directory):
        config = run_["config"]
        if run_["recall"] is None:
            continue
        detector = config["detector"]
        if detector == "rule_baseline":
            arm = {v: k for k, v in RULES.items() if k != "domain_train"}[config["rule_set"]]
        else:
            arm = config["representation"]
        rows.append((config["groups"][0], config["operator"], arm, detector, float(run_["recall"])))
    knowledge = store.parent / "knowledge_source_2026-12-26" / f"{directory.name}_rows.csv"
    frame = pd.read_csv(knowledge)
    every = "+".join(dru.CLASSES)
    for r in frame[(frame["source"] == "train") & (frame["classes"] == every)].itertuples():
        rows.append((r.group, r.operator, "domain_train", "rule_baseline", r.recall))
    return pd.DataFrame(rows, columns=["group", "type", "arm", "detector", "recall"])


def report(directories: list[Path], store: Path) -> dict[str, Any]:
    rows = [
        json.loads(line)
        for log in sorted(store.glob("runs_*.jsonl"))
        for line in log.read_text().splitlines()
    ]
    frame = pd.DataFrame(rows)
    out: dict[str, Any] = {"seeds": {}}
    for directory in directories:
        cells = frame[(frame["seeds"] == directory.name) & frame["recall"].notna()]
        external = by_kind(cells, KINDS)
        internal = by_kind(internal_cells(directory, store), INTERNAL_KINDS)
        every_type = {t: (t,) for types in KINDS.values() for t in types}
        out["seeds"][directory.name] = {
            "contrasts": contrasts(external, internal),
            "contrasts_all_types_equal_weight": contrasts(by_kind(cells, every_type), internal),
            "arms": {
                "external": external.mean(axis=1).to_dict(),
                "internal": internal.mean(axis=1).to_dict(),
            },
            # added after the run, descriptive: the aggregate split by kind of fault
            "by_kind": {
                source: {
                    kind: by_kind(table_, {kind: types}).mean(axis=1).to_dict()
                    for kind, types in grouping.items()
                }
                for source, table_, grouping in (
                    ("external", cells, KINDS),
                    ("internal", internal_cells(directory, store), INTERNAL_KINDS),
                )
            },
            "by_type": cells.groupby(["type", "arm"])["recall"].mean().unstack().to_dict("index"),
        }
    runs = frame.drop_duplicates(["seeds", "group", "type", "draw"])
    out["cells"] = {
        "planned": len(runs),
        "not_applicable": int((runs["changed"] == 0).sum()),
        "changed_share_of_requested": float(
            (runs["changed"] / runs["requested"])[runs["changed"] > 0].mean()
        ),
        "failed_runs": int(frame.get("failed", pd.Series(dtype=object)).notna().sum()),
    }
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mode", choices=("run", "report"))
    parser.add_argument("--runs", type=Path, nargs="+", required=True)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--group")
    parser.add_argument("--generator-python", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if args.mode == "run":
        run(args.group, args.runs, args.store, args.generator_python)
    else:
        args.out.write_text(
            json.dumps(report(args.runs, args.store), indent=1, sort_keys=True) + "\n"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
