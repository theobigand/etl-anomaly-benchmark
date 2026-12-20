"""Registered analysis of the engine-tuning exploratory study (exploratory_e7_tuning_2026-12-20).

Reads the attempt logs and result folders of the main run and of the two seed replicates and builds
one record per expected (table, arm, detector variant) cell. Failed, timed-out and missing cells
stay in the denominator with recall 0. Computes the registered quantities: paired contrasts
tuned minus default (d1) and extended minus tuned (d2) with 90 percent cluster-bootstrap
intervals over tables, the reading rule, diminishing returns, seed sensitivity, transfer of the
inner selection, costs, the reproducibility check against the earlier study and the sensitivity
of contrast a to tuning.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import average_precision_score, roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import campaign_runner as cr  # noqa: E402
import engine_tuning as et  # noqa: E402

BASES = ("iforest", "lof", "knn", "hbos")
STEPS = ("", "_tuned", "_extended")
RULES = ("zscore", "iqr")
CLASSICAL = ("iforest", "hbos", "ecod", "copod", "pca", "knn", "lof")
RESAMPLES = 2000
SEED = 20261220
REGISTERED_ARM = "registered:0.0"
SEED_ARMS = (REGISTERED_ARM, "shift:2.0")
FIRST_STEP, SECOND_STEP = et.BUDGET - 1, et.EXTENDED_BUDGET - et.BUDGET  # added configurations


def arm_of(config: dict[str, Any]) -> str:
    return f"{config['operator']}:{float(config['severity'])}"


def inner_gain(trials: list[dict[str, Any]], chosen: dict[str, Any]) -> float | None:
    """Inner-validation area of the chosen configuration minus that of the default (trial 0)."""
    ok = {t["index"]: t for t in trials if t["status"] == "ok"}
    pick = next((t for t in ok.values() if t["params"] == chosen), None)
    if 0 not in ok or pick is None:
        return None
    return pick["auc"] - ok[0]["auc"]


def cheapest_within(trials: list[dict[str, Any]], tolerance: float) -> dict[str, Any] | None:
    """The configuration the module's cost-aware rule would pick on the stored trials."""
    stored = [t for t in trials if t["status"] != "not_run"]
    if not stored:
        return None
    frame = pd.DataFrame(np.zeros((et.MIN_ROWS + 10, 1)), columns=["c"])
    replay = iter(stored)
    original = et.run_trial
    et.run_trial = lambda *args: dict(next(replay))
    try:
        picked = et.select("hbos", frame, budget=len(stored), tolerance=tolerance)
    finally:
        et.run_trial = original
    chosen = next(
        (t for t in stored if t["params"] == picked["chosen"] and t["status"] == "ok"), None
    )
    return chosen


def score_metrics(folder: Path, record: dict[str, Any]) -> dict[str, float]:
    scores = pd.read_csv(folder / "scores.csv")
    truth = {str(u) for u in json.loads((folder / "ground_truth.json").read_text())["truth"]}
    y = scores["unit"].astype(str).isin(truth).to_numpy()
    s = scores["score"].to_numpy(dtype=float)
    k, positives = record["k"], record["positives"]
    hits = record["recall_at_k"] * positives
    precision = hits / k if k else 0.0
    base = positives / record["units_scored"]
    both = bool(y.any() and not y.all())
    return {
        "auc": float(roc_auc_score(y, s)) if both else float("nan"),
        "ap": float(average_precision_score(y, s)) if both else float("nan"),
        "false_share": 1.0 - precision,
        "lift": precision / base if base else float("nan"),
    }


def load(directory: Path, spec: dict[str, Any]) -> list[dict[str, Any]]:
    """One record per expected cell; the status of a cell is that of its last logged attempt."""
    last: dict[str, str] = {}
    attempts: dict[str, int] = {}
    for log in sorted(directory.glob("attempts*.jsonl")):
        for line in log.read_text().splitlines():
            entry = json.loads(line)
            last[entry["digest"][:16]] = entry["status"]
            attempts[entry["digest"][:16]] = attempts.get(entry["digest"][:16], 0) + 1
    records = []
    for row in cr.expand(spec):
        key = cr.config_for(row, spec).digest()[:16]
        base = {
            "group": row["group"],
            "detector": row["detector"],
            "arm": arm_of(row),
            "status": last.get(key, "missing"),
            "attempts": attempts.get(key, 0),
            "recall": 0.0,
            "completed": False,
        }
        result = directory / key / "result.json"
        if result.is_file():
            run = json.loads(result.read_text())
            settings = (run.get("detector_audit") or {}).get("settings") or {}
            base |= {
                "completed": True,
                "status": "completed",
                "recall": float(run["recall_at_k"]),
                "seconds": run["runtime"]["seconds"],
                "rss": run["runtime"]["peak_rss_mb"],
                "selection": settings.get("selection"),
                **score_metrics(directory / key, run),
            }
        records.append(base)
    return records


def table(records: list[dict[str, Any]], metric: str = "recall", complete_only: bool = False):
    """arm -> group -> detector -> value; an incomplete cell is 0 (or absent when complete_only)."""
    out: dict[str, dict[str, dict[str, float]]] = {}
    for r in records:
        if complete_only and not r["completed"]:
            continue
        value = r.get(metric, 0.0) if r["completed"] else 0.0
        out.setdefault(r["arm"], {}).setdefault(r["group"], {})[r["detector"]] = value
    return out


def interval(values: list[float]) -> dict[str, Any]:
    arr = np.asarray(values, dtype=float)
    arr = arr[np.isfinite(arr)]
    if len(arr) < 3:
        return {
            "n": len(arr),
            "mean": float(arr.mean()) if len(arr) else None,
            "lo90": None,
            "hi90": None,
        }
    rng = np.random.default_rng(SEED)
    means = np.array([arr[rng.integers(0, len(arr), len(arr))].mean() for _ in range(RESAMPLES)])
    return {
        "n": len(arr),
        "mean": float(arr.mean()),
        "lo90": float(np.percentile(means, 5)),
        "hi90": float(np.percentile(means, 95)),
    }


def reading(ci: dict[str, Any]) -> str:
    if ci["lo90"] is None:
        return "undetermined: too few tables"
    if ci["lo90"] > 0:
        return "improves"
    return "reduces" if ci["hi90"] < 0 else "no detectable change"


def paired(by_group: dict[str, dict[str, float]], bases=BASES, steps=("_tuned", "")) -> list[float]:
    """Per table: mean over bases of value(steps[0]) - value(steps[1]); skips incomplete tables."""
    out = []
    for found in by_group.values():
        diffs = [
            found[f"{b}{steps[0]}"] - found[f"{b}{steps[1]}"]
            for b in bases
            if f"{b}{steps[0]}" in found and f"{b}{steps[1]}" in found
        ]
        if len(diffs) == len(bases):
            out.append(float(np.mean(diffs)))
    return out


def diminishing(by_group: dict[str, dict[str, float]]) -> dict[str, Any]:
    # Only tables with every step of every base enter, so the two gains are paired table by table.
    both = {
        g: f
        for g, f in by_group.items()
        if all(f"{b}{s}" in f for b in BASES for s in ("", "_tuned", "_extended"))
    }
    first = paired(both, steps=("_tuned", ""))
    second = paired(both, steps=("_extended", "_tuned"))
    gap = [b / SECOND_STEP - a / FIRST_STEP for a, b in zip(first, second, strict=True)]
    ci = interval(gap)
    return {**ci, "declared": ci["hi90"] is not None and ci["hi90"] < 0}


def contrasts(records: list[dict[str, Any]], metric: str = "recall", complete_only: bool = False):
    result: dict[str, Any] = {}
    for arm, by_group in sorted(table(records, metric, complete_only).items()):
        entry: dict[str, Any] = {"tables": len(by_group)}
        for name, steps in (("d1", ("_tuned", "")), ("d2", ("_extended", "_tuned"))):
            pooled = interval(paired(by_group, steps=steps))
            entry[name] = {"pooled": {**pooled, "reading": reading(pooled)}}
            for b in BASES:
                one = interval(paired(by_group, bases=(b,), steps=steps))
                entry[name][b] = {**one, "reading": reading(one)}
            best = [
                max(f[f"{b}{steps[0]}"] for b in BASES) - max(f[f"{b}{steps[1]}"] for b in BASES)
                for f in by_group.values()
                if all(f"{b}{s}" in f for b in BASES for s in steps)
            ]
            entry[name]["family_best"] = interval(best)
        entry["diminishing_returns"] = diminishing(by_group)
        result[arm] = entry
    return result


def seed_sensitivity(runs: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    tabs = {name: table(records) for name, records in runs.items()}
    for arm in SEED_ARMS:
        for step_name, steps in (("d1", ("_tuned", "")), ("d2", ("_extended", "_tuned"))):
            cells: dict[tuple[str, str], list[float]] = {}
            for tab in tabs.values():
                for group, found in tab.get(arm, {}).items():
                    for b in BASES:
                        if all(f"{b}{s}" in found for s in steps):
                            cells.setdefault((group, b), []).append(
                                found[f"{b}{steps[0]}"] - found[f"{b}{steps[1]}"]
                            )
            full = {k: v for k, v in cells.items() if len(v) == len(tabs)}
            if not full:
                continue
            signs = [len({int(np.sign(x)) for x in v}) == 1 for v in full.values()]
            within = float(np.mean([np.std(v, ddof=1) for v in full.values()]))
            by_group: dict[str, list[float]] = {}
            for (group, _), v in full.items():
                by_group.setdefault(group, []).append(float(np.mean(v)))
            between = (
                float(np.std([np.mean(v) for v in by_group.values()], ddof=1))
                if len(by_group) > 1
                else float("nan")
            )
            out[f"{arm}/{step_name}"] = {
                "cells": len(full),
                "between_seed_sd": within,
                "between_table_sd": between,
                "ratio": within / between if between else None,
                "same_sign_share": float(np.mean(signs)),
            }
    return out


def transfer(records: list[dict[str, Any]]) -> dict[str, Any]:
    default = {(r["arm"], r["group"], r["detector"]): r["recall"] for r in records}
    out = {}
    for step in ("_tuned", "_extended"):
        inner, outer = [], []
        for r in records:
            if not (r["completed"] and r["detector"].endswith(step) and r.get("selection")):
                continue
            gain = inner_gain(r["selection"]["trials"], r["selection"]["chosen"])
            base = r["detector"][: -len(step)]
            if gain is not None:
                inner.append(gain)
                outer.append(r["recall"] - default[(r["arm"], r["group"], base)])
        rho = spearmanr(inner, outer)[0] if len(inner) > 2 else None
        out[step] = {
            "runs": len(inner),
            "mean_inner_gain": float(np.mean(inner)) if inner else None,
            "mean_outer_gain": float(np.mean(outer)) if outer else None,
            "spearman": None if rho is None or np.isnan(rho) else float(rho),
        }
    return out


def costs(records: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for variant in sorted({r["detector"] for r in records}):
        rows = [r for r in records if r["detector"] == variant]
        done = [r for r in rows if r["completed"]]
        trials = [t for r in done if r.get("selection") for t in r["selection"]["trials"]]
        statuses = {
            s: sum(t["status"] == s for t in trials) for s in sorted({t["status"] for t in trials})
        }
        out[variant] = {
            "cells": len(rows),
            "completed": len(done),
            "not_completed": {
                s: sum(r["status"] == s for r in rows)
                for s in sorted({r["status"] for r in rows if not r["completed"]})
            },
            "median_seconds": float(np.median([r["seconds"] for r in done])) if done else None,
            "median_rss_mb": float(np.median([r["rss"] for r in done])) if done else None,
            "configuration_statuses": statuses,
        }
    return out


def counterfactual(records: list[dict[str, Any]], tolerance: float = 0.01) -> dict[str, Any]:
    rows = []
    for r in records:
        if (
            r["completed"]
            and r["detector"].endswith(("_tuned", "_extended"))
            and r.get("selection")
        ):
            sel = r["selection"]
            ok = [t for t in sel["trials"] if t["status"] == "ok"]
            pick = cheapest_within(sel["trials"], tolerance)
            best = next((t for t in ok if t["params"] == sel["chosen"]), None)
            if pick and best and best["seconds"] > 0:
                rows.append(
                    (
                        best["auc"] - pick["auc"],
                        1 - pick["seconds"] / best["seconds"],
                        pick["index"] != best["index"],
                    )
                )
    if not rows:
        return {"runs": 0}
    arr = np.asarray(rows, dtype=float)
    return {
        "runs": len(rows),
        "tolerance": tolerance,
        "mean_inner_area_given_up": float(arr[:, 0].mean()),
        "mean_seconds_saved_share": float(arr[:, 1].mean()),
        "share_choosing_other": float(arr[:, 2].mean()),
    }


def reproducibility(
    records: list[dict[str, Any]], earlier: dict[str, list[dict[str, Any]]]
) -> dict[str, Any]:
    stored = {(r["arm"], r["group"], r["detector"]): r["recall"] for r in earlier["records"]}
    same = differ = missing = 0
    for r in records:
        if r["detector"] in BASES:
            key = (r["arm"], r["group"], r["detector"])
            if key not in stored or not r["completed"]:
                missing += 1
            elif abs(stored[key] - r["recall"]) < 1e-12:
                same += 1
            else:
                differ += 1
    return {"identical": same, "different": differ, "not_comparable": missing}


def contrast_a(
    records: list[dict[str, Any]], earlier: dict[str, list[dict[str, Any]]]
) -> dict[str, Any]:
    old = table(earlier["records"])
    new = table(records)
    out: dict[str, Any] = {}
    for arm, groups in sorted(old.items()):
        for label, suffix in (("default", ""), ("tuned", "_tuned"), ("extended", "_extended")):
            a = []
            for group, found in groups.items():
                mine = new.get(arm, {}).get(group, {})
                if not all(d in found for d in (*RULES, *CLASSICAL)) or not all(
                    f"{b}{suffix}" in mine for b in BASES
                ):
                    continue
                classical = [mine[f"{d}{suffix}"] if d in BASES else found[d] for d in CLASSICAL]
                a.append(max(found[d] for d in RULES) - max(classical))
            out.setdefault(arm, {})[label] = {
                **interval(a),
                "sd": float(np.std(a, ddof=1)) if len(a) > 1 else None,
            }
    return out


def analyse(main: list, seed2: list, seed3: list, earlier: list) -> dict[str, Any]:
    ref = {"records": earlier}
    return {
        "contrasts_recall": contrasts(main),
        "contrasts_recall_complete_pairs": contrasts(main, complete_only=True),
        "contrasts_auc": contrasts(main, "auc"),
        "contrasts_average_precision": contrasts(main, "ap"),
        "contrasts_false_share": contrasts(main, "false_share"),
        "seed_sensitivity": seed_sensitivity({"main": main, "seed2": seed2, "seed3": seed3}),
        "transfer": transfer(main),
        "costs": costs(main + seed2 + seed3),
        "cost_aware_counterfactual": counterfactual(main),
        "reproducibility_vs_earlier_study": reproducibility(main, ref),
        "contrast_a_sensitivity": contrast_a(main, ref),
    }


def load_earlier(directory: Path) -> list[dict[str, Any]]:
    out = []
    for result in directory.glob("*/result.json"):
        run = json.loads(result.read_text())
        c = run["config"]
        out.append(
            {
                "group": c["groups"][0],
                "detector": c["detector"],
                "arm": arm_of(c),
                "recall": float(run["recall_at_k"]),
                "completed": True,
            }
        )
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--main", type=Path, required=True)
    parser.add_argument("--seed2", type=Path, required=True)
    parser.add_argument("--seed3", type=Path, required=True)
    parser.add_argument("--earlier", type=Path, required=True)
    parser.add_argument(
        "--specs", type=Path, required=True, help="folder with the three study specs"
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    spec = {
        n: json.loads((args.specs / f).read_text())
        for n, f in (
            ("main", "study_spec.json"),
            ("seed2", "study_spec_seed2.json"),
            ("seed3", "study_spec_seed3.json"),
        )
    }
    runs = {n: load(getattr(args, n), spec[n]) for n in spec}
    result = analyse(runs["main"], runs["seed2"], runs["seed3"], load_earlier(args.earlier))
    args.output.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    registered = result["contrasts_recall"].get(REGISTERED_ARM, {})
    print(
        json.dumps({"registered_pooled_d1": registered.get("d1", {}).get("pooled")}, sort_keys=True)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
