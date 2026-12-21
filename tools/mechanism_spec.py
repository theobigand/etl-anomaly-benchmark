"""Specifications of the mechanism-sensitivity study (exploratory, injected faults, exposed tables).

Question: with the data, the detectors and the registered positives held fixed, does changing how a
fault is generated change recall at the registered budget, the ranking of detectors, the gap
between rule baselines and learned detectors, or the effect of intensity?

Design (fixed before any result is read; see
``docs/roadmap/MECHANISM_SENSITIVITY_PROTOCOL_2026-12-21.md``):

- six exposed mixed-type tables, the same participations as the rules-versus-models comparison;
- ten paired contrasts built from the twenty operator levels below;
- three learned detectors on the encoded representation (cap 5000 training rows) and two rule
  baselines fitted on the same capped training rows, in separate arms;
- the owner seed for the primary study and a replicate seed for a second, identical study.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

CAP = 5000
OWNER_SEED = 20261229
REPLICATE_SEED = 20261230
#: operator -> intensity levels (0.0 means the operator has no intensity)
LEVELS: dict[str, tuple[float, ...]] = {
    "scale": (10.0, 30.0),
    "shift": (2.0, 4.0),
    "shift_correlated": (2.0, 4.0),
    "collective_shift": (2.0, 4.0),
    "near_duplicate_row": (0.05, 0.25),
    "disguised_missing": (0.0,),
    "misaligned_fields": (0.0,),
    "invalid_category": (0.0,),
    "malformed_format": (0.0,),
    "missing_random": (0.0,),
    "missing_conditional": (0.0,),
    "duplicate_row": (0.0,),
    "order_violation": (0.0,),
    "representation_variant": (0.0,),
    "text_typo": (0.0,),
}
#: the contrasts of the analysis: name -> (reference operator, alternative operator), same intensity
CONTRASTS: dict[str, tuple[str, str]] = {
    "additive_vs_multiplicative": ("shift", "scale"),
    "single_vs_joint_columns": ("shift", "shift_correlated"),
    "independent_vs_collective_rows": ("shift", "collective_shift"),
    "random_vs_conditional_missingness": ("missing_random", "missing_conditional"),
    "exact_vs_near_duplicate": ("duplicate_row", "near_duplicate_row"),
    "swap_vs_order_violation": ("misaligned_fields", "order_violation"),
    "format_vs_representation": ("malformed_format", "representation_variant"),
    "format_vs_typo": ("malformed_format", "text_typo"),
    "code_vs_typo": ("invalid_category", "text_typo"),
    "sentinel_vs_blank": ("disguised_missing", "missing_random"),
}
#: mixed-type tables of exposed groups: group, category, rows of the training partition
TABLES = [
    ("openml_40536", "C2a", 5864),
    ("openml_981", "C2a", 7075),
    ("openml_43642", "C2a", 9610),
    ("openml_43963", "C2a", 19708),
    ("openml_46147", "C2a", 18602),
    ("openml_46939", "C2a", 35000),
]
LEARNED = ("iforest", "knn", "autoencoder")
RULES = ("ge_generic", "train_constraints")


def arm(operator: str, severity: float, **extra) -> dict:
    return {
        "protocol": "P-TAB",
        "operator": operator,
        "severity": severity,
        "fit_cap": CAP,
        **extra,
    }


def arms() -> list[dict]:
    out = []
    for operator, levels in LEVELS.items():
        for severity in levels:
            out.append(arm(operator, severity, detectors=list(LEARNED), representation="encoded"))
            for rule_set in RULES:
                out.append(arm(operator, severity, detectors=["rule_baseline"], rule_set=rule_set))
    return out


def build(owner_seed: int = OWNER_SEED) -> dict:
    return {
        "study": f"exploratory-e12-mechanism-sensitivity-{owner_seed}",
        "purpose": "exploratory",
        "evidence_class": "injected",
        "owner_seed": owner_seed,
        "detectors": ["rule_baseline", *LEARNED],
        "participations": [
            {"group": g, "category": c, "protocol": "P-TAB", "train_rows": rows}
            for g, c, rows in TABLES
        ],
        "arms": arms(),
    }


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name, spec in (
        ("study_spec_primary.json", build()),
        ("study_spec_replicate.json", build(REPLICATE_SEED)),
    ):
        (out / name).write_text(json.dumps(spec, indent=1, sort_keys=True) + "\n")
