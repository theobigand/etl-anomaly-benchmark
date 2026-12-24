"""Hybrid comparison at comparable operating points, with per-load records.

    PYTHONPATH=research:. python tools/hybrid_followup.py eligible
    PYTHONPATH=research:. python tools/hybrid_followup.py run --arm ARM --store DIR [--groups ...]
    PYTHONPATH=research:. python tools/hybrid_followup.py ramp --output JSON
    PYTHONPATH=research:. python tools/hybrid_followup.py report --store DIR --output JSON

Protocol: docs/roadmap/HYBRID_FOLLOWUP_PROTOCOL_2026-12-24.md. One file per arm and cluster; a
rerun skips finished ones.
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

import hybrid_pipeline as hp
import numpy as np
import pandas as pd
import pipeline_batch as pb
import registry_units as ru
import temporal_quality as tq
from sklearn.metrics import average_precision_score, roc_auc_score

from etl_benchmark.atomic import atomic_path
from tools import hybrid_pilot as pilot
from tools import natural_analysis as na

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "verification/evidence/hybrid-followup-2026-12-24"
PILOT_GROUPS = ROOT / "verification/evidence/hybrid-batch-2026-12-23/authorization.json"
STEP = "hybrid-followup-2026-12-24"
DECISIONS = "docs/roadmap/APPROVED_DECISIONS_2026-12-24_CONSOLIDATION.md"
ARMS = ("replay", "original", "short")
SHORT_ROWS, MIN_LOADS, MAX_LOADS = 24, 600, 1000
STAGES, METHODS = pilot.STAGES, pilot.METHODS
LEARNED = tuple(s for s in STAGES if s != "constraint_rules")
BUDGET, MATCHED = 0.05, (0.05, 0.10, 0.20)


def excluded_groups() -> set[str]:
    """Reserved groups and groups excluded with evidence."""
    cover = ROOT / "verification/evidence/coverage/group_coverage_matrix_2026-12-06.json"
    rows = json.loads(cover.read_text())["rows"]
    holdout = ROOT / "verification/evidence/exploratory-e5-non-uci-2026-12-19/reserved_holdout.json"
    out = set(json.loads(holdout.read_text())["clusters"])
    return out | {
        r["group"]
        for r in rows
        if "reserved" in r["disposition"] or "excluded" in str(r["disposition"])
    }


def evaluated_groups() -> set[str]:
    """Groups recorded with an exploratory or pilot evaluation: their outcomes were visible."""
    cover = ROOT / "verification/evidence/coverage/group_coverage_matrix_2026-12-06.json"
    return {
        r["group"]
        for r in json.loads(cover.read_text())["rows"]
        if "exploratory" in str(r["disposition"]) or "pilot" in str(r["disposition"])
    }


def eligible(views: Path) -> dict[str, Any]:
    audit = json.loads((ru.EVIDENCE / "batch_eligibility.json").read_text())["groups"]
    candidates = sorted(
        g
        for g, v in audit.items()
        if v["eligible"] and g in evaluated_groups() and g not in excluded_groups()
    )
    loads: dict[str, Any] = {}
    for group in candidates:
        try:
            table, _ = ru.load_group(group, audit[group], views)
            loads[group] = len(table) // SHORT_ROWS
        except Exception as error:  # listed, never silently dropped
            loads[group] = f"{type(error).__name__}: {error}"
    return {
        "candidates": loads,
        "long": [g for g, n in loads.items() if isinstance(n, int) and n >= MIN_LOADS],
    }


def make_loads(table: pd.DataFrame, arm: str) -> list[pd.DataFrame]:
    if arm != "short":
        return pb.make_batches(table)
    count = min(len(table) // SHORT_ROWS, MAX_LOADS)
    return [
        table.iloc[i * SHORT_ROWS : (i + 1) * SHORT_ROWS].reset_index(drop=True)
        for i in range(count)
    ]


def profiles(ref, loads, clean, first: int, cache: dict[int, dict]) -> pd.DataFrame:
    """``pb.profile_stream``, reusing the profile of a clean load that follows a clean load."""
    rows, previous = [], clean[first - 1]
    for position, batch in enumerate(loads):
        i = first + position
        untouched = batch is clean[i] and previous is clean[i - 1]
        if untouched and i in cache:
            rows.append(cache[i])
        else:
            rows.append(ref.raw(batch, previous))
            if untouched:
                cache[i] = rows[-1]
        previous = batch
    return pd.DataFrame(rows).reindex(columns=ref.mean.index)


def selected_loads(seed: int, mechanism: str, level: int, count: int) -> np.ndarray:
    """The loads the pilot's stream selects: the first draw of the cell's generator."""
    rng = np.random.default_rng([seed, pilot.FAULTS.index(mechanism), level])
    out = np.zeros(count, dtype=bool)
    out[pb.draw(rng, count, max(1, int(round(pb.FAULT_SHARE * count))))] = True
    return out


def run_table(table: pd.DataFrame, arm: str, seeds: Sequence[int]) -> dict[str, Any]:
    warnings.filterwarnings("ignore")
    clean = make_loads(table, arm)
    ref_idx, val_idx, test_idx = pb.split_batches(len(clean))
    ref = pb.Reference([clean[i] for i in ref_idx])
    val_raw = pb.profile_stream(ref, [clean[i] for i in val_idx], clean[val_idx[0] - 1])
    cache: dict[int, dict] = {}
    first = test_idx[0]
    clean_raw = profiles(ref, [clean[i] for i in test_idx], clean, first, cache)
    seconds: dict[str, float] = {}
    cells, rejected, per_seed = [], [], {}
    for seed in seeds:
        fitted = pb.fit_learned(ref, seed, ("knn", "isolation_forest"))
        val = pilot.scores_of(ref, val_raw, fitted, seed, seconds)
        clean_scores = pilot.scores_of(ref, clean_raw, fitted, seed, {})
        per_seed[seed] = {
            "validation": {k: v.tolist() for k, v in val.items()},
            "clean_test": {k: v.tolist() for k, v in clean_scores.items()},
        }
        for mechanism in pilot.FAULTS:
            for level in pb.LEVELS:
                rng = np.random.default_rng([seed, pilot.FAULTS.index(mechanism), level])
                before = len(rejected)
                loads, faulty = pilot.stream(clean, test_idx, mechanism, level, rng, ref, rejected)
                raw = profiles(ref, loads, clean, first, cache)
                found = pilot.scores_of(ref, raw, fitted, seed, seconds)
                selected = selected_loads(seed, mechanism, level, len(test_idx))
                changed = np.array([not loads[p].equals(clean[i]) for p, i in enumerate(test_idx)])
                cells.append(
                    {
                        "seed": seed,
                        "mechanism": mechanism,
                        "level": level,
                        "as_run": np.flatnonzero(faulty).tolist(),
                        "selected": np.flatnonzero(selected).tolist(),
                        "effective": np.flatnonzero(selected & changed).tolist(),
                        "failed_checks": [r["failed"] for r in rejected[before:]],
                        "scores": {k: v.tolist() for k, v in found.items()},
                    }
                )
    return {
        "arm": arm,
        "load_rows": len(clean[0]),
        "batches": {"reference": len(ref_idx), "validation": len(val_idx), "test": len(test_idx)},
        "seconds": seconds,
        "per_seed": per_seed,
        "cells": cells,
    }


def hybrid_scores(val: dict, found: dict) -> dict[str, np.ndarray]:
    out = {s: np.asarray(found[s]) for s in STAGES}
    for name, stages in hp.HYBRIDS.items():
        out[name] = hp.combine([np.asarray(val[s]) for s in stages], [out[s] for s in stages])
    return out


def alert_flags(val: dict, found: dict) -> dict[str, np.ndarray]:
    """Alerts of every method under the registered pooled rank, at the nominal budget."""
    out = {}
    for method in METHODS:
        stages = hp.HYBRIDS.get(method, (method,))
        p = hp.conformal_p(
            [np.asarray(val[s]) for s in stages], [np.asarray(found[s]) for s in stages]
        )
        out[method] = p <= BUDGET
    return out


def cell_rows(part: dict[str, Any]) -> list[dict[str, Any]]:
    """One row per cell, labelling and method."""
    rows, size = [], part["batches"]["test"]
    for cell in part["cells"]:
        val = part["per_seed"][str(cell["seed"])]["validation"]
        flags = alert_flags(val, cell["scores"])
        scores = hybrid_scores(val, cell["scores"])
        if part["arm"] == "replay":
            val_scores = hybrid_scores(val, val)
            old = {m: hp.alerts(val_scores[m], scores[m], BUDGET) for m in METHODS}
        for labelling, key in (
            ("effective", "effective"),
            ("as_run", "as_run"),
            ("intended", "selected"),
        ):
            faulty = np.zeros(size, dtype=bool)
            faulty[cell[key]] = True
            if not faulty.any() or faulty.all():
                continue
            learned_only = np.any([flags[s] for s in LEARNED], axis=0) & ~flags["constraint_rules"]
            for method in METHODS:
                score, flag = scores[method], flags[method]
                row = {
                    "seed": cell["seed"],
                    "mechanism": cell["mechanism"],
                    "level": cell["level"],
                    "labelling": labelling,
                    "method": method,
                    "roc_auc": float(roc_auc_score(faulty, score)),
                    "pauc": float(roc_auc_score(faulty, score, max_fpr=0.1)),
                    "ap": float(average_precision_score(faulty, score)),
                    "recall": float(flag[faulty].mean()),
                    "false_alert_rate": float(flag[~faulty].mean()),
                    "found_not_by_rules": float((flag & ~flags["constraint_rules"])[faulty].mean()),
                    "lost_from_rules": float((flags["constraint_rules"] & ~flag)[faulty].mean()),
                    "learned_only": float(learned_only[faulty].mean()),
                }
                for rate in MATCHED:
                    row[f"matched_{int(100 * rate)}"] = hp.recall_at_false_alert_rate(
                        faulty, score, rate
                    )
                if part["arm"] == "replay":
                    row["pilot_recall"] = float(old[method][faulty].mean())
                    row["pilot_false_alert_rate"] = float(old[method][~faulty].mean())
                rows.append(row)
    return rows


def clean_rows(part: dict[str, Any]) -> list[dict[str, Any]]:
    """False alerts on the untouched test stream, and how much consecutive loads repeat."""
    rows = []
    for seed, held in part["per_seed"].items():
        flags = alert_flags(held["validation"], held["clean_test"])
        series = np.r_[
            held["validation"]["constraint_rules"], held["clean_test"]["constraint_rules"]
        ]
        lag1 = float(pd.Series(series).autocorr(1)) if np.ptp(series) > 0 else np.nan
        rows += [
            {
                "seed": int(seed),
                "method": m,
                "clean_false_alert_rate": float(flags[m].mean()),
                "rules_lag1": lag1,
            }
            for m in METHODS
        ]
    return rows


def contrasts(per: pd.DataFrame, against: dict[str, Sequence[str]]) -> list[dict[str, Any]]:
    out = []
    for name, others in against.items():
        for other in others:
            row: dict[str, Any] = {"hybrid": name, "against": other}
            for metric in per.columns:
                row[metric] = na.unit_interval(per.loc[name, metric] - per.loc[other, metric])
            out.append(row)
    return out


def arm_report(parts: dict[str, dict]) -> dict[str, Any]:
    good = {n: p for n, p in parts.items() if "error" not in p}
    table = pd.DataFrame([r | {"cluster": n} for n, p in good.items() for r in cell_rows(p)])
    measures = [
        c
        for c in table
        if c not in ("seed", "mechanism", "level", "labelling", "method", "cluster")
    ]
    per = table.groupby(["labelling", "method", "cluster"])[measures].mean()
    clean = pd.DataFrame([r | {"cluster": n} for n, p in good.items() for r in clean_rows(p)])
    clean = clean.groupby(["method", "cluster"])[["clean_false_alert_rate", "rules_lag1"]].mean()
    methods = []
    for (labelling, method), rows in per.groupby(level=[0, 1]):
        row: dict[str, Any] = {"labelling": labelling, "method": method}
        for metric in measures:
            row[metric] = na.unit_interval(rows[metric])
        rate = row["false_alert_rate"]
        row["holds_budget"] = bool(
            rate["hi95"] is not None and 0.025 <= rate["mean"] <= 0.075 and rate["hi95"] <= 0.10
        )
        methods.append(row)
    versus_rules = {name: ("constraint_rules",) for name in hp.HYBRIDS}
    versus_parts = {
        name: tuple(s for s in stages if s != "constraint_rules")
        for name, stages in hp.HYBRIDS.items()
    }
    by_mechanism = (
        table[table["labelling"] == "effective"]
        .groupby(["method", "mechanism", "cluster"])[["roc_auc", "recall", "matched_5"]]
        .mean()
        .groupby(level=[0, 1])
        .mean()
        .reset_index()
    )
    seconds = (
        {s: float(np.mean([p["seconds"][s] for p in good.values()])) for s in STAGES}
        if good
        else {}
    )
    selected = sum(len(c["selected"]) for p in good.values() for c in p["cells"])
    effective = sum(len(c["effective"]) for p in good.values() for c in p["cells"])
    checks = [c for p in good.values() for cell in p["cells"] for c in cell["failed_checks"]]
    return {
        "clusters": sorted(good),
        "failed_clusters": {n: p["error"] for n, p in parts.items() if "error" in p},
        "validation_loads": {n: p["batches"]["validation"] for n, p in good.items()},
        "injections": {
            "selected": selected,
            "effective": effective,
            "failed_checks": len(checks),
        },
        "stage_seconds_per_cluster": seconds,
        "methods": methods,
        "clean_stream": {
            m: {c: na.unit_interval(rows[c]) for c in rows.columns}
            for m, rows in clean.groupby(level=0)
        },
        "hybrids_against_rules": {
            lab: contrasts(per.loc[lab], versus_rules)
            for lab in ("effective", "as_run", "intended")
        },
        "hybrids_against_learned_parts": contrasts(per.loc["effective"], versus_parts),
        "by_mechanism": by_mechanism.to_dict("records"),
    }


def report(store: Path) -> dict[str, Any]:
    return {
        "status": "exploratory, exposed tables, injected faults",
        "arms": {
            arm: arm_report(
                {p.stem: json.loads(p.read_text()) for p in sorted((store / arm).glob("*.json"))}
            )
            for arm in ARMS
            if (store / arm).is_dir()
        },
    }


def ramp_series(values: np.ndarray, seed: int, length: int = 48) -> list[dict[str, Any]]:
    """Step and ramp of one segment in the second half of a real column."""
    import alternative_injectors as ai

    fit = len(values) // 2
    spread = float(values[:fit].std())
    start = int(np.random.default_rng(seed).integers(fit, len(values) - length))
    rows = []
    for height in (1.0, 2.0, 4.0):
        step = values.copy()
        step[start : start + length] += height * spread
        shapes = {"step": step, "ramp": ai.ramp(values, start, length, height * spread)[0]}
        for shape, series in shapes.items():
            label = np.zeros(len(series) - fit, bool)
            label[start - fit : start - fit + length] = True
            frame = pd.DataFrame({"value": series})
            scores = {
                "zscore": np.abs(series[fit:] - series[:fit].mean()) / series[:fit].std(),
                "residual_7d": tq.residual(frame, 1).abs().to_numpy()[fit:, 0],
                "linear_forecast": tq.LinearForecast()
                .fit(frame.iloc[:fit])
                .score(frame.iloc[fit:]),
            }
            rows += [
                {
                    "seed": seed,
                    "shape": shape,
                    "height": height,
                    "detector": name,
                    "roc_auc": float(roc_auc_score(label, np.nan_to_num(score))),
                }
                for name, score in scores.items()
            ]
    return rows


def ramp(groups: Sequence[str], views: Path, rows: int = 5000) -> dict[str, Any]:
    audit = json.loads((ru.EVIDENCE / "batch_eligibility.json").read_text())["groups"]
    found, not_eligible = [], {}
    for group in groups:
        table, info = ru.load_group(group, audit[group], views)
        head = table[info["columns"]].iloc[:rows]
        spreads = head.iloc[: len(head) // 2].std()
        if len(head) < 2000 or not (spreads > 0).any():
            not_eligible[group] = f"{len(head)} rows or no varying column"
            continue
        values = head[spreads.idxmax()].to_numpy(dtype=float)
        found += [r | {"cluster": group} for seed in range(20) for r in ramp_series(values, seed)]
    table = pd.DataFrame(found)
    per = table.groupby(["detector", "height", "shape", "cluster"])["roc_auc"].mean()
    out = []
    for (detector, height), cell in per.groupby(level=[0, 1]):
        step, gradual = (cell.xs(s, level="shape").droplevel([0, 1]) for s in ("step", "ramp"))
        out.append(
            {
                "detector": detector,
                "height": height,
                "step": na.unit_interval(step),
                "ramp": na.unit_interval(gradual),
                "ramp_minus_step": na.unit_interval(gradual - step),
            }
        )
    return {
        "status": "exploratory, injected into exposed real series",
        "clusters": sorted(table["cluster"].unique()),
        "not_eligible": not_eligible,
        "contrasts": out,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("eligible", "run", "ramp", "report"))
    parser.add_argument("--arm", choices=ARMS)
    parser.add_argument("--store", type=Path)
    parser.add_argument("--views", type=Path, default=Path("data/experimental"))
    parser.add_argument("--groups", nargs="*")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    record = EVIDENCE / "authorization.json"
    if args.command == "eligible":
        found = eligible(args.views)
        pilot_groups = json.loads(PILOT_GROUPS.read_text())["groups"]
        EVIDENCE.mkdir(parents=True, exist_ok=True)
        (EVIDENCE / "eligibility.json").write_text(json.dumps(found, indent=1) + "\n")
        record.write_text(
            json.dumps(
                {
                    "step": STEP,
                    "approved": "2026-12-24",
                    "decision_record": DECISIONS,
                    "groups": sorted({*found["long"], *pilot_groups}),
                    "pilot_groups": pilot_groups,
                    "long_groups": found["long"],
                },
                indent=1,
            )
            + "\n"
        )
        return 0
    if args.command == "report":
        text = json.dumps(report(args.store), indent=1, default=float)
        args.output.write_text(text.replace("NaN", "null") + "\n")
        return 0
    allowed = json.loads(record.read_text())
    default = allowed["pilot_groups" if args.arm == "replay" else "long_groups"]
    groups = args.groups or default
    ru.check_authorization(record, STEP, groups)
    if args.command == "ramp":
        args.output.write_text(json.dumps(ramp(groups, args.views), indent=1) + "\n")
        return 0
    audit = json.loads((ru.EVIDENCE / "batch_eligibility.json").read_text())["groups"]
    target = args.store / args.arm
    target.mkdir(parents=True, exist_ok=True)
    seeds = pb.SEEDS if args.arm == "replay" else pb.SEEDS[:3]
    for group in groups:
        path = target / f"{group.replace(':', '_')}.json"
        if path.exists():
            continue
        clock = time.perf_counter()
        try:
            table, info = ru.load_group(group, audit[group], args.views)
            result = {"id": group, **info, **run_table(table, args.arm, seeds)}
        except Exception as error:  # a failed cluster stays in the denominator
            result = {"id": group, "error": f"{type(error).__name__}: {error}"}
        with atomic_path(path) as partial:
            partial.write_text(json.dumps(result, sort_keys=True) + "\n")
        print(
            group,
            "failed" if "error" in result else "done",
            round(time.perf_counter() - clock),
            flush=True,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
