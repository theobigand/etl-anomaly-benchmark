"""Specification of the robustness extension of the mechanism-sensitivity study (exploratory).

Registered in ``docs/roadmap/ROBUSTNESS_EXTENSION_PROTOCOL_2026-12-22.md``. One factor moves at a
time from the base cell of the mechanism study (registered positives, clean training rows), on the
same tables, detectors and owner seeds, so the stored base runs are the paired reference.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from tools import mechanism_spec as ms

#: severity levels added to the stored levels 2 and 4
NEW_LEVELS = {"shift": (6.0, 8.0), "shift_correlated": (6.0, 8.0)}
#: mechanism -> severity of the base cell, for the prevalence and contamination factors
FACTOR_MECHANISMS = {"shift": 4.0, "missing_random": 0.0, "misaligned_fields_v2": 0.0}
PREVALENCES = (0.05, 0.10)
CONTAMINATIONS = (0.05, 0.10)


def _cell(operator: str, severity: float, **factor) -> list[dict]:
    learned = ms.arm(
        operator,
        severity,
        detectors=list(ms.LEARNED),
        representation="encoded",
        **factor,
    )
    rules = [
        ms.arm(operator, severity, detectors=["rule_baseline"], rule_set=rule_set, **factor)
        for rule_set in ms.RULES
    ]
    return [learned, *rules]


def arms() -> list[dict]:
    out: list[dict] = []
    for operator, levels in NEW_LEVELS.items():
        for severity in levels:
            out += _cell(operator, severity)
    out += _cell("misaligned_fields_v2", 0.0)  # its base cell did not exist before
    for operator, severity in FACTOR_MECHANISMS.items():
        for prevalence in PREVALENCES:
            out += _cell(operator, severity, prevalence=prevalence)
        for contamination in CONTAMINATIONS:
            out += _cell(operator, severity, contamination=contamination)
    return out


def build(owner_seed: int = ms.OWNER_SEED) -> dict:
    return {
        **ms.build(owner_seed),
        "study": f"exploratory-e13-robustness-extension-{owner_seed}",
        "arms": arms(),
    }


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name, spec in (
        ("study_spec_primary.json", build()),
        ("study_spec_replicate.json", build(ms.REPLICATE_SEED)),
    ):
        (out / name).write_text(json.dumps(spec, indent=1, sort_keys=True) + "\n")
