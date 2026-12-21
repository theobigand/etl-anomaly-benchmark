"""Registered analysis of the mechanism-sensitivity study (exploratory, injected faults only).

One record per planned run (table, operator, intensity level, detector). Failures and timeouts stay
in the denominator with recall 0 (primary); the complete-pairs reading is a sensitivity analysis.
A run whose fault cannot be injected on a table (``injection_effective`` refusal or an inapplicable
operator) is reported as not applicable and never scored 0. Contrasts are table-level paired
differences (alternative minus reference mechanism) of the mean recall at the registered alert
budget, with 90 percent cluster-bootstrap intervals over tables. There are no tests and no
multiplicity adjustment; every reading is descriptive and concerns injected faults, not natural
anomalies. The thresholds for a material change are those of the registered protocol.
"""

from __future__ import annotations

import argparse
import json
import sys
from itertools import combinations
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import campaign_runner as cr  # noqa: E402

from tools import comparison_analysis as ca  # noqa: E402
from tools import mechanism_spec as ms  # noqa: E402
from tools import tuning_contrast_analysis as tca  # noqa: E402

LEARNED = ms.LEARNED
RULES = ("ge_generic", "train_constraints")
DETECTORS = (*LEARNED, *RULES)
#: registered thresholds (protocol, section 5)
MATERIAL_RECALL = 0.10
RANK_TAU = 0.6


def detector_of(row: dict[str, Any]) -> str:
    return (
        row.get("rule_set", "train_constraints")
        if row["detector"] == "rule_baseline"
        else row["detector"]
    )


def load(directory: Path, spec: dict[str, Any]) -> list[dict[str, Any]]:
    last: dict[str, str] = {}
    for log in sorted(directory.glob("attempts*.jsonl")):
        for line in log.read_text().splitlines():
            entry = json.loads(line)
            status = entry["status"]
            stderr = entry.get("stderr", "")
            if status == "failed" and (
                ca.NOT_APPLICABLE in stderr
                or "InapplicableFailure" in stderr
                or "injection_validated" in stderr
            ):
                status = "not_applicable"
            last[entry["digest"][:16]] = status
    records = []
    for row in cr.expand(spec):
        key = cr.config_for(row, spec).digest()[:16]
        record: dict[str, Any] = {
            "group": row["group"],
            "operator": row["operator"],
            "severity": row["severity"],
            "detector": detector_of(row),
            "status": last.get(key, "missing"),
            "completed": False,
            "recall": 0.0,
        }
        result = directory / key / "result.json"
        if result.is_file():
            run = json.loads(result.read_text())
            record |= {
                "completed": True,
                "status": "completed",
                "recall": float(run["recall_at_k"]),
                "max_recall": float(run["max_recall"]),
                "false_alert_share": 1.0 - run["recall_at_k"] * run["positives"] / run["k"],
            }
        records.append(record)
    return records


def level_index(operator: str, severity: float) -> int:
    return ms.LEVELS[operator].index(severity)


def table(records, complete_only: bool = False):
    """(group, operator, level index, detector) -> recall; not-applicable runs are absent."""
    out = {}
    for r in records:
        if r["status"] == "not_applicable" or (complete_only and not r["completed"]):
            continue
        out[
            (r["group"], r["operator"], level_index(r["operator"], r["severity"]), r["detector"])
        ] = r["recall"]
    return out


def paired_levels(reference: str, alternative: str) -> list[tuple[int, int]]:
    a, b = len(ms.LEVELS[reference]), len(ms.LEVELS[alternative])
    if a == b:
        return [(i, i) for i in range(a)]
    return [(0, j) for j in range(b)] if a == 1 else [(i, 0) for i in range(a)]


def kendall(x: list[float], y: list[float]) -> float | None:
    pairs = [
        np.sign(x[i] - x[j]) * np.sign(y[i] - y[j])
        for i, j in combinations(range(len(x)), 2)
        if x[i] != x[j] and y[i] != y[j]
    ]
    return float(np.mean(pairs)) if pairs else None


def reading(ci: dict[str, Any], material: float = MATERIAL_RECALL) -> str:
    if ci["lo90"] is None:
        return "undetermined: too few tables"
    if ci["lo90"] > 0 or ci["hi90"] < 0:
        size = "material" if abs(ci["mean"]) >= material else "small"
        return f"{size} {'increase' if ci['mean'] > 0 else 'decrease'} with the alternative"
    return "no detectable difference"


def contrast_block(values, name: str, ref: str, alt: str, ri: int, ai: int) -> dict[str, Any]:
    """Per-table paired readings of one contrast at one intensity pairing."""
    groups = sorted({k[0] for k in values})
    per_detector, main, family, taus, gaps = {}, [], [], [], []
    for d in DETECTORS:
        diffs = [
            values[(g, alt, ai, d)] - values[(g, ref, ri, d)]
            for g in groups
            if (g, alt, ai, d) in values and (g, ref, ri, d) in values
        ]
        ci = tca.interval(diffs)
        per_detector[d] = {**ci, "reading": reading(ci)}
    for g in groups:
        keys = [((g, ref, ri, d), (g, alt, ai, d)) for d in DETECTORS]
        if not all(a in values and b in values for a, b in keys):
            continue
        before = [values[a] for a, _ in keys]
        after = [values[b] for _, b in keys]
        main.append(float(np.mean(after) - np.mean(before)))
        family.append(
            float(np.mean(after[: len(LEARNED)]) - np.mean(after[len(LEARNED) :]))
            - float(np.mean(before[: len(LEARNED)]) - np.mean(before[len(LEARNED) :]))
        )
        tau = kendall(before, after)
        if tau is not None:
            taus.append(tau)
        gaps.append(
            (
                float(np.mean(before[: len(LEARNED)]) - np.mean(before[len(LEARNED) :])),
                float(np.mean(after[: len(LEARNED)]) - np.mean(after[len(LEARNED) :])),
            )
        )
    flips = sum(1 for a, b in gaps if a * b < 0)
    tau_ci = tca.interval(taus)
    main_ci = tca.interval(main)
    return {
        "contrast": name,
        "reference": f"{ref}[{ms.LEVELS[ref][ri]}]",
        "alternative": f"{alt}[{ms.LEVELS[alt][ai]}]",
        "tables": len(main),
        "main_effect": {**main_ci, "reading": reading(main_ci)},
        "family_interaction": {
            **tca.interval(family),
            "meaning": "change of the learned-minus-rules gap",
        },
        "per_detector": per_detector,
        "rank_agreement": {**tau_ci, "tables_below_threshold": sum(t < RANK_TAU for t in taus)},
        "gap_sign_flips": {"tables": len(gaps), "flipped": flips},
        "material": bool(
            (
                main_ci["lo90"] is not None
                and (main_ci["lo90"] > 0 or main_ci["hi90"] < 0)
                and abs(main_ci["mean"]) >= MATERIAL_RECALL
            )
            or (tau_ci["mean"] is not None and tau_ci["mean"] < RANK_TAU)
            or flips * 2 > max(len(gaps), 1)
        ),
    }


def contrasts(records, complete_only: bool = False) -> list[dict[str, Any]]:
    values = table(records, complete_only)
    out = []
    for name, (ref, alt) in ms.CONTRASTS.items():
        for ri, ai in paired_levels(ref, alt):
            out.append(contrast_block(values, name, ref, alt, ri, ai))
    return out


def intensity(records) -> list[dict[str, Any]]:
    """High minus low intensity per operator and detector, and its change between mechanisms."""
    values = table(records)
    groups = sorted({k[0] for k in values})
    out = []
    for operator, levels in ms.LEVELS.items():
        if len(levels) < 2:
            continue
        entry: dict[str, Any] = {"operator": operator, "levels": list(levels), "detectors": {}}
        for d in DETECTORS:
            diffs = [
                values[(g, operator, 1, d)] - values[(g, operator, 0, d)]
                for g in groups
                if (g, operator, 1, d) in values and (g, operator, 0, d) in values
            ]
            ci = tca.interval(diffs)
            entry["detectors"][d] = {**ci, "reading": reading(ci)}
        out.append(entry)
    return out


def coverage(records) -> list[dict[str, Any]]:
    out = {}
    for r in records:
        cell = out.setdefault(
            (r["operator"], r["group"]),
            {"completed": 0, "not_applicable": 0, "failed": 0, "missing": 0},
        )
        status = r["status"] if r["status"] in cell else "failed"
        cell[status] += 1
    return [{"operator": o, "group": g, **c} for (o, g), c in sorted(out.items())]


def replicate(primary, other) -> dict[str, Any]:
    a = {
        (c["contrast"], c["reference"], c["alternative"]): c["main_effect"]["mean"] for c in primary
    }
    b = {(c["contrast"], c["reference"], c["alternative"]): c["main_effect"]["mean"] for c in other}
    shared = [k for k in a if k in b and a[k] is not None and b[k] is not None]
    agree = sum(np.sign(a[k]) == np.sign(b[k]) for k in shared)
    return {
        "contrasts": len(shared),
        "same_sign": int(agree),
        "mean_absolute_change": float(np.mean([abs(a[k] - b[k]) for k in shared]))
        if shared
        else None,
    }


def analyse(primary, replicate_records=None) -> dict[str, Any]:
    result = {
        "evidence_class": "controlled injected faults on real tables; not natural anomalies",
        "primary": {
            "contrasts": contrasts(primary),
            "contrasts_complete_pairs": contrasts(primary, complete_only=True),
            "intensity": intensity(primary),
            "coverage": coverage(primary),
        },
    }
    if replicate_records is not None:
        result["replicate"] = {
            "contrasts": contrasts(replicate_records),
            "coverage": coverage(replicate_records),
        }
        result["seed_agreement"] = replicate(
            result["primary"]["contrasts"], result["replicate"]["contrasts"]
        )
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--primary", type=Path, required=True)
    parser.add_argument("--spec-primary", type=Path, required=True)
    parser.add_argument("--replicate", type=Path)
    parser.add_argument("--spec-replicate", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    primary = load(args.primary, json.loads(args.spec_primary.read_text()))
    other = (
        load(args.replicate, json.loads(args.spec_replicate.read_text()))
        if args.replicate
        else None
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(analyse(primary, other), indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
