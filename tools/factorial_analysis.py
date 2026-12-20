"""Registered analysis of the factorial pilot (exploratory_e10_factorial_2026-12-20).

Builds one record per planned cell (table, arm, detector, resource level) from the attempt logs and
result folders; failures and timeouts stay in the denominator with recall 0. Computes the quantities
fixed in the registration: the equal-resource and the best-achievable comparisons reported
separately, the resource interaction, anomaly operator and intensity effects, variance shares of
family, resource level and arm, rankings, cost and the replicate check.
"""

from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import kendalltau

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import campaign_runner as cr  # noqa: E402

from tools import factorial_pilot_spec as fp  # noqa: E402
from tools import tuning_contrast_analysis as tca  # noqa: E402

FAMILIES = ("constraint_rule", "statistical_rule", "classical", "neural")
LEARNED_FAMILIES = ("classical", "neural")
LEVELS = ("capped", "uncapped", "tuned")
#: the two comparisons: level of the rules, level of the learned families
COMPARISONS = {"equal_resource": ("capped", "capped"), "best_achievable": ("uncapped", "tuned")}
PAIRS = (
    ("classical", "neural"),
    ("classical", "statistical_rule"),
    ("neural", "statistical_rule"),
    ("classical", "constraint_rule"),
    ("neural", "constraint_rule"),
)
REGISTERED = tca.REGISTERED_ARM
OPERATORS = {"scale": ("scale:3.0", "scale:30.0"), "shift": ("shift:2.0", "shift:8.0")}
SEED_ARMS = (REGISTERED, "shift:2.0")
INJECTED_ARMS = (*OPERATORS["scale"], *OPERATORS["shift"])


def reading(ci: dict[str, Any]) -> str:
    if ci["lo90"] is None:
        return "undetermined: too few tables"
    if ci["lo90"] > 0:
        return "first is higher"
    return "first is lower" if ci["hi90"] < 0 else "no detectable difference"


def load(directory: Path, spec: dict[str, Any]) -> list[dict[str, Any]]:
    """One record per planned cell, with its family and resource level."""
    last: dict[str, str] = {}
    attempts: dict[str, int] = {}
    for log in sorted(directory.glob("attempts*.jsonl")):
        for line in log.read_text().splitlines():
            entry = json.loads(line)
            key = entry["digest"][:16]
            last[key], attempts[key] = entry["status"], attempts.get(key, 0) + 1
    records = []
    for row in cr.expand(spec):
        key = cr.config_for(row, spec).digest()[:16]
        base, level = fp.level_of(row["detector"], row.get("fit_cap", 0))
        record: dict[str, Any] = {
            "group": row["group"],
            "detector": base,
            "level": level,
            "family": fp.FAMILY[base],
            "arm": tca.arm_of(row),
            "status": last.get(key, "missing"),
            "attempts": attempts.get(key, 0),
            "recall": 0.0,
            "completed": False,
        }
        result = directory / key / "result.json"
        if result.is_file():
            run = json.loads(result.read_text())
            record |= {
                "completed": True,
                "status": "completed",
                "recall": float(run["recall_at_k"]),
                "seconds": run["runtime"]["seconds"],
                "rss": run["runtime"]["peak_rss_mb"],
                **tca.score_metrics(directory / key, run),
            }
        records.append(record)
    return records


def family_values(records, arm, metric="recall", complete_only=False, best=False):
    """group -> (rule level, learned level) -> family -> mean (or best) over its detectors."""
    cells: dict[tuple[str, str, str], list[float]] = {}
    for r in records:
        if r["arm"] != arm or (complete_only and not r["completed"]):
            continue
        value = r.get(metric, 0.0) if r["completed"] else 0.0
        cells.setdefault((r["group"], r["family"], r["level"]), []).append(value)
    agg = max if best else np.mean
    out: dict[str, dict[str, dict[str, float]]] = {}
    for name, (rule_level, learned_level) in COMPARISONS.items():
        for (group, family, level), values in cells.items():
            wanted = rule_level if family.endswith("rule") else learned_level
            if level == wanted:
                out.setdefault(group, {}).setdefault(name, {})[family] = float(agg(values))
    return out


def comparison_contrasts(records, arms, metric="recall", complete_only=False, best=False):
    """comparison -> pair -> interval of first minus second over tables (pooled over ``arms``)."""
    per_arm = {a: family_values(records, a, metric, complete_only, best) for a in arms}
    out: dict[str, Any] = {}
    for name in COMPARISONS:
        entry = {}
        for first, second in PAIRS:
            by_table: dict[str, list[float]] = {}
            for found in per_arm.values():
                for group, comp in found.items():
                    f = comp.get(name, {})
                    if first in f and second in f:
                        by_table.setdefault(group, []).append(f[first] - f[second])
            ci = tca.interval([float(np.mean(v)) for v in by_table.values()])
            entry[f"{first}-{second}"] = {**ci, "reading": reading(ci)}
        out[name] = entry
    return out


def resource_interaction(records, arms) -> dict[str, Any]:
    """Best-achievable contrast minus equal-resource contrast, per pair, over tables."""
    per_arm = {a: family_values(records, a) for a in arms}
    out = {}
    for first, second in PAIRS:
        by_table: dict[str, list[float]] = {}
        for found in per_arm.values():
            for group, comp in found.items():
                e, b = comp.get("equal_resource", {}), comp.get("best_achievable", {})
                if all(x in e and x in b for x in (first, second)):
                    by_table.setdefault(group, []).append(
                        (b[first] - b[second]) - (e[first] - e[second])
                    )
        out[f"{first}-{second}"] = tca.interval([float(np.mean(v)) for v in by_table.values()])
    ranking_changes = {}
    a = comparison_contrasts(records, arms)
    for pair, ci in out.items():
        e, b = a["equal_resource"][pair], a["best_achievable"][pair]
        opposite = {e["reading"], b["reading"]} == {"first is higher", "first is lower"}
        ranking_changes[pair] = bool(opposite and (ci["lo90"] or 0) * (ci["hi90"] or 0) > 0)
    return {"difference_of_differences": out, "ranking_changes": ranking_changes}


def _mean_over(fam, name, family, arms, group):
    """Mean of the family value over ``arms`` for a table, or None if an arm lacks it."""
    values = [fam[a].get(group, {}).get(name, {}).get(family) for a in arms]
    return None if any(v is None for v in values) else float(np.mean(values))


def operator_effects(records) -> dict[str, Any]:
    """Scale minus shift and high minus low intensity per family and comparison level."""
    out: dict[str, Any] = {}
    fam = {arm: family_values(records, arm) for arm in INJECTED_ARMS}
    groups = sorted(set.intersection(*(set(fam[a]) for a in fam)))
    for name in COMPARISONS:
        for family in FAMILIES:

            def mean(arms, g, name=name, family=family):
                return _mean_over(fam, name, family, arms, g)

            effects = {
                "scale_minus_shift": [
                    (mean(OPERATORS["scale"], g), mean(OPERATORS["shift"], g)) for g in groups
                ],
                **{
                    f"{op}_high_minus_low": [(mean(arms[1:], g), mean(arms[:1], g)) for g in groups]
                    for op, arms in OPERATORS.items()
                },
            }
            out[f"{name}/{family}"] = {
                key: tca.interval([a - b for a, b in pairs if a is not None and b is not None])
                for key, pairs in effects.items()
            }
    return out


def variance_shares(records, arms=(*INJECTED_ARMS, REGISTERED)):
    """Shares of table-centred recall: family, level, arm and their two-way interactions."""
    cells: dict[tuple[str, str, str, str], list[float]] = {}
    for r in records:
        if r["family"] in LEARNED_FAMILIES and r["arm"] in arms:
            cells.setdefault((r["group"], r["family"], r["level"], r["arm"]), []).append(
                r["recall"]
            )
    groups = sorted({k[0] for k in cells})
    keys = list(itertools.product(LEARNED_FAMILIES, LEVELS, arms))
    full = [g for g in groups if all((g, *k) in cells for k in keys)]
    if len(full) < 3:
        return {"tables": len(full), "shares": None}

    def shares(chosen):
        x = np.array(
            [
                [
                    [[np.mean(cells[(g, f, lv, a)]) for a in arms] for lv in LEVELS]
                    for f in LEARNED_FAMILIES
                ]
                for g in chosen
            ]
        )
        x = x - x.mean(axis=(1, 2, 3), keepdims=True)
        total = float((x**2).sum())
        if total == 0:
            return None
        t, nf, nl, na = x.shape
        m_f, m_l, m_a = x.mean(axis=(0, 2, 3)), x.mean(axis=(0, 1, 3)), x.mean(axis=(0, 1, 2))
        fl, fa, la = x.mean(axis=(0, 3)), x.mean(axis=(0, 2)), x.mean(axis=(0, 1))
        ss = {
            "family": t * nl * na * float((m_f**2).sum()),
            "level": t * nf * na * float((m_l**2).sum()),
            "arm": t * nf * nl * float((m_a**2).sum()),
            "family_x_level": t * na * float(((fl - m_f[:, None] - m_l[None, :]) ** 2).sum()),
            "family_x_arm": t * nl * float(((fa - m_f[:, None] - m_a[None, :]) ** 2).sum()),
            "level_x_arm": t * nf * float(((la - m_l[:, None] - m_a[None, :]) ** 2).sum()),
        }
        ss["rest"] = max(total - sum(ss.values()), 0.0)
        return {k: v / total for k, v in ss.items()}

    point = shares(full)
    rng = np.random.default_rng(tca.SEED)
    draws: dict[str, list[float]] = {k: [] for k in (point or {})}
    for _ in range(tca.RESAMPLES):
        s = shares([full[i] for i in rng.integers(0, len(full), len(full))])
        if s:
            for k, v in s.items():
                draws[k].append(v)
    return {
        "tables": len(full),
        "shares": None
        if point is None
        else {
            k: {
                "point": point[k],
                "lo90": float(np.percentile(v, 5)),
                "hi90": float(np.percentile(v, 95)),
            }
            for k, v in draws.items()
        },
    }


def rankings(records) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for level in LEVELS:
        means: dict[str, float] = {}
        for d in sorted({r["detector"] for r in records if r["level"] == level}):
            vals = [r["recall"] for r in records if r["detector"] == d and r["level"] == level]
            means[d] = float(np.mean(vals))
        out[level] = {"mean_recall": means, "order": sorted(means, key=lambda d: (-means[d], d))}
    shared = sorted(set(out["capped"]["mean_recall"]) & set(out["tuned"]["mean_recall"]))
    tau = (
        kendalltau(
            [out["capped"]["mean_recall"][d] for d in shared],
            [out["tuned"]["mean_recall"][d] for d in shared],
        )[0]
        if len(shared) > 2
        else None
    )
    out["kendall_tau_capped_vs_tuned"] = None if tau is None or np.isnan(tau) else float(tau)
    return out


def cost(records) -> dict[str, Any]:
    out: dict[str, Any] = {"cells": {}, "multiple": {}}
    for family in FAMILIES:
        for level in LEVELS:
            rows = [r for r in records if r["family"] == family and r["level"] == level]
            if not rows:
                continue
            done = [r for r in rows if r["completed"]]
            out["cells"][f"{family}/{level}"] = {
                "planned": len(rows),
                "completed": len(done),
                "attempts": sum(r["attempts"] for r in rows),
                "not_completed": {
                    s: sum(r["status"] == s for r in rows)
                    for s in sorted({r["status"] for r in rows if not r["completed"]})
                },
                "median_seconds": float(np.median([r["seconds"] for r in done])) if done else None,
                "median_rss_mb": float(np.median([r["rss"] for r in done])) if done else None,
            }
    for family in LEARNED_FAMILIES:
        tuned = out["cells"].get(f"{family}/tuned", {}).get("median_seconds")
        for ref in ("capped", "uncapped"):
            base = out["cells"].get(f"{family}/{ref}", {}).get("median_seconds")
            out["multiple"][f"{family}/tuned_over_{ref}"] = tuned / base if tuned and base else None
    return out


def replicate(main, seed2) -> dict[str, Any]:
    out: dict[str, Any] = {}
    groups = {r["group"] for r in seed2}
    arms = [a for a in SEED_ARMS if any(r["arm"] == a for r in seed2)]
    first = comparison_contrasts([r for r in main if r["group"] in groups], arms)
    second = comparison_contrasts(seed2, arms)
    for name in COMPARISONS:
        for first_family, second_family in PAIRS:
            pair = f"{first_family}-{second_family}"
            a, b = first[name][pair]["mean"], second[name][pair]["mean"]
            out[f"{name}/{pair}"] = {
                "main_mean": a,
                "replicate_mean": b,
                "same_sign": None if a is None or b is None else bool(np.sign(a) == np.sign(b)),
            }
    return out


def analyse(main, seed2) -> dict[str, Any]:
    arms = tuple(sorted({r["arm"] for r in main}))
    operators = INJECTED_ARMS
    return {
        "denominators_and_cost": cost(main + seed2),
        "comparison_by_arm": {a: comparison_contrasts(main, (a,)) for a in arms},
        "comparison_pooled_injected_arms": comparison_contrasts(main, operators),
        "comparison_pooled_injected_arms_best_of_family": comparison_contrasts(
            main, operators, best=True
        ),
        "comparison_complete_pairs": comparison_contrasts(main, operators, complete_only=True),
        "comparison_false_share": comparison_contrasts(main, operators, "false_share"),
        "comparison_auc": comparison_contrasts(main, operators, "auc"),
        "resource_interaction": resource_interaction(main, operators),
        "resource_interaction_registered_arm": resource_interaction(main, (REGISTERED,)),
        "operator_and_intensity_effects": operator_effects(main),
        "variance_shares": variance_shares(main),
        "rankings": rankings(main),
        "replicate": replicate(main, seed2),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--main", type=Path, required=True)
    parser.add_argument("--seed2", type=Path, required=True)
    parser.add_argument("--specs", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    specs = {
        "main": json.loads((args.specs / "study_spec.json").read_text()),
        "seed2": json.loads((args.specs / "study_spec_seed2.json").read_text()),
    }
    runs = {n: load(getattr(args, n), specs[n]) for n in specs}
    args.output.write_text(
        json.dumps(analyse(runs["main"], runs["seed2"]), indent=1, sort_keys=True) + "\n"
    )
    print(json.dumps({"planned": {n: len(r) for n, r in runs.items()}}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
