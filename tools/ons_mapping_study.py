"""Relations read from titles against relations read from the producer's tables.

Protocol: docs/roadmap/ONS_MAPPING_PROTOCOL_2026-12-30.md.

    python -m tools.ons_mapping_study --files DIR --mapping FILE --out FILE
"""

from __future__ import annotations

import argparse
import json
import re
import warnings
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from tools import ons_constraint_study as cons
from tools import ons_detector_study as det
from tools import ons_incident_study as ons

MAPPINGS = ("titles", "tables", "both", "screened")
METRICS = ("recall", "false_alerts", "precision", "specificity", "localisation", "auc")


def turnover_relations(titles: dict[str, str]) -> list[dict]:
    """Total = home (domestic) + exports, for series whose labels differ only in that word."""
    groups: dict[str, dict[str, str]] = {}
    for series, title in titles.items():
        item = re.match(r"UKProdTO: (.*) (TOTAL|HOME|EXPORT) \(£m", title)
        if item:
            groups.setdefault(item.group(1), {})[item.group(2)] = series
            continue
        total = re.match(r"UKManuf(TO|Dom|Exp): 10-33 ", title)
        if total:
            part = {"TO": "TOTAL", "Dom": "HOME", "Exp": "EXPORT"}[total.group(1)]
            groups.setdefault("manufacturing", {})[part] = series
    return [
        {"kind": "classification", "series": g["TOTAL"], "parts": [g["HOME"], g["EXPORT"]]}
        for g in groups.values()
        if len(g) == 3
    ]


def names(relation: dict) -> list[str]:
    own = [relation["series"], relation.get("current"), relation.get("volume")]
    return [s for s in [*own, *relation.get("parts", [])] if s]


def unique(relations: list[dict]) -> list[dict]:
    seen: dict[tuple, dict] = {}
    for r in relations:
        seen.setdefault((r["kind"], r["series"], tuple(sorted(r.get("parts", [])))), r)
    return list(seen.values())


def holds(table: pd.DataFrame, relation: dict) -> bool:
    """No value of the release breaks the relation beyond rounding."""
    if not set(names(relation)) <= set(table.columns):
        return True
    ratio = cons.residuals(table[names(relation)], [relation])[relation["kind"]]
    return not (ratio.to_numpy() > 1).any()


def mappings(dataset: str, titles: dict, published: list[dict], before: pd.DataFrame) -> dict:
    columns = set(before.columns)
    from_titles = cons.relations(dataset, titles)
    from_tables = [r for r in published if set(names(r)) <= columns]
    from_tables = unique(from_tables + turnover_relations(titles))
    both = unique(from_titles + from_tables)
    return {
        "titles": from_titles,
        "tables": from_tables,
        "both": both,
        "screened": [r for r in both if holds(before, r)],
    }


def localisation(positive: np.ndarray, negative: np.ndarray, weight: float) -> float:
    """Weighted share of wrong values among the k highest scores (k wrong); ties shared."""
    k = len(positive)
    taken = hit = 0.0
    scores = np.concatenate([positive, negative])
    for score in np.unique(scores)[::-1]:
        wrong = float(np.sum(positive == score))
        size = wrong + weight * float(np.sum(negative == score))
        share = min(1.0, (k - taken) / size)
        hit += share * wrong
        taken += share * size
        if taken >= k - 1e-9:
            break
    return hit / k


def measure(pos, neg, corrected, paired, limit: float, weight: float) -> dict:
    """pos, neg: scores of wrong and unchanged values; paired: positions in pos with a
    corrected value, whose scores are `corrected`."""
    flagged = pos > limit
    hit, false = float(np.mean(flagged)), float(np.mean(neg > limit))
    found, wrongly = hit * len(pos), false * len(neg) * weight
    seen = flagged[paired]
    return {
        "recall": hit,
        "false_alerts": false,
        "precision": found / (found + wrongly) if found + wrongly else None,
        "specificity": float(np.mean(corrected[seen] <= limit)) if seen.any() else None,
        "localisation": localisation(pos, neg, weight),
        "auc": det.auc(pos, neg),
    }


def status(res: dict, index: pd.MultiIndex, table: pd.DataFrame) -> np.ndarray:
    """Per value: unavailable, preserved or broken."""
    rows = table.index.get_indexer(index.get_level_values(0))
    cols = table.columns.get_indexer(index.get_level_values(1))
    worst = np.full(len(index), np.nan)
    for frame in res.values():
        worst = np.fmax(worst, frame.to_numpy()[rows, cols])
    return np.where(np.isnan(worst), "unavailable", np.where(worst > 1, "broken", "preserved"))


def score_incident(case: dict, text: str, tables: dict, found: dict) -> dict:
    version = case["version"]
    faulty, right, before = tables[version], tables[version + 1], tables[version - 1]
    _, moved, _, _, _, wrong = ons.labels(case, text, faulty, right)
    rng = np.random.default_rng(det.SEED)
    base = det.features(faulty, before)
    positive = base.index.intersection(det.keys(wrong))
    unchanged = base.index.difference(det.keys(moved))
    out: dict = {"key": case["key"], "wrong_cells": int(wrong.to_numpy().sum())}
    if not len(positive) or not len(unchanged):
        return out | {"results": {}}
    pick = rng.choice(len(unchanged), min(det.SAMPLE, len(unchanged)), replace=False)
    negative = unchanged[np.sort(pick)]
    weight = len(unchanged) / len(negative)
    corrected_base = det.features(right, before)
    pairs = positive.intersection(corrected_base.index)
    history_base = det.features(before, tables[version - 2])
    order = rng.permutation(len(history_base))
    train_at = order[: det.TRAIN]
    calibration_at = order[det.TRAIN : det.TRAIN + det.SAMPLE]
    if not len(calibration_at):
        calibration_at = train_at
    paired = positive.get_indexer(pairs)

    frames, states = {}, {}
    for name, relations in found.items():
        frames[name] = tuple(
            cons.with_residuals(f, t, relations)
            for f, t in ((base, faulty), (corrected_base, right), (history_base, before))
        )
        states[name] = status(cons.residuals(faulty, relations), positive, faulty)
    common = {
        "complete": (np.ones(len(positive), bool), np.ones(len(negative), bool)),
        "common": tuple(
            (
                frames["titles"][0].loc[i, "covered"] & frames["tables"][0].loc[i, "covered"]
            ).to_numpy(dtype=bool)
            for i in (positive, negative)
        ),
    }
    out["coverage"] = {n: int(np.sum(s != "unavailable")) for n, s in states.items()}
    out["status"] = {n: dict(Counter(s.tolist())) for n, s in states.items()}
    out["titles_to_tables"] = dict(
        Counter(f"{a}>{b}" for a, b in zip(states["titles"], states["tables"], strict=True))
    )
    out["relations"] = {n: len(r) for n, r in found.items()}
    out["positives"] = {p: int(keep_pos.sum()) for p, (keep_pos, _) in common.items()}
    results: dict = {p: {} for p in common}

    def record(arm: str, pos, neg, fixed, limit: float, constraint_rates=None) -> None:
        for population, (keep_pos, keep_neg) in common.items():
            if not keep_pos.any() or not keep_neg.any():
                continue
            inside = keep_pos[paired]
            positions = np.cumsum(keep_pos) - 1
            arguments = (
                pos[keep_pos],
                neg[keep_neg],
                fixed[inside],
                positions[paired[inside]],
            )
            row = measure(*arguments, limit, weight)
            if constraint_rates:
                rate = constraint_rates[population]
                cut = np.quantile(neg[keep_neg], 1 - rate)
                row["recall_at_check_rate"] = float(np.mean(pos[keep_pos] > cut))
            results[population][arm] = row

    for name, (now, fixed, _) in frames.items():
        record(
            f"check/{name}",
            now.loc[positive, "violation"].to_numpy(),
            now.loc[negative, "violation"].to_numpy(),
            fixed.loc[pairs, "violation"].to_numpy(),
            0.0,
        )
    regimes = {"none": (frames["both"], det.ALONE)} | {
        name: (frames[name], [*det.ALONE, *cons.KINDS]) for name in MAPPINGS
    }
    for regime, ((now, fixed, history), columns) in regimes.items():
        train, calibration = history.iloc[train_at], history.iloc[calibration_at]
        reference = "both" if regime == "none" else regime
        rates = {
            p: rows[f"check/{reference}"]["false_alerts"]
            for p, rows in results.items()
            if f"check/{reference}" in rows
        }
        for name, detector in (det.RULES | det.CLASSICAL).items():
            model = detector().fit(train[columns])
            pos, neg, right_scores = (
                model.score(f[columns]).to_numpy()
                for f in (now.loc[positive], now.loc[negative], fixed.loc[pairs])
            )
            limit = float(np.quantile(model.score(calibration[columns]).to_numpy(), 0.99))
            record(f"{regime}/{name}", pos, neg, right_scores, limit, rates)
    out["results"] = results
    return out


ARMS = [f"check/{m}" for m in MAPPINGS] + [
    f"{regime}/{family}" for regime in ("none", *MAPPINGS) for family in ("rules", "classical")
]
CONTRASTS = {
    "tables_check_minus_titles_check": ("check/tables", "check/titles"),
    "screened_check_minus_both_check": ("check/screened", "check/both"),
    "tables_residuals_minus_none": ("tables/classical", "none/classical"),
    "tables_residuals_minus_titles_residuals": ("tables/classical", "titles/classical"),
    "tables_check_minus_classical": ("check/tables", "none/classical"),
}


def family(rows: dict, arm: str, metric: str) -> float:
    regime, member = arm.split("/")
    if regime == "check":
        value = rows.get(arm, {}).get(metric)
        return np.nan if value is None else float(value)
    group = det.RULES if member == "rules" else det.CLASSICAL
    values = [rows.get(f"{regime}/{m}", {}).get(metric) for m in group]
    values = [v for v in values if v is not None]
    return float(np.mean(values)) if values else np.nan


def summarise(incidents: list[dict], population: str) -> dict:
    out: dict = {}
    for metric in (*METRICS, "recall_at_check_rate"):
        rows = [
            {"unit": det.CLUSTERS.get(i["key"], i["key"])}
            | {arm: family(i["results"][population], arm, metric) for arm in ARMS}
            for i in incidents
            if i["results"].get(population)
        ]
        means = pd.DataFrame(rows).groupby("unit").mean()
        entry = {"mean": means.mean().dropna().round(4).to_dict(), "contrasts": {}}
        for name, (left, right) in CONTRASTS.items():
            difference = (means[left] - means[right]).dropna()
            if len(difference):
                entry["contrasts"][name] = {
                    "mean": float(difference.mean()),
                    "interval": det.interval(difference.to_numpy(), list(difference.index)),
                    "units": len(difference),
                    "higher": int((difference > 0).sum()),
                    "lower": int((difference < 0).sum()),
                }
        out[metric] = entry
        out["units"] = len(means)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--files", type=Path, required=True)
    parser.add_argument("--mapping", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    published = json.loads(args.mapping.read_text())["relations"]
    notices = ons.notices(args.files / "pages")
    warnings.filterwarnings("ignore")
    incidents = []
    for case in ons.CASES:
        tables = det.load(args.files, case)
        text = notices[case["dataset"], case["version"]][1]
        if det.describe(case, text, tables) is None:
            continue
        titles = cons.metadata((args.files / "raw" / f"{case['key']}.csv").read_bytes())
        found = mappings(case["dataset"], titles, published, tables[case["version"] - 1])
        incidents.append(score_incident(case, text, tables, found))
        print(case["key"], incidents[-1].get("coverage"), flush=True)
    totals = {
        key: dict(sum((Counter(i.get(key, {})) for i in incidents), Counter()))
        for key in ("coverage", "titles_to_tables", "positives")
    }
    totals["wrong_cells"] = sum(i["wrong_cells"] for i in incidents)
    totals["status"] = {
        m: dict(sum((Counter(i.get("status", {}).get(m, {})) for i in incidents), Counter()))
        for m in MAPPINGS
    }
    out = {
        "totals": totals,
        "analysis": {p: summarise(incidents, p) for p in ("complete", "common")},
        "incidents": incidents,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
