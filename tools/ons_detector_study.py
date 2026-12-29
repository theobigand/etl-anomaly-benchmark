"""Detector families on the Office for National Statistics corrections (#560).

Protocol: docs/roadmap/ONS_DETECTOR_PROTOCOL_2026-12-29.md.

    python -m tools.ons_detector_study cohort --files DIR --out FILE
    python -m tools.ons_detector_study run --files DIR --out FILE
"""

from __future__ import annotations

import argparse
import json
import re
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from etl_benchmark.quality import ml, rules
from tools import ons_incident_study as ons

SEED = 20261229
TRAIN, SAMPLE, MIN_SERIES, CLIP = 5_000, 20_000, 8, 1e6
BUDGETS = (0.01, 0.05)
ALONE = ["step", "next_step", "season", "local", "quarters"]
EARLIER = [*ALONE, "revision", "relative_revision", "new"]
REGIMES = {"alone": ALONE, "with_previous": EARLIER}
RULES = {"zscore": rules.ZScoreDetector, "iqr": rules.IQRDetector}
CLASSICAL = {
    "isolation_forest": ml.IsolationForestDetector,
    "ecod": ml.ECODDetector,
    "copod": ml.COPODDetector,
    "hbos": ml.HBOSDetector,
    "knn": ml.KNNDetector,
    "lof": ml.LOFDetector,
    "pca": ml.PCADetector,
    "ocsvm": ml.OneClassSVMDetector,
}
# Repeated or shared failures counted as one independent incident.
CLUSTERS = {
    "lms_v84": "series_not_updated_lms",
    "lms_v128": "series_not_updated_lms",
    "lms_v87": "series_not_updated_lms",
    "lms_v92": "series_not_updated_lms",
    "ios_v124": "gva_weights_2025",
    "diop_v129": "gva_weights_2025",
    "lms_v53": "lfs_back_series_2019",
    "lms_v57": "lfs_back_series_2019",
}
# Notices that say something was not updated, copied, rounded or rebased.
NOT_UPDATED = {
    "ct_v30", "ct_v15", "ios_v124", "ios_v50", "diop_v129",
    "lms_v84", "lms_v128", "lms_v87", "lms_v88", "lms_v92",
}  # fmt: skip
SCHEDULED_TIMES = ("07:00", "09:30")


def features(table: pd.DataFrame, previous: pd.DataFrame) -> pd.DataFrame:
    """One row per published cell (period, series); nothing here reads a later release."""
    total, mean = ons.quarters_against_annual(table)
    gap = np.fmin(total, mean)
    previous = previous.reindex(index=table.index, columns=table.columns)
    frames = []
    for freq, lag in (("A", 0), ("Q", 4), ("M", 12)):
        part = ons.ordered(table[ons.frequency(table.index) == freq])
        part = part.loc[:, part.notna().sum() >= MIN_SERIES]
        if part.empty:
            continue
        steps = part.diff().abs()
        scale = steps.median()
        scale = scale.where(scale > 0, steps.mean())
        scale = scale.where(scale > 0, 1.0)
        season = (part - part.shift(lag)).abs() if lag else part.diff().diff().abs()
        local = part.rolling(5, center=True, min_periods=1).median()
        old = previous.loc[part.index, part.columns]
        if freq == "M":
            quarters = pd.DataFrame(0.0, index=part.index, columns=part.columns)
        else:
            quarters = gap.reindex(index=ons.years(part.index), columns=part.columns) * 1000
            quarters.index = part.index
        relative = ((part - old).abs() / old.abs()) * 1000
        layers = {
            "step": steps / scale,
            "next_step": (part - part.shift(-1)).abs() / scale,
            "season": season / scale,
            "local": (part - local).abs() / scale,
            "quarters": quarters,
            "revision": (part - old).abs() / scale,
            "relative_revision": relative.mask((part == old), 0.0),
        }
        rows, cols = np.nonzero(part.notna().to_numpy())
        frame = pd.DataFrame(
            {
                name: np.log1p(
                    np.clip(np.nan_to_num(v.to_numpy()[rows, cols], posinf=CLIP), 0, CLIP)
                )
                for name, v in layers.items()
            },
            index=pd.MultiIndex.from_arrays([part.index[rows], part.columns[cols]]),
        )
        frame["new"] = np.isnan(old.to_numpy()[rows, cols]).astype(float)
        frames.append(frame)
    return pd.concat(frames)


def keys(mask: pd.DataFrame) -> pd.MultiIndex:
    rows, cols = np.nonzero(mask.to_numpy())
    return pd.MultiIndex.from_arrays([mask.index[rows], mask.columns[cols]])


def auc(positive: np.ndarray, negative: np.ndarray) -> float:
    ranks = rankdata(np.concatenate([positive, negative]))
    n, m = len(positive), len(negative)
    return float((ranks[:n].sum() - n * (n + 1) / 2) / (n * m))


def load(files: Path, case: dict) -> dict[int, pd.DataFrame]:
    out = {}
    for version in range(case["version"] - ons.EARLIER_PAIRS - 1, case["version"] + 2):
        path = files / "raw" / f"{case['dataset']}_v{version}.csv"
        if path.exists():
            table = ons.parse(path.read_bytes())
            if len(table):
                out[version] = table
    return out


def describe(case: dict, text: str, tables: dict) -> dict | None:
    """The cohort record of one notice, from the files only."""
    version = case["version"]
    faulty, right = tables[version], tables[version + 1]
    _, moved, named, _, scope, wrong = ons.labels(case, text, faulty, right)
    cells = int(wrong.to_numpy().sum())
    if not cells:
        return None
    stamp = re.findall(r"\d{1,2} \w+ \d{4} (\d\d:\d\d)", text)
    changed = int(moved.to_numpy().sum())
    named_cells = int((wrong[[c for c in scope if c in named]]).to_numpy().sum())
    old = tables[version - 1].reindex(index=faulty.index, columns=faulty.columns)
    held = wrong & old.notna()
    size = ((faulty - right.reindex_like(faulty)).abs() / right.reindex_like(faulty).abs())[wrong]
    return {
        "key": case["key"],
        "dataset": case["dataset"],
        "cluster": CLUSTERS.get(case["key"], case["key"]),
        "primary_cells": cells,
        "cells_in_named_series": named_cells,
        "other_changed_cells": changed - cells,
        "series": int(wrong.any().sum()),
        "correction_time": stamp[-1] if stamp else None,
        "high_confidence": bool(
            named_cells >= 0.95 * changed and stamp and stamp[-1] not in SCHEDULED_TIMES
        ),
        "kind": "not_updated" if case["key"] in NOT_UPDATED else "computed_or_loaded_wrongly",
        "persistent": bool(
            held.to_numpy().sum()
            and (held & (faulty == old)).to_numpy().sum() > 0.5 * held.to_numpy().sum()
        ),
        "prevalence": cells / int(faulty.notna().to_numpy().sum()),
        "magnitude": float(np.nanmedian(size.replace(np.inf, np.nan).to_numpy())),
    }


def score_incident(case: dict, text: str, tables: dict) -> dict:
    version = case["version"]
    faulty, right, before = tables[version], tables[version + 1], tables[version - 1]
    _, moved, _, _, _, wrong = ons.labels(case, text, faulty, right)
    rng = np.random.default_rng(SEED)

    def sample(frame: pd.DataFrame, size: int = SAMPLE) -> pd.DataFrame:
        if len(frame) <= size:
            return frame
        return frame.iloc[np.sort(rng.choice(len(frame), size, replace=False))]

    published = features(faulty, before)
    positive = published.loc[published.index.intersection(keys(wrong))]
    unchanged = published.loc[published.index.difference(keys(moved))]
    negative = sample(unchanged)
    everywhere = sample(published)
    # Privileged: the corrected file, read only for the paired diagnostic and the control flag.
    corrected = features(right, before)
    pairs = positive.index.intersection(corrected.index)
    corrected_cells, corrected_all = corrected.loc[pairs], sample(corrected)
    history = features(before, tables[version - 2])
    order = rng.permutation(len(history))
    train = history.iloc[order[:TRAIN]]
    calibration = history.iloc[order[TRAIN : TRAIN + SAMPLE]]
    earlier = [
        sample(features(tables[v], tables[v - 1]))
        for v in range(version - 4, version - 1)
        if v in tables and v - 1 in tables
    ]
    out = {
        "key": case["key"],
        "evaluable_cells": len(positive),
        "series": int(positive.index.get_level_values(1).nunique()),
        "population": len(published),
        "earlier_releases": len(earlier),
        "results": {},
    }
    if not len(positive):
        return out
    negatives_in_population = len(unchanged)

    def measure(scorer) -> dict:
        calib, pos, neg = scorer(calibration), scorer(positive), scorer(negative)
        row = {"auc": auc(pos, neg)}
        paired_new, paired_old = scorer(positive.loc[pairs]), scorer(corrected_cells)
        row["paired"] = float(np.mean((paired_new > paired_old) + 0.5 * (paired_new == paired_old)))
        row["recall_at_matched_1pct"] = float(np.mean(pos > np.quantile(neg, 0.99)))
        on_published, on_corrected = scorer(everywhere), scorer(corrected_all)
        others = [scorer(e) for e in earlier]
        for budget in BUDGETS:
            limit = np.quantile(calib, 1 - budget)
            hit, false = float(np.mean(pos > limit)), float(np.mean(neg > limit))
            found, wrongly = hit * len(pos), false * negatives_in_population
            name = f"{round(100 * budget)}pct"
            row[f"recall_{name}"] = hit
            row[f"false_alerts_{name}"] = false
            row[f"precision_{name}"] = found / (found + wrongly) if found + wrongly else None
            row[f"series_recall_{name}"] = float(
                pd.Series(pos > limit, index=positive.index.get_level_values(1))
                .groupby(level=0)
                .any()
                .mean()
            )
            if others:
                ceiling = max(float(np.mean(o > limit)) for o in others)
                row[f"publication_flag_{name}"] = bool(np.mean(on_published > limit) > ceiling)
                row[f"corrected_flag_{name}"] = bool(np.mean(on_corrected > limit) > ceiling)
        return row

    for regime, columns in REGIMES.items():
        for name, detector in (RULES | CLASSICAL).items():
            model = detector().fit(train[columns])
            out["results"][f"{regime}/{name}"] = measure(
                lambda frame, m=model, c=columns: m.score(frame[c]).to_numpy()
            )
    out["results"]["with_previous/revision_size"] = measure(
        lambda frame: frame["relative_revision"].to_numpy()
    )
    return out


def families(results: dict, metric: str) -> dict[str, float]:
    """Mean of each family's members, per regime."""
    out = {}
    for regime in REGIMES:
        for family, members in (("rules", RULES), ("classical", CLASSICAL)):
            values = [results[f"{regime}/{m}"].get(metric) for m in members]
            values = [float(v) for v in values if v is not None]
            out[f"{regime}/{family}"] = float(np.mean(values)) if values else np.nan
    return out


def interval(values: np.ndarray, groups: list[str], draws: int = 10_000) -> list[float]:
    """Percentile bootstrap of the mean over groups; rows of one group stay together."""
    names = sorted(set(groups))
    sums = np.array([values[[g == n for g in groups]].sum() for n in names])
    sizes = np.array([groups.count(n) for n in names])
    pick = np.random.default_rng(SEED).integers(len(names), size=(draws, len(names)))
    means = sums[pick].sum(axis=1) / sizes[pick].sum(axis=1)
    return [float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))]


CONTRASTS = {
    "classical_minus_rules_alone": ("alone/classical", "alone/rules"),
    "previous_release_minus_alone_classical": ("with_previous/classical", "alone/classical"),
    "classical_minus_rules_with_previous": ("with_previous/classical", "with_previous/rules"),
}


def summarise(incidents: list[dict], cohort: list[dict], metric: str, keep, by: str) -> dict:
    """Cluster values are the mean of their notices; contrasts are paired over the units."""
    rows = []
    for record, incident in zip(cohort, incidents, strict=True):
        if incident["results"] and keep(record):
            rows.append(
                {"unit": record["cluster"], "dataset": record["dataset"]}
                | families(incident["results"], metric)
            )
    table = pd.DataFrame(rows)
    if table.empty:
        return {"units": 0}
    units = table.groupby("unit", sort=True)
    means = units.mean(numeric_only=True)
    if by == "dataset":
        groups = list(units["dataset"].first())
    elif by == "notice":
        means = table.drop(columns=["unit", "dataset"])
        groups = [str(i) for i in range(len(means))]
    else:
        groups = list(means.index)
    out = {"units": len(means), "mean": means.mean().round(4).to_dict()}
    out["median"] = means.median().round(4).to_dict()
    out["contrasts"] = {}
    for name, (left, right) in CONTRASTS.items():
        difference = (means[left] - means[right]).dropna()
        kept = [
            g for g, v in zip(groups, means[left] - means[right], strict=True) if not np.isnan(v)
        ]
        out["contrasts"][name] = {
            "mean": float(difference.mean()),
            "interval": interval(difference.to_numpy(), kept),
            "higher": int((difference > 0).sum()),
            "lower": int((difference < 0).sum()),
        }
    return out


def members_chosen_elsewhere(incidents: list[dict], cohort: list[dict]) -> dict:
    """For each cluster, the family member with the best mean AUC on the other clusters."""
    rows = {
        r["key"]: (r["cluster"], {k: v["auc"] for k, v in i["results"].items()})
        for r, i in zip(cohort, incidents, strict=True)
        if i["results"]
    }
    table = pd.DataFrame({k: v[1] for k, v in rows.items()}).T
    table = table.groupby([v[0] for v in rows.values()]).mean()
    out = {}
    for regime in REGIMES:
        for family, members in (("rules", RULES), ("classical", CLASSICAL)):
            columns = [f"{regime}/{m}" for m in members]
            chosen = [
                table.loc[u, table.drop(index=u)[columns].mean().idxmax()] for u in table.index
            ]
            out[f"{regime}/{family}"] = float(np.mean(chosen))
    return out


def analyse(incidents: list[dict], cohort: list[dict]) -> dict:
    everyone = lambda r: True  # noqa: E731
    metrics = ["auc", "paired", "recall_at_matched_1pct"] + [
        f"{m}_{p}pct"
        for m in ("recall", "false_alerts", "precision", "series_recall")
        for p in (1, 5)
    ]
    out = {"primary": {m: summarise(incidents, cohort, m, everyone, "cluster") for m in metrics}}
    out["sensitivity"] = {
        "by_notice": summarise(incidents, cohort, "auc", everyone, "notice"),
        "datasets_resampled": summarise(incidents, cohort, "auc", everyone, "dataset"),
        "high_confidence": summarise(
            incidents, cohort, "auc", lambda r: r["high_confidence"], "cluster"
        ),
    }
    median = float(np.median([r["magnitude"] for r in cohort]))
    share = float(np.median([r["prevalence"] for r in cohort]))
    strata = {
        "persistent": lambda r: r["persistent"],
        "new": lambda r: not r["persistent"],
        "not_updated": lambda r: r["kind"] == "not_updated",
        "computed_or_loaded_wrongly": lambda r: r["kind"] != "not_updated",
        "larger_change": lambda r: r["magnitude"] > median,
        "smaller_change": lambda r: r["magnitude"] <= median,
        "more_cells": lambda r: r["prevalence"] > share,
        "fewer_cells": lambda r: r["prevalence"] <= share,
    }
    out["strata"] = {
        name: {m: summarise(incidents, cohort, m, keep, "cluster") for m in ("auc", "paired")}
        for name, keep in strata.items()
    }
    out["member_chosen_elsewhere_auc"] = members_chosen_elsewhere(incidents, cohort)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("cohort", "run"))
    parser.add_argument("--files", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    found = ons.notices(args.files / "pages")
    cohort, incidents = [], []
    warnings.filterwarnings("ignore")
    for case in ons.CASES:
        tables = load(args.files, case)
        text = found[case["dataset"], case["version"]][1]
        record = describe(case, text, tables)
        if record is None:
            continue
        cohort.append(record)
        if args.command == "run":
            incidents.append(score_incident(case, text, tables))
            print(case["key"], incidents[-1]["evaluable_cells"], flush=True)
    out = {"cohort": cohort}
    if args.command == "run":
        out |= {"incidents": incidents, "analysis": analyse(incidents, cohort)}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
