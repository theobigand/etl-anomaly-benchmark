"""Registered analysis of the fit-cap study (exploratory_e8_fit_cap_2026-12-20).

Reads the attempt logs and result folders of the main run and the two seed replicates and builds
one record per planned (table, arm, detector, cap) cell; failed, timed-out and missing cells stay
in the denominator with recall 0. Computes the quantities fixed in the registration: paired
contrasts of a cap against no cap with 90 percent cluster-bootstrap intervals over tables, the
learning-curve slope, the share of the variation explained by the detector, the cap and their
interaction, detector rankings by cap, false alerts, cost and scalability, convergence, seed
stability, the reproducibility check against the fifth and sixth studies, and the timeout limits.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import kendalltau

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import campaign_runner as cr  # noqa: E402

from tools import tuning_contrast_analysis as tca  # noqa: E402

CLASSICAL = ("iforest", "hbos", "lof", "knn")
NEURAL = ("autoencoder", "vae", "deep_svdd", "lunar")
LEARNED = (*CLASSICAL, *NEURAL)
RULES = ("zscore", "iqr")
REGISTERED = tca.REGISTERED_ARM
#: caps that bind on every table of the panel (the 50,000 cap does not bind on the three smaller)
COMMON = (2000, 5000, 20000, 0)
FAMILIES = {"classical": CLASSICAL, "neural": NEURAL}


def load(directory: Path, spec: dict[str, Any]) -> list[dict[str, Any]]:
    """One record per planned cell (the status is that of the last logged attempt)."""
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
        train = next(p["train_rows"] for p in spec["participations"] if p["group"] == row["group"])
        cap = row.get("fit_cap", 0)
        record: dict[str, Any] = {
            "group": row["group"],
            "detector": row["detector"],
            "arm": tca.arm_of(row),
            "cap": cap,
            "fit_rows": cap or train,
            "status": last.get(key, "missing"),
            "attempts": attempts.get(key, 0),
            "recall": 0.0,
            "completed": False,
        }
        result = directory / key / "result.json"
        if result.is_file():
            run = json.loads(result.read_text())
            audit = run.get("detector_audit") or {}
            settings = audit.get("settings") or {}
            record |= {
                "completed": True,
                "status": "completed",
                "recall": float(run["recall_at_k"]),
                "seconds": run["runtime"]["seconds"],
                "rss": run["runtime"]["peak_rss_mb"],
                "non_finite": int(audit.get("non_finite_scores", 0)),
                "converged": settings.get("converged"),
                "n_iter": settings.get("n_iter"),
                "fit_rows": (audit.get("fit") or {}).get("fit_rows", record["fit_rows"]),
                **tca.score_metrics(directory / key, run),
            }
        records.append(record)
    return records


def table(records, metric="recall", complete_only=False):
    """arm -> group -> (detector, cap) -> value; an incomplete cell is 0 (or absent)."""
    out: dict[str, dict[str, dict[tuple[str, int], float]]] = {}
    for r in records:
        if complete_only and not r["completed"]:
            continue
        value = r.get(metric, 0.0) if r["completed"] else 0.0
        out.setdefault(r["arm"], {}).setdefault(r["group"], {})[(r["detector"], r["cap"])] = value
    return out


def pooled(by_group, detectors, cap, ref=0) -> list[float]:
    """Per table: mean over ``detectors`` of value(cap) - value(ref); tables lacking a cell skip."""
    out = []
    for found in by_group.values():
        diffs = [
            found[(d, cap)] - found[(d, ref)]
            for d in detectors
            if (d, cap) in found and (d, ref) in found
        ]
        if len(diffs) == len(detectors):
            out.append(float(np.mean(diffs)))
    return out


def reading(ci: dict[str, Any]) -> str:
    if ci["lo90"] is None:
        return "undetermined: too few tables"
    if ci["hi90"] < 0:
        return "capped is lower"
    return "capped is higher" if ci["lo90"] > 0 else "no detectable change"


def contrasts(records, metric="recall", complete_only=False) -> dict[str, Any]:
    """Per arm, family and detector, the contrast of every cap against no cap."""
    out: dict[str, Any] = {}
    caps = sorted({r["cap"] for r in records if r["cap"]})
    for arm, by_group in sorted(table(records, metric, complete_only).items()):
        entry: dict[str, Any] = {}
        groups = {**{f: FAMILIES[f] for f in FAMILIES}, **{d: (d,) for d in LEARNED}}
        for name, detectors in groups.items():
            for cap in caps:
                ci = tca.interval(pooled(by_group, detectors, cap))
                entry[f"{name}/{cap}"] = {**ci, "reading": reading(ci)}
        out[arm] = entry
    return out


def slope(records, detector: str, arm: str = REGISTERED, metric: str = "recall") -> list[float]:
    """Per table, the least-squares slope of the metric on log10(fit rows) over the cap levels."""
    out = []
    for group in sorted({r["group"] for r in records}):
        points = sorted(
            (r["fit_rows"], r.get(metric, 0.0) if r["completed"] else 0.0)
            for r in records
            if r["group"] == group and r["detector"] == detector and r["arm"] == arm
        )
        if len(points) >= 3:
            out.append(
                float(np.polyfit(np.log10([n for n, _ in points]), [v for _, v in points], 1)[0])
            )
    return out


def variance_shares(by_group, detectors=LEARNED, caps=COMMON) -> dict[str, float] | None:
    """Sequential sums of squares of the table-centred recall: detector, cap, interaction."""
    mats = []
    for found in by_group.values():
        if all((d, c) in found for d in detectors for c in caps):
            mats.append([[found[(d, c)] for c in caps] for d in detectors])
    if len(mats) < 3:
        return None
    x = np.asarray(mats, dtype=float)
    x = x - x.mean(axis=(1, 2), keepdims=True)  # the table effect is removed
    d_mean, c_mean = x.mean(axis=(0, 2)), x.mean(axis=(0, 1))
    cell = x.mean(axis=0)
    t, nd, nc = x.shape
    ss_det = t * nc * float((d_mean**2).sum())
    ss_cap = t * nd * float((c_mean**2).sum())
    ss_int = t * float(((cell - d_mean[:, None] - c_mean[None, :]) ** 2).sum())
    total = float((x**2).sum())
    if total == 0:
        return None
    rest = max(total - ss_det - ss_cap - ss_int, 0.0)
    return {
        "detector": ss_det / total,
        "cap": ss_cap / total,
        "interaction": ss_int / total,
        "within_cell_and_residual": rest / total,
    }


def share_intervals(by_group) -> dict[str, Any]:
    point = variance_shares(by_group)
    if point is None:
        return {"tables": len(by_group), "shares": None}
    groups = [g for g, f in by_group.items() if all((d, c) in f for d in LEARNED for c in COMMON)]
    rng = np.random.default_rng(tca.SEED)
    draws: dict[str, list[float]] = {k: [] for k in point}
    for _ in range(tca.RESAMPLES):
        pick = rng.integers(0, len(groups), len(groups))
        share = variance_shares({i: by_group[groups[j]] for i, j in enumerate(pick)})
        if share:
            for k, v in share.items():
                draws[k].append(v)
    return {
        "tables": len(groups),
        "shares": {
            k: {
                "point": point[k],
                "lo90": float(np.percentile(v, 5)),
                "hi90": float(np.percentile(v, 95)),
            }
            for k, v in draws.items()
            if v
        },
    }


def rankings(by_group, metric_name="recall") -> dict[str, Any]:
    """Mean value per detector at each cap over the tables where the cap is planned; ranks; tau."""
    levels = sorted({c for f in by_group.values() for _, c in f if c}) + [0]
    means: dict[int, dict[str, float]] = {}
    for cap in levels:
        rows = [f for f in by_group.values() if all((d, cap) in f for d in LEARNED)]
        if rows:
            means[cap] = {d: float(np.mean([f[(d, cap)] for f in rows])) for d in LEARNED}
    out: dict[str, Any] = {"levels": {}}
    ref = means.get(0)
    for cap, found in means.items():
        order = sorted(LEARNED, key=lambda d: (-found[d], d))
        entry = {
            "mean": found,
            "order": order,
            "best_classical": max(CLASSICAL, key=lambda d: (found[d], d)),
            "best_neural": max(NEURAL, key=lambda d: (found[d], d)),
            "better_family": "classical"
            if max(found[d] for d in CLASSICAL) >= max(found[d] for d in NEURAL)
            else "neural",
        }
        if ref is not None and cap != 0:
            tau = kendalltau([found[d] for d in LEARNED], [ref[d] for d in LEARNED])[0]
            entry["kendall_tau_vs_no_cap"] = None if np.isnan(tau) else float(tau)
        out["levels"][str(cap)] = entry
    return out


def cost(records) -> dict[str, Any]:
    """Median seconds and memory per (detector, cap), the log-log slope and timeout shares."""
    out: dict[str, Any] = {"cells": {}, "slope_seconds_on_fit_rows": {}}
    for d in sorted({r["detector"] for r in records}):
        for cap in sorted({r["cap"] for r in records if r["detector"] == d}):
            rows = [r for r in records if r["detector"] == d and r["cap"] == cap]
            done = [r for r in rows if r["completed"]]
            out["cells"][f"{d}/{cap}"] = {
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
    for d in LEARNED:
        slopes = []
        for group in {r["group"] for r in records}:
            pts = sorted(
                (r["fit_rows"], r["seconds"])
                for r in records
                if r["detector"] == d
                and r["group"] == group
                and r["completed"]
                and r["seconds"] > 0
                and r["arm"] == REGISTERED
            )
            if len(pts) >= 3:
                slopes.append(
                    float(
                        np.polyfit(np.log10([a for a, _ in pts]), np.log10([b for _, b in pts]), 1)[
                            0
                        ]
                    )
                )
        out["slope_seconds_on_fit_rows"][d] = tca.interval(slopes)
    return out


def convergence(records) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for d in NEURAL:
        for cap in sorted({r["cap"] for r in records if r["detector"] == d}):
            done = [r for r in records if r["detector"] == d and r["cap"] == cap and r["completed"]]
            flags = [r["converged"] for r in done if r["converged"] is not None]
            out[f"{d}/{cap}"] = {
                "runs": len(done),
                "with_flag": len(flags),
                "converged": int(sum(bool(f) for f in flags)),
                "non_finite_runs": sum(1 for r in done if r["non_finite"]),
            }
    return out


def seed_stability(runs: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    """Between-seed spread of the registered-arm recall per detector and cap."""
    tabs = {n: table(r).get(REGISTERED, {}) for n, r in runs.items()}
    cells: dict[tuple[str, str, int], list[float]] = {}
    for tab in tabs.values():
        for group, found in tab.items():
            for (d, cap), v in found.items():
                if d in LEARNED:
                    cells.setdefault((group, d, cap), []).append(v)
    full = {k: v for k, v in cells.items() if len(v) == len(tabs)}
    out: dict[str, Any] = {"seeds": len(tabs), "sd": {}}
    for d in LEARNED:
        for cap in sorted({k[2] for k in full}):
            sds = [np.std(v, ddof=1) for (g, dd, c), v in full.items() if dd == d and c == cap]
            if sds:
                out["sd"][f"{d}/{cap}"] = {
                    "cells": len(sds),
                    "mean_between_seed_sd": float(np.mean(sds)),
                }
    per_group: dict[str, list[float]] = {}
    for (g, d, c), v in full.items():
        if c == 5000:
            ref = full.get((g, d, 0))
            if ref is not None:
                per_group.setdefault(g, []).append(float(np.std(v, ddof=1) - np.std(ref, ddof=1)))
    out["sd_5000_minus_no_cap"] = tca.interval([float(np.mean(v)) for v in per_group.values()])
    signs = []
    for (g, d, c), v in full.items():
        ref = full.get((g, d, 0))
        if c == 5000 and ref is not None:
            signs.append(len({int(np.sign(a - b)) for a, b in zip(v, ref, strict=True)}) == 1)
    out["same_sign_share_5000"] = float(np.mean(signs)) if signs else None
    return out


def reproducibility(main, earlier) -> dict[str, Any]:
    """Uncapped cells of the main series against the stored fifth and sixth study runs."""
    stored = {(r["group"], r["detector"], r["arm"]): r["recall"] for r in earlier}
    out: dict[str, Any] = {}
    for d in (*RULES, *LEARNED):
        pairs = [
            (r["recall"], stored[(r["group"], d, r["arm"])])
            for r in main
            if r["detector"] == d
            and r["cap"] == 0
            and r["completed"]
            and (r["group"], d, r["arm"]) in stored
        ]
        out[d] = {
            "compared": len(pairs),
            "identical": sum(a == b for a, b in pairs),
            "max_abs_difference": max((abs(a - b) for a, b in pairs), default=None),
        }
    return out


def scalability_limits(records) -> dict[str, Any]:
    out = {}
    for d in ("lof", "knn"):
        rows = [r for r in records if r["detector"] == d]
        done = [r["fit_rows"] for r in rows if r["completed"]]
        late = [r["fit_rows"] for r in rows if not r["completed"] and r["status"] == "timeout"]
        out[d] = {
            "largest_completed_fit_rows": max(done, default=None),
            "smallest_timeout_fit_rows": min(late, default=None),
            "timeouts": len(late),
        }
    return out


def analyse(main, seed2, seed3, earlier) -> dict[str, Any]:
    registered = table(main).get(REGISTERED, {})
    return {
        "denominators": cost(main + seed2 + seed3)["cells"],
        "contrasts_recall": contrasts(main),
        "contrasts_recall_complete_pairs": contrasts(main, complete_only=True),
        "contrasts_false_share": contrasts(main, "false_share"),
        "contrasts_auc": contrasts(main, "auc"),
        "learning_curve_slope_per_decade": {d: tca.interval(slope(registered, d)) for d in LEARNED},
        "variance_shares_registered_arm": share_intervals(registered),
        "rankings_registered_arm": rankings(registered),
        "rankings_shift_arm": rankings(table(main).get("shift:2.0", {})),
        "cost": cost(main),
        "convergence": convergence(main + seed2 + seed3),
        "seed_stability": seed_stability({"main": main, "seed2": seed2, "seed3": seed3}),
        "reproducibility_vs_earlier_studies": reproducibility(main, earlier),
        "scalability_limits": scalability_limits(main + seed2 + seed3),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("main", "seed2", "seed3"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--earlier", type=Path, nargs="+", required=True)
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
    earlier = [r for d in args.earlier for r in tca.load_earlier(d)]
    result = analyse(runs["main"], runs["seed2"], runs["seed3"], earlier)
    args.output.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"planned": {n: len(r) for n, r in runs.items()}}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
