"""Registered analysis of the four-condition rules-versus-models comparison (exploratory).

One record per planned run (table, fault type, condition, detector, resource level); failures and
timeouts stay in the denominator with recall 0. Contrasts are table-level paired differences of the
mean recall at the registered alert budget, with 90 percent cluster-bootstrap intervals over tables
(the convention of the earlier exploratory studies). Objectives are reported separately: the equal
resource study and the best-achievable study never share a contrast. The domain oracle holds more
information than any other condition, so contrasts that involve it say so in their label.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import campaign_runner as cr  # noqa: E402

from tools import tuning_contrast_analysis as tca  # noqa: E402

CONDITIONS = ("ge_generic", "train_rules", "domain_oracle", "ml_numeric_only", "ml_encoded")
LABELS = {
    "ge_generic": "GE-Generic",
    "train_rules": "Train-Rules (reference)",
    "domain_oracle": "GE-Domain-Oracle",
    "ml_numeric_only": "ML-Numeric-Only",
    "ml_encoded": "ML-Encoded",
}
BASES = ("iforest", "knn", "autoencoder")
#: first minus second; ``unequal`` marks a contrast whose sides hold different information
CONTRASTS = {
    "representation_effect": ("ml_encoded", "ml_numeric_only", False),
    "domain_knowledge_effect": ("domain_oracle", "ge_generic", True),
    "numeric_detectors_vs_generic_rules": ("ml_numeric_only", "ge_generic", False),
    "encoded_detectors_vs_generic_rules": ("ml_encoded", "ge_generic", False),
    "oracle_vs_encoded_detectors": ("domain_oracle", "ml_encoded", True),
    "generic_vs_train_rules": ("ge_generic", "train_rules", False),
}


#: an injection that changes no cell is the same for every condition: not a detector failure
NOT_APPLICABLE = "injection_effective"


def condition_of(row: dict[str, Any]) -> str:
    if row["detector"] == "rule_baseline":
        return {
            "ge_generic": "ge_generic",
            "domain_oracle": "domain_oracle",
        }.get(row.get("rule_set", "train_constraints"), "train_rules")
    return "ml_encoded" if row.get("representation") == "encoded" else "ml_numeric_only"


def base_of(detector: str) -> str:
    return {"iforest_tuned": "iforest", "knn_tuned": "knn", "autoencoder_lean": "autoencoder"}.get(
        detector, detector
    )


def reading(ci: dict[str, Any]) -> str:
    if ci["lo90"] is None:
        return "undetermined: too few tables"
    if ci["lo90"] > 0:
        return "first is higher"
    return "first is lower" if ci["hi90"] < 0 else "no detectable difference"


def load(directory: Path, spec: dict[str, Any]) -> list[dict[str, Any]]:
    last: dict[str, str] = {}
    for log in sorted(directory.glob("attempts*.jsonl")):
        for line in log.read_text().splitlines():
            entry = json.loads(line)
            status = entry["status"]
            if status == "failed" and NOT_APPLICABLE in entry.get("stderr", ""):
                status = "not_applicable"  # the fault could not be injected on this table
            last[entry["digest"][:16]] = status
    records = []
    for row in cr.expand(spec):
        key = cr.config_for(row, spec).digest()[:16]
        record: dict[str, Any] = {
            "group": row["group"],
            "operator": row["operator"],
            "condition": condition_of(row),
            "detector": base_of(row["detector"]),
            "level": "tuned"
            if row["detector"] != base_of(row["detector"])
            else ("capped" if row.get("fit_cap") else "uncapped"),
            "status": last.get(key, "missing"),
            "completed": False,
            "recall": 0.0,
            "false_alert_share": None,
        }
        result = directory / key / "result.json"
        if result.is_file():
            run = json.loads(result.read_text())
            k, positives = run["k"], run["positives"]
            hits = run["recall_at_k"] * positives
            record |= {
                "completed": True,
                "status": "completed",
                "recall": float(run["recall_at_k"]),
                "max_recall": float(run["max_recall"]),
                "false_alert_share": 1.0 - hits / k if k else None,
                "seconds": run["runtime"]["seconds"],
                "features": (run.get("detector_audit") or {}).get("features"),
            }
        records.append(record)
    return records


def applicable(records):
    """Records of runs whose fault could be injected; the others are reported, never scored 0."""
    return [r for r in records if r["status"] != "not_applicable"]


def cells(records, operators=None, complete_only=False):
    """group -> condition -> mean recall over its detectors (and over ``operators``)."""
    store: dict[tuple[str, str], list[float]] = {}
    for r in records:
        if operators is not None and r["operator"] not in operators:
            continue
        if complete_only and not r["completed"]:
            continue
        store.setdefault((r["group"], r["condition"]), []).append(r["recall"])
    out: dict[str, dict[str, float]] = {}
    for (group, condition), values in store.items():
        out.setdefault(group, {})[condition] = float(np.mean(values))
    return out


def contrast(by_group, first: str, second: str) -> dict[str, Any]:
    values = [c[first] - c[second] for c in by_group.values() if first in c and second in c]
    ci = tca.interval(values)
    return {**ci, "reading": reading(ci)}


def contrasts(records, operators=None, complete_only=False) -> dict[str, Any]:
    by_group = cells(records, operators, complete_only)
    return {
        name: {
            "first": LABELS[a],
            "second": LABELS[b],
            "unequal_information": unequal,
            **contrast(by_group, a, b),
        }
        for name, (a, b, unequal) in CONTRASTS.items()
    }


def condition_means(records) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for condition in CONDITIONS:
        mine = [r for r in records if r["condition"] == condition]
        if not mine:
            continue
        shares = [r["false_alert_share"] for r in mine if r["false_alert_share"] is not None]
        out[LABELS[condition]] = {
            "runs": len(mine),
            "completed": sum(r["completed"] for r in mine),
            "mean_recall": round(float(np.mean([r["recall"] for r in mine])), 4),
            "mean_false_alert_share": round(float(np.mean(shares)), 4) if shares else None,
            "median_seconds": round(
                float(np.median([r["seconds"] for r in mine if r["completed"]])), 3
            )
            if any(r["completed"] for r in mine)
            else None,
        }
    return out


def by_operator(records) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for operator in sorted({r["operator"] for r in records}):
        mine = [r for r in records if r["operator"] == operator]
        out[operator] = {
            "mean_recall": {
                LABELS[c]: round(
                    float(np.mean([r["recall"] for r in mine if r["condition"] == c])), 4
                )
                for c in CONDITIONS
                if any(r["condition"] == c for r in mine)
            },
            "contrasts": contrasts(mine, None),
        }
    return out


def by_detector(records) -> dict[str, Any]:
    """Mean recall per learned detector and representation (descriptive)."""
    out: dict[str, Any] = {}
    for detector in sorted({r["detector"] for r in records if r["condition"].startswith("ml_")}):
        out[detector] = {
            LABELS[c]: round(
                float(
                    np.mean(
                        [
                            r["recall"]
                            for r in records
                            if r["condition"] == c and r["detector"] == detector
                        ]
                    )
                ),
                4,
            )
            for c in ("ml_numeric_only", "ml_encoded")
        }
    return out


def oracle_reference(equal, tuned) -> dict[str, Any]:
    """Oracle runs of the equal-resource study on the tuned study's tables, against the tuned runs.

    The oracle fits nothing and has no search budget: its result is the same under both objectives.
    """
    groups = {r["group"] for r in tuned}
    oracle = cells([r for r in equal if r["group"] in groups and r["condition"] == "domain_oracle"])
    learned = cells(tuned)
    merged = {g: {**oracle.get(g, {}), **learned.get(g, {})} for g in groups}
    return {
        name: {"first": LABELS[a], "second": LABELS[b], "unequal_information": True}
        | contrast(merged, a, b)
        for name, (a, b) in {
            "oracle_minus_tuned_encoded": ("domain_oracle", "ml_encoded"),
            "oracle_minus_tuned_numeric_only": ("domain_oracle", "ml_numeric_only"),
        }.items()
    }


def dimensionality(records) -> dict[str, Any]:
    out: dict[str, dict[str, float]] = {}
    for r in records:
        if r.get("features") is not None:
            out.setdefault(r["condition"], {}).setdefault(r["group"], r["features"])
    return {
        LABELS[c]: {"median_features": float(np.median(list(v.values()))), "tables": len(v)}
        for c, v in out.items()
    }


def failures(records) -> dict[str, Any]:
    bad = [r for r in applicable(records) if not r["completed"]]
    return {
        "planned": len(records),
        "not_applicable": sum(r["status"] == "not_applicable" for r in records),
        "not_completed": len(bad),
        "by_status": {
            s: sum(r["status"] == s for r in bad) for s in sorted({r["status"] for r in bad})
        },
    }


def replicate(main, other) -> dict[str, Any]:
    a, b = contrasts(main), contrasts(other)
    return {
        name: {
            "main": round(a[name]["mean"], 4) if a[name]["mean"] is not None else None,
            "replicate": round(b[name]["mean"], 4) if b[name]["mean"] is not None else None,
            "same_reading": a[name]["reading"] == b[name]["reading"],
        }
        for name in CONTRASTS
    }


def analyse(equal, equal_seed2, tuned) -> dict[str, Any]:
    fail = {"equal": failures(equal), "tuned": failures(tuned)}
    equal, tuned = applicable(equal), applicable(tuned)
    equal_seed2 = applicable(equal_seed2) if equal_seed2 is not None else None
    report: dict[str, Any] = {
        "equal_resource": {
            "failures": fail["equal"],
            "condition_means": condition_means(equal),
            "contrasts": contrasts(equal),
            "contrasts_complete_pairs": contrasts(equal, complete_only=True),
            "by_operator": by_operator(equal),
            "by_detector": by_detector(equal),
            "dimensionality": dimensionality(equal),
        },
        "best_achievable": {
            "failures": fail["tuned"],
            "condition_means": condition_means(tuned),
            "contrasts": contrasts(tuned),
            "by_operator": by_operator(tuned),
            "by_detector": by_detector(tuned),
            "oracle_reference": oracle_reference(equal, tuned),
            "dimensionality": dimensionality(tuned),
        },
    }
    if equal_seed2 is not None:
        report["equal_resource"]["replicate_seed"] = replicate(equal, equal_seed2)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--equal", type=Path, required=True)
    parser.add_argument("--equal-seed2", type=Path)
    parser.add_argument("--tuned", type=Path, required=True)
    parser.add_argument("--spec-equal", type=Path, required=True)
    parser.add_argument("--spec-equal-seed2", type=Path)
    parser.add_argument("--spec-tuned", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    equal = load(args.equal, json.loads(args.spec_equal.read_text()))
    seed2 = (
        load(args.equal_seed2, json.loads(args.spec_equal_seed2.read_text()))
        if args.equal_seed2
        else None
    )
    tuned = load(args.tuned, json.loads(args.spec_tuned.read_text()))
    report = analyse(equal, seed2, tuned)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: v["failures"] for k, v in report.items()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
