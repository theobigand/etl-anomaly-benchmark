"""Specifications of the rules-versus-models comparison of the four conditions (exploratory).

Condition names: generic rules (Great Expectations suite fitted on the training rows), domain-oracle
rules (constraints read from the complete clean table), learned detectors on the numeric columns
only, learned detectors on the encoded representation. Two objectives, two specifications:

- equal resource: every fitted component sees at most ``CAP`` training rows and runs at defaults,
  with the same single-run time limit; the oracle fits nothing and is reported as unequal
  information;
- best achievable within a stated budget: learned detectors tuned label-free within their bounded
  search spaces (eight configurations, four for the lean neural budget), rules uncapped.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

CAP = 5000
OWNER_SEED = 20261227
REPLICATE_SEED = 20261228
#: fault types of the tabular unit: numeric (scale, shift), cell-level (placeholder, swap), text
OPERATORS = (
    ("scale", 30.0),
    ("shift", 4.0),
    ("disguised_missing", 0.0),
    ("misaligned_fields", 0.0),
    ("invalid_category", 0.0),
    ("malformed_format", 0.0),
)
#: mixed-type tables of exposed groups: group, category, rows of the training partition
TABLES_EQUAL = [
    ("openml_40536", "C2a", 5864),
    ("openml_981", "C2a", 7075),
    ("openml_43642", "C2a", 9610),
    ("openml_43963", "C2a", 19708),
    ("openml_46147", "C2a", 18602),
    ("openml_46939", "C2a", 35000),
]
TABLES_TUNED = TABLES_EQUAL[:5]
LEARNED = ("iforest", "knn", "autoencoder")
TUNED = {"iforest": "iforest_tuned", "knn": "knn_tuned", "autoencoder": "autoencoder_lean"}
RULES = ("ge_generic", "train_constraints")


def participations(tables) -> list[dict]:
    return [
        {"group": g, "category": c, "protocol": "P-TAB", "train_rows": rows}
        for g, c, rows in tables
    ]


def arm(operator: str, severity: float, **extra) -> dict:
    return {"protocol": "P-TAB", "operator": operator, "severity": severity, **extra}


def equal_resource_arms() -> list[dict]:
    arms = []
    for operator, severity in OPERATORS:
        for rule_set in RULES:
            arms.append(
                arm(operator, severity, detectors=["rule_baseline"], rule_set=rule_set, fit_cap=CAP)
            )
        arms.append(arm(operator, severity, detectors=["rule_baseline"], rule_set="domain_oracle"))
        for representation in ("numeric_only", "encoded"):
            arms.append(
                arm(
                    operator,
                    severity,
                    detectors=list(LEARNED),
                    representation=representation,
                    fit_cap=CAP,
                )
            )
    return arms


def best_achievable_arms() -> list[dict]:
    arms = []
    for operator, severity in OPERATORS:
        for rule_set in RULES:
            arms.append(arm(operator, severity, detectors=["rule_baseline"], rule_set=rule_set))
        for representation in ("numeric_only", "encoded"):
            arms.append(
                arm(
                    operator,
                    severity,
                    detectors=[TUNED[d] for d in LEARNED],
                    representation=representation,
                )
            )
    return arms


def build(objective: str, owner_seed: int = OWNER_SEED) -> dict:
    equal = objective == "equal_resource"
    return {
        "study": f"exploratory-e11-{objective.replace('_', '-')}-2026-12-21",
        "purpose": "exploratory",
        "evidence_class": "injected",
        "owner_seed": owner_seed,
        "detectors": ["rule_baseline", *(LEARNED if equal else TUNED.values())],
        "participations": participations(TABLES_EQUAL if equal else TABLES_TUNED),
        "arms": equal_resource_arms() if equal else best_achievable_arms(),
    }


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name, spec in (
        ("study_spec_equal_resource.json", build("equal_resource")),
        ("study_spec_equal_resource_seed2.json", build("equal_resource", REPLICATE_SEED)),
        ("study_spec_best_achievable.json", build("best_achievable")),
    ):
        (out / name).write_text(json.dumps(spec, indent=1, sort_keys=True) + "\n")
