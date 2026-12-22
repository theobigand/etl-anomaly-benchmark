"""Analysis of the robustness extension (ROBUSTNESS_EXTENSION_PROTOCOL_2026-12-22).

Every metric is recomputed from the stored scores, so base cells of the parent study and new cells
are read the same way. Contrasts are paired by table: factor level minus base cell.

    PYTHONPATH=research:. python tools/robustness_analysis.py --store DIR --output report.json
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import campaign_runner as cr
import ground_truth as gt
import numpy as np
import pandas as pd

from tools import mechanism_analysis as ma
from tools import mechanism_spec as ms
from tools import robustness_spec as rs
from tools.tuning_contrast_analysis import interval

METRICS = (
    "auroc",
    "average_precision",
    "recall_over_ceiling",
    "precision_at_budget",
    "recall_at_positives",
    "false_alert_rate",
)
MATERIAL = {"auroc": 0.05, "recall_over_ceiling": 0.10}
#: the higher stored level of both shifts; the curves also report the stored level 2
BASE_SEVERITY = 4.0
SCORED_ZERO = ("timeout", "detector_failure")


def cell_of(row: dict[str, Any]) -> tuple[str, float, float, float]:
    return (
        row["operator"],
        float(row["severity"]),
        float(row.get("prevalence", 0.0)),
        float(row.get("contamination", 0.0)),
    )


def read_run(directory: Path) -> dict[str, float] | None:
    result = directory / "result.json"
    if not result.is_file():
        return None
    run = json.loads(result.read_text())
    truth = json.loads((directory / "ground_truth.json").read_text())
    scores = pd.read_csv(directory / "scores.csv", dtype={"unit": str}).set_index("unit")["score"]
    found = gt.metrics(scores, truth["truth"], truth["alerts"])
    ceiling = run["max_recall"]
    found["recall_over_ceiling"] = run["recall_at_k"] / ceiling if ceiling else None
    return {k: found[k] for k in METRICS}


def records(directory: Path, spec: dict[str, Any]) -> list[dict[str, Any]]:
    """One record per planned run: its cell, outcome and metrics."""
    last: dict[str, str] = {}
    for log in sorted(directory.glob("attempts*.jsonl")):
        for line in log.read_text().splitlines():
            entry = json.loads(line)
            outcome = cr.outcome_of(entry["status"], entry.get("stderr", ""))
            last[entry["digest"][:16]] = outcome
    out = []
    for row in cr.expand(spec):
        key = cr.config_for(row, spec).digest()[:16]
        metrics = read_run(directory / key)
        out.append(
            {
                "group": row["group"],
                "detector": ma.detector_of(row),
                "cell": cell_of(row),
                "outcome": "completed" if metrics else last.get(key, "missing"),
                "metrics": metrics,
            }
        )
    return out


def values(found: list[dict[str, Any]], metric: str) -> dict[tuple, float]:
    """(cell, detector, group) -> value; excluded runs are absent, failures score zero recall."""
    out = {}
    for r in found:
        key = (r["cell"], r["detector"], r["group"])
        if r["outcome"] == "completed" and r["metrics"][metric] is not None:
            out[key] = r["metrics"][metric]
        elif r["outcome"] in SCORED_ZERO and metric == "recall_over_ceiling":
            out[key] = 0.0
    return out


def contrasts(found: list[dict[str, Any]], base_of) -> list[dict[str, Any]]:
    out = []
    cells = sorted({r["cell"] for r in found if base_of(r["cell"]) is not None})
    detectors = sorted({r["detector"] for r in found})
    groups = sorted({r["group"] for r in found})
    for metric in METRICS:
        table = values(found, metric)
        for cell in cells:
            base = base_of(cell)
            per_group: dict[str, dict[str, float]] = {}
            for detector in detectors:
                diffs = {
                    g: table[(cell, detector, g)] - table[(base, detector, g)]
                    for g in groups
                    if (cell, detector, g) in table and (base, detector, g) in table
                }
                if not diffs:
                    continue
                per_group[detector] = diffs
                summary = interval(list(diffs.values()))
                threshold = MATERIAL.get(metric)
                out.append(
                    {
                        "metric": metric,
                        "cell": cell,
                        "base": base,
                        "detector": detector,
                        **summary,
                        "material": bool(
                            threshold
                            and summary["lo90"] is not None
                            and abs(summary["mean"]) >= threshold
                            and (summary["lo90"] > 0 or summary["hi90"] < 0)
                        ),
                    }
                )
            # factor by family: how much more the learned detectors move than the rules
            gap = []
            for g in groups:
                learned = [per_group[d][g] for d in ms.LEARNED if g in per_group.get(d, {})]
                rules = [per_group[d][g] for d in ms.RULES if g in per_group.get(d, {})]
                if learned and rules:
                    gap.append(float(np.mean(learned) - np.mean(rules)))
            if gap:
                out.append(
                    {
                        "metric": metric,
                        "cell": cell,
                        "base": base,
                        "detector": "learned_minus_rules",
                        **interval(gap),
                        "material": False,
                    }
                )
    return out


def base_of(cell: tuple[str, float, float, float]) -> tuple | None:
    """Base cell of a factor cell, or None for a base cell itself."""
    operator, severity, prevalence, contamination = cell
    if prevalence or contamination:
        return (operator, severity, 0.0, 0.0)
    if severity in rs.NEW_LEVELS.get(operator, ()):
        return (operator, BASE_SEVERITY, 0.0, 0.0)
    return None


def cell_means(found: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for metric in METRICS:
        grouped: dict[tuple, list[float]] = {}
        for (cell, detector, _), value in values(found, metric).items():
            grouped.setdefault((cell, detector), []).append(value)
        out += [
            {
                "metric": metric,
                "cell": c,
                "detector": d,
                "tables": len(v),
                "mean": float(np.mean(v)),
            }
            for (c, d), v in sorted(grouped.items())
        ]
    return out


def analyse(new: list[dict[str, Any]], parent: list[dict[str, Any]]) -> dict[str, Any]:
    wanted = {base_of(r["cell"]) for r in new}
    wanted |= {(op, level, 0.0, 0.0) for op in rs.NEW_LEVELS for level in ms.LEVELS[op]}
    have = {r["cell"] for r in new}
    found = new + [r for r in parent if r["cell"] in wanted and r["cell"] not in have]
    return {
        "planned": len(new),
        "outcomes": dict(Counter(r["outcome"] for r in new)),
        "cell_means": cell_means(found),
        "contrasts": contrasts(found, base_of),
    }


def agreement(first: dict[str, Any], second: dict[str, Any]) -> dict[str, Any]:
    def keyed(report):
        return {
            (c["metric"], tuple(c["cell"]), c["detector"]): c["mean"]
            for c in report["contrasts"]
            if c["metric"] in MATERIAL and c["mean"] is not None
        }

    a, b = keyed(first), keyed(second)
    both = [k for k in a if k in b]
    return {
        "contrasts": len(both),
        "same_sign": sum(np.sign(round(a[k], 9)) == np.sign(round(b[k], 9)) for k in both).item(),
        "mean_absolute_change": float(np.mean([abs(a[k] - b[k]) for k in both])),
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    report: dict[str, Any] = {"analysis": "registered, exploratory, injected faults"}
    for name, seed in (("primary", ms.OWNER_SEED), ("replicate", ms.REPLICATE_SEED)):
        new = records(args.store / f"robustness_extension_2026-12-22_{name}", rs.build(seed))
        parent = records(args.store / f"mechanism_sensitivity_2026-12-21_{name}", ms.build(seed))
        report[name] = analyse(new, parent)
    report["seed_agreement"] = agreement(report["primary"], report["replicate"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps({n: report[n]["outcomes"] for n in ("primary", "replicate")}))
    print(json.dumps(report["seed_agreement"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
