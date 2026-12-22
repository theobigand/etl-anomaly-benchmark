"""Specification of the focused duplicate-detection study (DUPLICATE_DETECTION_PROTOCOL_2026-12-23).

Same tables, owner seeds and injected faults as the mechanism study, so the stored runs of the
other methods are the paired comparison.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from tools import mechanism_spec as ms

LEVELS = (("duplicate_row", 0.0), ("near_duplicate_row", 0.05), ("near_duplicate_row", 0.25))
RULE_SETS = ("duplicate_batch", "duplicate_history")


def build(owner_seed: int = ms.OWNER_SEED) -> dict:
    return {
        **ms.build(owner_seed),
        "study": f"exploratory-e14-duplicates-{owner_seed}",
        "detectors": ["rule_baseline"],
        "arms": [
            ms.arm(operator, severity, detectors=["rule_baseline"], rule_set=rule_set)
            for operator, severity in LEVELS
            for rule_set in RULE_SETS
        ],
    }


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name, spec in (
        ("study_spec_primary.json", build()),
        ("study_spec_replicate.json", build(ms.REPLICATE_SEED)),
    ):
        (out / name).write_text(json.dumps(spec, indent=1, sort_keys=True) + "\n")
