"""Documented relations against detectors on the ONS processing corrections (#563).

Protocol: docs/roadmap/ONS_CONSTRAINTS_PROTOCOL_2026-12-29.md.

    python -m tools.ons_constraint_study relations --files DIR --out FILE
    python -m tools.ons_constraint_study run --files DIR --out FILE
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import warnings
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from tools import ons_detector_study as det
from tools import ons_incident_study as ons

FLOW_DATASETS = {"ct", "cxnv", "qna", "ukea"}
# Titles that name a stock, a rate or a ratio are not sums over the year.
NOT_A_FLOW = re.compile(
    r"(?i)level|stock|outstanding|end period|position|IIP|IDEF|deflator|index|growth|per cent|"
    r"percentage|%|per head|ratio|rate|balance sheet"
)
ADDITIVE = re.compile(r"(?<![A-Za-z])(CP|CVM|CPSA|CPNSA|CVMSA|CVMNSA)(?![a-z])|Current price")
MEASURE = re.compile(r"\s*(?<![A-Za-z])(CP|CVM|IDEF)(?![A-Za-z]).*$")
COICOP = re.compile(r"^\s*(\d\d(?:\.\d\d?)*)\s")
LFS = re.compile(r"^LFS: (Economically active|In employment|Unemployed): (.*)$")
KINDS = ("temporal_sum", "temporal_mean", "deflator", "classification", "labour_force")


def metadata(data: bytes) -> dict[str, str]:
    """Series identifier to published title."""
    rows = csv.reader(io.StringIO(data.decode("utf-8", errors="replace")))
    head = {r[0]: r[1:] for _, r in zip(range(3), rows, strict=False) if r}
    return dict(zip(head.get("CDID", []), head.get("Title", []), strict=False))


def adjustment(title: str) -> str:
    return "NSA" if re.search(r"NSA|Not seasonally", title, re.I) else "SA"


def stem(title: str) -> str:
    return re.sub(r"[^a-z0-9]", "", MEASURE.sub("", title).lower())


def relations(dataset: str, titles: dict[str, str]) -> list[dict]:
    """Every documented relation the titles allow; no published value is read."""
    out: list[dict] = []
    if dataset in FLOW_DATASETS:
        out += [
            {"kind": "temporal_sum", "series": s}
            for s, t in titles.items()
            if ADDITIVE.search(t) and not NOT_A_FLOW.search(t)
        ]
    if dataset == "mm23":
        out += [
            {"kind": "temporal_mean", "series": s}
            for s, t in titles.items()
            if re.match(r"(CPI|CPIH) INDEX ", t)
        ]
    if dataset == "ct":
        found: dict[tuple, dict[str, str]] = {}
        for series, title in titles.items():
            match = re.search(r"(?<![A-Za-z])(CP|CVM|IDEF)(?![A-Za-z])", title)
            if match:
                found.setdefault((stem(title), adjustment(title)), {})[match.group(1)] = series
        out += [
            {
                "kind": "deflator",
                "series": group["IDEF"],
                "current": group["CP"],
                "volume": group["CVM"],
            }
            for group in found.values()
            if len(group) == 3
        ]
        coded: dict[tuple, str] = {}
        for series, title in titles.items():
            code = COICOP.match(title)
            if code and re.search(r"(?<![A-Za-z])CP(?![A-Za-z])", title):
                coded[code.group(1), adjustment(title)] = series
        for (code, adj), series in coded.items():
            children = [
                s
                for (c, a), s in coded.items()
                if a == adj and c.rsplit(".", 1)[0] == code and c != code
            ]
            if children:
                out.append({"kind": "classification", "series": series, "parts": children})
    if dataset == "lms":
        groups: dict[str, dict[str, str]] = {}
        for series, title in titles.items():
            match = LFS.match(title)
            if match:
                groups.setdefault(match.group(2), {})[match.group(1)] = series
        out += [
            {
                "kind": "labour_force",
                "series": group["Economically active"],
                "parts": [group["In employment"], group["Unemployed"]],
            }
            for group in groups.values()
            if len(group) == 3
        ]
    return out


def units(table: pd.DataFrame) -> pd.Series:
    """The last published decimal place of each series, from the figures themselves."""
    values = table.to_numpy(dtype=float)
    out = np.full(values.shape[1], 1e-4)
    for places in (3, 2, 1, 0):
        exact = np.nan_to_num(np.abs(values - np.round(values, places))) < 1e-9
        out[exact.all(axis=0)] = 10.0**-places
    return pd.Series(out, index=table.columns)


def residuals(table: pd.DataFrame, found: list[dict]) -> dict[str, pd.DataFrame]:
    """Per kind, |difference| / rounding bound on every cell that takes part; NaN elsewhere."""
    unit = units(table)
    out = {k: np.full(table.shape, np.nan) for k in KINDS}
    values = table.to_numpy(dtype=float)
    column = {name: i for i, name in enumerate(table.columns)}
    row = {name: i for i, name in enumerate(table.index)}

    def mark(kind: str, rows, cols, ratio: float) -> None:
        for r in rows:
            for c in cols:
                out[kind][r, c] = np.fmax(out[kind][r, c], ratio)

    years = sorted({p for p in table.index if len(p) == 4})
    parts_of = {
        "temporal_sum": [[f"{y} Q{q}" for q in range(1, 5)] for y in years],
        "temporal_mean": [[f"{y} {m}" for m in ons.MONTHS] for y in years],
    }
    for relation in found:
        kind, c = relation["kind"], column.get(relation["series"])
        if c is None:
            continue
        u = unit.iloc[c]
        if kind in parts_of:
            for year, periods in zip(years, parts_of[kind], strict=True):
                if not all(p in row for p in periods):
                    continue
                rows = [row[p] for p in periods]
                parts, whole = values[rows, c], values[row[year], c]
                if np.isnan(parts).any() or np.isnan(whole):
                    continue
                total = parts.sum() if kind == "temporal_sum" else parts.mean()
                bound = 0.5 * u * (len(periods) + 1 if kind == "temporal_sum" else 2)
                mark(kind, [row[year], *rows], [c], abs(whole - total) / bound)
            continue
        if kind == "deflator":
            cp, vol = column.get(relation["current"]), column.get(relation["volume"])
            if cp is None or vol is None:
                continue
            for r in range(len(table)):
                i, p, v = values[r, c], values[r, cp], values[r, vol]
                if np.isnan([i, p, v]).any() or v == 0:
                    continue
                bound = 0.5 * u + 50 * (unit.iloc[cp] / abs(v) + unit.iloc[vol] * abs(p) / v**2)
                mark(kind, [r], [c, cp, vol], abs(i - 100 * p / v) / bound)
            continue
        cols = [column.get(s) for s in relation["parts"]]
        if None in cols:
            continue
        parts = values[:, cols]
        difference = np.abs(
            values[:, c] - parts @ np.asarray(relation.get("signs", [1] * len(cols)))
        )
        bound = 0.5 * (u + unit.iloc[cols].sum())
        for r in np.flatnonzero(~np.isnan(difference)):
            mark(kind, [r], [c, *cols], difference[r] / bound)
    return {k: pd.DataFrame(v, index=table.index, columns=table.columns) for k, v in out.items()}


def with_residuals(features: pd.DataFrame, table: pd.DataFrame, found: list[dict]) -> pd.DataFrame:
    """The publication-alone features, one residual column per kind and the constraint score."""
    res = residuals(table, found)
    rows = table.index.get_indexer(features.index.get_level_values(0))
    cols = table.columns.get_indexer(features.index.get_level_values(1))
    out = features.copy()
    worst = np.full(len(features), np.nan)
    for kind, frame in res.items():
        value = frame.to_numpy()[rows, cols]
        worst = np.fmax(worst, value)
        out[kind] = np.log1p(np.clip(np.nan_to_num(value), 0, det.CLIP))
    out["covered"] = ~np.isnan(worst)
    out["violation"] = np.where(np.nan_to_num(worst) > 1, np.nan_to_num(worst), 0.0)
    return out


def score_incident(case: dict, text: str, tables: dict, found: list[dict]) -> dict:
    version = case["version"]
    faulty, right, before = tables[version], tables[version + 1], tables[version - 1]
    _, moved, _, _, _, wrong = ons.labels(case, text, faulty, right)
    rng = np.random.default_rng(det.SEED)

    def build(table: pd.DataFrame, previous: pd.DataFrame) -> pd.DataFrame:
        frame = with_residuals(det.features(table, previous), table, found)
        return frame[frame.covered]

    published = build(faulty, before)
    positive = published.loc[published.index.intersection(det.keys(wrong))]
    unchanged = published.loc[published.index.difference(det.keys(moved))]
    out = {
        "key": case["key"],
        "wrong_cells": int(wrong.to_numpy().sum()),
        "covered_wrong": len(positive),
        "covered_cells": len(published),
        "results": {},
        "relations_broken": diagnose(tables, version, found, wrong, moved),
    }
    if not len(positive) or not len(unchanged):
        return out
    pick = rng.choice(len(unchanged), min(det.SAMPLE, len(unchanged)), replace=False)
    negative = unchanged.iloc[np.sort(pick)]
    corrected = build(right, before)
    pairs = positive.index.intersection(corrected.index)
    history = build(before, tables[version - 2])
    order = rng.permutation(len(history))
    train = history.iloc[order[: det.TRAIN]]
    calibration = history.iloc[order[det.TRAIN : det.TRAIN + det.SAMPLE]]
    if not len(calibration):
        calibration = train
    negatives_in_population = len(unchanged)

    def measure(scorer, limit: float | None) -> dict:
        pos, neg = scorer(positive), scorer(negative)
        row = {"auc": det.auc(pos, neg)}
        new, old = scorer(positive.loc[pairs]), scorer(corrected.loc[pairs])
        row["paired"] = float(np.mean((new > old) + 0.5 * (new == old))) if len(pairs) else None
        if limit is None:
            limit = float(np.quantile(scorer(calibration), 0.99))
        hit, false = float(np.mean(pos > limit)), float(np.mean(neg > limit))
        found_cells, wrongly = hit * len(pos), false * negatives_in_population
        row |= {
            "recall": hit,
            "false_alerts": false,
            "precision": found_cells / (found_cells + wrongly) if found_cells + wrongly else None,
        }
        return row

    out["results"]["constraints"] = measure(lambda f: f["violation"].to_numpy(), 0.0)
    target = out["results"]["constraints"]["false_alerts"]
    kinds = list(KINDS)
    for regime, columns in (("generic", det.ALONE), ("given_residuals", [*det.ALONE, *kinds])):
        for name, detector in (det.RULES | det.CLASSICAL).items():
            model = detector().fit(train[columns])

            def scorer(frame, m=model, c=columns):
                return m.score(frame[c]).to_numpy() if len(frame) else np.array([])

            row = measure(scorer, None)
            # retrospective: the cut-off that gives the constraint check's own false-alert rate
            cut = np.quantile(scorer(negative), 1 - target)
            row["recall_at_constraint_rate"] = float(np.mean(scorer(positive) > cut))
            out["results"][f"{regime}/{name}"] = row
    out["results"]["history/revision_size"] = measure(
        lambda f: f["relative_revision"].to_numpy(), None
    )
    return out


def diagnose(tables: dict, version: int, found: list[dict], wrong, moved) -> dict:
    """Which wrong values break a relation, and (post hoc) the check without relations the
    previous release already violated."""
    faulty, right, before = tables[version], tables[version + 1], tables[version - 1]
    now = residuals(faulty, found)
    fixed = {
        k: f.reindex(index=faulty.index, columns=faulty.columns)
        for k, f in residuals(right, found).items()
    }
    held = {k: (f > 1).any(axis=0) for k, f in residuals(before, found).items()}
    bad = wrong.to_numpy()
    changed = moved.reindex(index=faulty.index, columns=faulty.columns, fill_value=False).to_numpy()

    def stack(frames: dict) -> np.ndarray:
        return np.stack([frames[k].to_numpy() for k in KINDS])

    def count(residual: np.ndarray, corrected: np.ndarray) -> dict:
        covered = (~np.isnan(residual)).any(axis=0)
        over = residual > 1
        breaks = over.any(axis=0)
        # newly broken: over the allowance here and not on the same cell and relation once corrected
        new = (over & ~(corrected > 1)).any(axis=0)
        clean = covered & ~changed
        return {
            "covered_wrong": int((covered & bad).sum()),
            "breaks": int((breaks & bad).sum()),
            "breaks_only_when_faulty": int((new & bad).sum()),
            "unchanged_covered": int(clean.sum()),
            "unchanged_flagged": int((breaks & clean).sum()),
        }

    base, after = stack(now), stack(fixed)
    screened = base.copy()
    for i, kind in enumerate(KINDS):
        screened[i][:, held[kind].reindex(faulty.columns, fill_value=False).to_numpy()] = np.nan
    return {"as_registered": count(base, after), "post_hoc_screened": count(screened, after)}


def family(results: dict, name: str, metric: str) -> float:
    if name in ("constraints", "history"):
        key = "constraints" if name == "constraints" else "history/revision_size"
        value = results[key].get(metric)
        if name == "constraints" and metric == "recall_at_constraint_rate":
            value = results[key]["recall"]
        return np.nan if value is None else float(value)
    regime, members = name.split("/")
    group = det.RULES if members == "rules" else det.CLASSICAL
    values = [results[f"{regime}/{m}"].get(metric) for m in group]
    values = [v for v in values if v is not None]
    return float(np.mean(values)) if values else np.nan


ARMS = (
    "constraints",
    "generic/rules",
    "generic/classical",
    "given_residuals/rules",
    "given_residuals/classical",
    "history",
)
CONTRASTS = {
    "constraints_minus_generic_classical": ("constraints", "generic/classical"),
    "residuals_minus_generic_classical": ("given_residuals/classical", "generic/classical"),
    "residual_classical_minus_constraints": ("given_residuals/classical", "constraints"),
}


def summarise(incidents: list[dict], keep=lambda key: True) -> dict:
    out: dict = {}
    for metric in (
        "auc",
        "recall",
        "recall_at_constraint_rate",
        "false_alerts",
        "precision",
        "paired",
    ):
        rows = [
            {"unit": det.CLUSTERS.get(i["key"], i["key"])}
            | {arm: family(i["results"], arm, metric) for arm in ARMS}
            for i in incidents
            if i["results"] and keep(i["key"])
        ]
        if not rows:
            return {"units": 0}
        means = pd.DataFrame(rows).groupby("unit").mean()
        out["units"] = len(means)
        entry = {"mean": means.mean().round(4).to_dict(), "contrasts": {}}
        for name, (left, right) in CONTRASTS.items():
            difference = (means[left] - means[right]).dropna()
            if len(difference):
                entry["contrasts"][name] = {
                    "mean": float(difference.mean()),
                    "interval": det.interval(difference.to_numpy(), list(difference.index)),
                    "higher": int((difference > 0).sum()),
                    "lower": int((difference < 0).sum()),
                }
        out[metric] = entry
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("relations", "run"))
    parser.add_argument("--files", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    found = ons.notices(args.files / "pages")
    warnings.filterwarnings("ignore")
    incidents, inventory, high = [], {}, set()
    for case in ons.CASES:
        tables = det.load(args.files, case)
        text = found[case["dataset"], case["version"]][1]
        record = det.describe(case, text, tables)
        if record is None:
            continue
        titles = metadata((args.files / "raw" / f"{case['key']}.csv").read_bytes())
        built = relations(case["dataset"], titles)
        inventory[case["key"]] = dict(Counter(r["kind"] for r in built))
        if record["high_confidence"]:
            high.add(case["key"])
        if args.command == "run":
            incidents.append(score_incident(case, text, tables, built))
            print(case["key"], incidents[-1]["covered_wrong"], flush=True)
    out: dict = {"relations": inventory}
    if args.command == "run":
        out |= {
            "incidents": incidents,
            "analysis": {
                "all": summarise(incidents),
                "high_confidence": summarise(incidents, lambda k: k in high),
            },
        }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
