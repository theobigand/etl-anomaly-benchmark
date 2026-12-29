"""What the annual-quarter relation contributes to the generic detectors (#565).

Plan: docs/roadmap/ONS_ABLATION_PLAN_2026-12-29.md.

    python -m tools.ons_ablation_study --files DIR --out FILE
"""

from __future__ import annotations

import argparse
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from tools import ons_constraint_study as con
from tools import ons_detector_study as det
from tools import ons_incident_study as ons

FREE = ["step", "next_step", "season", "local"]
ARMS = {
    "semantic_free": FREE,
    "with_quarters": det.ALONE,
    "free_with_residuals": [*FREE, *con.KINDS],
    "all": [*det.ALONE, *con.KINDS],
}
CONTRASTS = {
    "quarters_minus_free": ("with_quarters", "semantic_free"),
    "residuals_minus_free": ("free_with_residuals", "semantic_free"),
    "all_minus_quarters": ("all", "with_quarters"),
}


def score_incident(case: dict, text: str, tables: dict, found: list[dict]) -> dict:
    """Same cells and same random draws as the detector study; only the columns vary."""
    version = case["version"]
    faulty, right, before = tables[version], tables[version + 1], tables[version - 1]
    _, moved, _, _, _, wrong = ons.labels(case, text, faulty, right)
    rng = np.random.default_rng(det.SEED)

    def build(table: pd.DataFrame, previous: pd.DataFrame) -> pd.DataFrame:
        return con.with_residuals(det.features(table, previous), table, found)

    def sample(frame: pd.DataFrame) -> pd.DataFrame:
        if len(frame) <= det.SAMPLE:
            return frame
        return frame.iloc[np.sort(rng.choice(len(frame), det.SAMPLE, replace=False))]

    published = build(faulty, before)
    positive = published.loc[published.index.intersection(det.keys(wrong))]
    unchanged = published.loc[published.index.difference(det.keys(moved))]
    negative = sample(unchanged)
    sample(published)  # keeps the random stream of the detector study
    sample(det.features(right, before))
    history = build(before, tables[version - 2])
    order = rng.permutation(len(history))
    train = history.iloc[order[: det.TRAIN]]
    calibration = history.iloc[order[det.TRAIN : det.TRAIN + det.SAMPLE]]
    out = {"key": case["key"], "results": {}}
    if not len(positive):
        return out
    for arm, columns in ARMS.items():
        for name, detector in (det.RULES | det.CLASSICAL).items():
            model = detector().fit(train[columns])
            limit = np.quantile(model.score(calibration[columns]).to_numpy(), 0.99)
            pos = model.score(positive[columns]).to_numpy()
            neg = model.score(negative[columns]).to_numpy()
            out["results"][f"{arm}/{name}"] = {
                "auc": det.auc(pos, neg),
                "recall": float(np.mean(pos > limit)),
                "false_alerts": float(np.mean(neg > limit)),
            }
    return out


def summarise(incidents: list[dict], keep=lambda key: True) -> dict:
    out: dict = {}
    for metric in ("auc", "recall", "false_alerts"):
        rows = []
        for incident in incidents:
            if not incident["results"] or not keep(incident["key"]):
                continue
            row = {"unit": det.CLUSTERS.get(incident["key"], incident["key"])}
            for arm in ARMS:
                for family, members in (("rules", det.RULES), ("classical", det.CLASSICAL)):
                    row[f"{arm}/{family}"] = np.mean(
                        [incident["results"][f"{arm}/{m}"][metric] for m in members]
                    )
            rows.append(row)
        means = pd.DataFrame(rows).groupby("unit").mean()
        entry = {"units": len(means), "mean": means.mean().round(4).to_dict(), "contrasts": {}}
        for name, (left, right) in CONTRASTS.items():
            for family in ("rules", "classical"):
                difference = means[f"{left}/{family}"] - means[f"{right}/{family}"]
                entry["contrasts"][f"{name}/{family}"] = {
                    "mean": float(difference.mean()),
                    "interval": det.interval(difference.to_numpy(), list(difference.index)),
                    "higher": int((difference > 0).sum()),
                    "lower": int((difference < 0).sum()),
                }
        out[metric] = entry
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--files", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    notes = ons.notices(args.files / "pages")
    warnings.filterwarnings("ignore")
    incidents, high = [], set()
    for case in ons.CASES:
        tables = det.load(args.files, case)
        text = notes[case["dataset"], case["version"]][1]
        record = det.describe(case, text, tables)
        if record is None:
            continue
        titles = con.metadata((args.files / "raw" / f"{case['key']}.csv").read_bytes())
        incidents.append(score_incident(case, text, tables, con.relations(case["dataset"], titles)))
        if record["high_confidence"]:
            high.add(case["key"])
        print(case["key"], flush=True)
    out = {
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
