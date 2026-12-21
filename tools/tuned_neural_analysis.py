"""Registered analysis of the tuned-neural study (exploratory_e9_tuned_neural_2026-12-20).

Builds one record per planned (table, arm, detector variant) cell from the attempt logs and result
folders; failed, timed-out and missing cells stay in the denominator with recall 0. Computes the
quantities fixed in the registration: paired contrasts of the tuned (8 configurations) and lean
(4) variants against the library default with 90 percent cluster-bootstrap intervals over tables,
budget sensitivity per evaluated configuration, the comparison with the classical tuning of the
tuning study on the same tables, seed sensitivity, transfer of the inner selection, the time
budget actually used, convergence of the autoencoder and the sensitivity of contrast b.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))

from tools import tuning_contrast_analysis as tca  # noqa: E402

NEURAL = ("autoencoder", "vae", "deep_svdd", "lunar")
CLASSICAL = ("iforest", "hbos", "ecod", "copod", "pca", "knn", "lof")
TUNED_CLASSICAL = ("iforest", "lof", "knn", "hbos")
RULES = ("zscore", "iqr")
REGISTERED = tca.REGISTERED_ARM
SEED_ARMS = (REGISTERED, "shift:2.0")
STEPS = {"d1": ("_tuned", ""), "l1": ("_lean", ""), "d2": ("_tuned", "_lean")}
SHARED_ARMS = (REGISTERED, "scale:3.0", "shift:2.0")


def load(directory: Path, spec: dict[str, Any]) -> list[dict[str, Any]]:
    """The records of the tuning analysis, with the convergence flag of the final model."""
    records = tca.load(directory, spec)
    import campaign_runner as cr

    for row, record in zip(cr.expand(spec), records, strict=True):
        result = directory / cr.config_for(row, spec).digest()[:16] / "result.json"
        record["converged"] = None
        if record["completed"] and result.is_file():
            audit = json.loads(result.read_text()).get("detector_audit") or {}
            record["converged"] = (audit.get("settings") or {}).get("converged")
    return records


def evaluated(record: dict[str, Any]) -> int | None:
    """Configurations a selection actually evaluated (status other than not_run)."""
    selection = record.get("selection")
    if not (record["completed"] and selection and selection.get("trials")):
        return None
    return sum(t["status"] != "not_run" for t in selection["trials"])


def contrasts(records, metric: str = "recall", complete_only: bool = False) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for arm, by_group in sorted(tca.table(records, metric, complete_only).items()):
        entry: dict[str, Any] = {"tables": len(by_group)}
        for name, steps in STEPS.items():
            pooled = tca.interval(tca.paired(by_group, NEURAL, steps))
            entry[name] = {
                "pooled": {**pooled, "reading": tca.reading(pooled)},
                "by_detector": {b: tca.interval(tca.paired(by_group, (b,), steps)) for b in NEURAL},
                "family_best": tca.interval(_family_best(by_group, steps)),
            }
        out[arm] = entry
    return out


def _family_best(by_group, steps) -> list[float]:
    out = []
    for found in by_group.values():
        a = [found[f"{b}{steps[0]}"] for b in NEURAL if f"{b}{steps[0]}" in found]
        b = [found[f"{b}{steps[1]}"] for b in NEURAL if f"{b}{steps[1]}" in found]
        if len(a) == len(b) == len(NEURAL):
            out.append(max(a) - max(b))
    return out


def budget_sensitivity(records) -> dict[str, Any]:
    """Gain per added configuration, tuned against lean, from the evaluated counts."""
    by_run = {(r["arm"], r["group"], r["detector"]): r for r in records}
    per_table: dict[str, list[float]] = {}
    for (arm, group, name), tuned in by_run.items():
        if arm != REGISTERED or not name.endswith("_tuned"):
            continue
        base = name[: -len("_tuned")]
        lean, default = by_run.get((arm, group, f"{base}_lean")), by_run.get((arm, group, base))
        if not (
            lean and default and tuned["completed"] and lean["completed"] and default["completed"]
        ):
            continue
        nt, nl = evaluated(tuned), evaluated(lean)
        if nt and nl and nt > 1 and nl > 1:
            gap = (tuned["recall"] - default["recall"]) / (nt - 1) - (
                lean["recall"] - default["recall"]
            ) / (nl - 1)
            per_table.setdefault(group, []).append(gap)
    ci = tca.interval([float(np.mean(v)) for v in per_table.values()])
    return {**ci, "declared": ci["hi90"] is not None and ci["hi90"] < 0}


def seed_sensitivity(runs: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    tabs = {name: tca.table(records) for name, records in runs.items()}
    for arm in SEED_ARMS:
        cells: dict[tuple[str, str], list[float]] = {}
        for tab in tabs.values():
            for group, found in tab.get(arm, {}).items():
                for b in NEURAL:
                    if f"{b}_tuned" in found and b in found:
                        cells.setdefault((group, b), []).append(found[f"{b}_tuned"] - found[b])
        full = {k: v for k, v in cells.items() if len(v) == len(tabs)}
        if not full:
            continue
        by_group: dict[str, list[float]] = {}
        for (group, _), v in full.items():
            by_group.setdefault(group, []).append(float(np.mean(v)))
        within = float(np.mean([np.std(v, ddof=1) for v in full.values()]))
        between = (
            float(np.std([np.mean(v) for v in by_group.values()], ddof=1))
            if len(by_group) > 1
            else float("nan")
        )
        out[arm] = {
            "cells": len(full),
            "between_seed_sd": within,
            "between_table_sd": between,
            "ratio": within / between if between else None,
            "same_sign_share": float(
                np.mean([len({int(np.sign(x)) for x in v}) == 1 for v in full.values()])
            ),
        }
    return out


def transfer(records) -> dict[str, Any]:
    base = {(r["arm"], r["group"], r["detector"]): r["recall"] for r in records}
    out = {}
    for step in ("_tuned", "_lean"):
        inner, outer = [], []
        for r in records:
            if not (r["completed"] and r["detector"].endswith(step) and r.get("selection")):
                continue
            gain = tca.inner_gain(r["selection"]["trials"], r["selection"]["chosen"])
            if gain is not None:
                inner.append(gain)
                outer.append(
                    r["recall"] - base[(r["arm"], r["group"], r["detector"][: -len(step)])]
                )
        rho = spearmanr(inner, outer)[0] if len(inner) > 2 else None
        out[step] = {
            "runs": len(inner),
            "mean_inner_gain": float(np.mean(inner)) if inner else None,
            "mean_outer_gain": float(np.mean(outer)) if outer else None,
            "spearman": None if rho is None or np.isnan(rho) else float(rho),
        }
    return out


def time_budget(records) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name in sorted({r["detector"] for r in records}):
        rows = [r for r in records if r["detector"] == name]
        done = [r for r in rows if r["completed"]]
        counts = [c for c in map(evaluated, done) if c is not None]
        cut = [r for r in done if r.get("selection") and any(
            t["status"] == "not_run" for t in r["selection"]["trials"]
        )]  # fmt: skip
        out[name] = {
            "cells": len(rows),
            "completed": len(done),
            "not_completed": {
                s: sum(r["status"] == s for r in rows)
                for s in sorted({r["status"] for r in rows if not r["completed"]})
            },
            "resumed_or_repeated_attempts": sum(max(r["attempts"] - 1, 0) for r in rows),
            "median_configurations_evaluated": float(np.median(counts)) if counts else None,
            "min_configurations_evaluated": min(counts) if counts else None,
            "cut_by_time_limit": len(cut),
            "median_run_seconds": float(np.median([r["seconds"] for r in done])) if done else None,
            "median_peak_rss_mb": float(np.median([r["rss"] for r in done])) if done else None,
            "median_selection_seconds": float(
                np.median(
                    [
                        sum(t["seconds"] for t in r["selection"]["trials"])
                        for r in done
                        if r.get("selection")
                    ]
                )
            )
            if any(r.get("selection") for r in done)
            else None,
        }
    return out


def convergence(records) -> dict[str, Any]:
    trials = [
        t
        for r in records
        if r["detector"].startswith("autoencoder_") and r["completed"] and r.get("selection")
        for t in r["selection"]["trials"]
        if t["status"] == "ok"
    ]
    flags = [t.get("converged") for t in trials if t.get("converged") is not None]
    default = [r["converged"] for r in records if r["detector"] == "autoencoder" and r["completed"]]
    chosen = []
    for r in records:
        if (
            r["detector"].endswith("_tuned")
            and r["detector"].startswith("autoencoder")
            and r["completed"]
        ):
            pick = next(
                (
                    t
                    for t in r["selection"]["trials"]
                    if t["status"] == "ok" and t["params"] == r["selection"]["chosen"]
                ),
                None,
            )
            if pick is not None and pick.get("converged") is not None:
                chosen.append(pick["converged"])
    return {
        "autoencoder_trials_with_flag": len(flags),
        "autoencoder_trials_converged": int(sum(bool(f) for f in flags)),
        "autoencoder_default_runs_with_flag": len([d for d in default if d is not None]),
        "autoencoder_default_runs_converged": int(sum(bool(d) for d in default)),
        "autoencoder_chosen_with_flag": len(chosen),
        "autoencoder_chosen_converged": int(sum(bool(c) for c in chosen)),
        "other_detectors": "no convergence flag in the library wrapper",
    }


def neural_vs_classical(records, classical) -> dict[str, Any]:
    """Tuned minus default, neural against the classical detectors of the tuning study."""
    neural = tca.table(records)
    old = tca.table(classical)
    out: dict[str, Any] = {}
    for arm in SHARED_ARMS:
        n_by, c_by = neural.get(arm, {}), old.get(arm, {})
        gaps, n_gain, c_gain = [], [], []
        for group in sorted(set(n_by) & set(c_by)):
            n = tca.paired({group: n_by[group]}, NEURAL, ("_tuned", ""))
            c = tca.paired({group: c_by[group]}, TUNED_CLASSICAL, ("_tuned", ""))
            if n and c:
                n_gain.append(n[0])
                c_gain.append(c[0])
                gaps.append(n[0] - c[0])
        out[arm] = {
            "tables": len(gaps),
            "neural_d1": tca.interval(n_gain),
            "classical_d1": tca.interval(c_gain),
            "neural_minus_classical": tca.interval(gaps),
        }
    return out


def default_selected_share(records) -> dict[str, Any]:
    rows = [
        r
        for r in records
        if r["completed"] and r.get("selection") and r["detector"].endswith("_tuned")
    ]
    shares = {}
    for name in sorted({r["detector"] for r in rows}):
        mine = [r for r in rows if r["detector"] == name]
        shares[name] = {
            "runs": len(mine),
            "default_chosen": sum(r["selection"]["chosen"] == {} for r in mine),
        }
    return shares


def contrast_b(records, classical) -> dict[str, Any]:
    """Best classical minus best neural per table and arm, at defaults and tuned."""
    new, old = tca.table(records), tca.table(classical)
    out: dict[str, Any] = {}
    for arm in SHARED_ARMS:
        defaults, tuned = [], []
        for group, found in old.get(arm, {}).items():
            mine = new.get(arm, {}).get(group, {})
            if not all(d in found for d in CLASSICAL) or not all(
                b in mine and f"{b}_tuned" in mine for b in NEURAL
            ):
                continue
            best_c = max(found[d] for d in CLASSICAL)
            best_c_tuned = max(
                max(found[d] for d in CLASSICAL if d not in TUNED_CLASSICAL),
                *(found[f"{d}_tuned"] for d in TUNED_CLASSICAL if f"{d}_tuned" in found),
            )
            defaults.append(best_c - max(mine[b] for b in NEURAL))
            tuned.append(best_c_tuned - max(mine[f"{b}_tuned"] for b in NEURAL))
        out[arm] = {"default_both": _with_sd(defaults), "tuned_both": _with_sd(tuned)}
    return out


def _with_sd(values: list[float]) -> dict[str, Any]:
    return {
        **tca.interval(values),
        "sd": float(np.std(values, ddof=1)) if len(values) > 1 else None,
    }


def analyse(main, seed2, seed3, classical, earlier) -> dict[str, Any]:
    return {
        "contrasts_recall": contrasts(main),
        "contrasts_recall_complete_pairs": contrasts(main, complete_only=True),
        "contrasts_auc": contrasts(main, "auc"),
        "contrasts_average_precision": contrasts(main, "ap"),
        "contrasts_false_share": contrasts(main, "false_share"),
        "budget_sensitivity": budget_sensitivity(main),
        "neural_vs_classical_tuning": neural_vs_classical(main, classical),
        "default_chosen": default_selected_share(main),
        "seed_sensitivity": seed_sensitivity({"main": main, "seed2": seed2, "seed3": seed3}),
        "transfer": transfer(main),
        "time_budget": time_budget(main + seed2 + seed3),
        "convergence": convergence(main + seed2 + seed3),
        "contrast_b_sensitivity": contrast_b(main, earlier),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("main", "seed2", "seed3"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--classical", type=Path, required=True, help="tuning study main results")
    parser.add_argument("--classical-spec", type=Path, required=True)
    parser.add_argument(
        "--earlier", type=Path, nargs="+", required=True, help="fifth study results"
    )
    parser.add_argument("--specs", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    names = {
        "main": "study_spec.json",
        "seed2": "study_spec_seed2.json",
        "seed3": "study_spec_seed3.json",
    }
    specs = {n: json.loads((args.specs / f).read_text()) for n, f in names.items()}
    runs = {n: load(getattr(args, n), specs[n]) for n in names}
    classical = tca.load(args.classical, json.loads(args.classical_spec.read_text()))
    # the stored classical defaults of the fifth study complete the classical family
    earlier = classical + [r for d in args.earlier for r in tca.load_earlier(d)]
    result = analyse(runs["main"], runs["seed2"], runs["seed3"], classical, earlier)
    args.output.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"planned": {n: len(r) for n, r in runs.items()}}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
