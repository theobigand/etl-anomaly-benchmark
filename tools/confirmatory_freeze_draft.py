"""Draft, unsigned freeze record and authorization template for the tabular confirmatory contrast.

Reads the unfrozen candidate list and writes what a freeze record would contain: the digest of the
list, the cluster counts under both readings of independence, the margin over the registered
requirement, and the status of each amendment condition. The output is marked as a draft that is not
in force. It reads no table, label or score, lifts no freeze and authorizes no run; the
authorization template lists the fields `research/unit_executor.py` binds, with placeholders that
only an authorization step fills.

    python -m tools.confirmatory_freeze_draft --candidates <candidate_list.json> --out <file>
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

#: clusters needed at design effect 1.3: the single narrowed contrast at effect 0.10 and 0.05, and
#: the upper end of the joint requirement of the family of three at effect 0.10 with the neural
#: variability ratio 1.62 measured in the neural exploratory study (220 effective clusters; planning
#: sd 0.318; see docs/roadmap/CONFIRMATORY_DESIGN_ASSESSMENT_2026-12-20.md). The earlier 142 is out.
REQUIRED = {"0.10": 107, "0.05": 416, "family_joint_0.10_k1.62": 286}
STATUS = "draft_unsigned_not_in_force"
CONDITIONS = {
    "freeze_record_dated_with_digests": "not met: this draft is unsigned",
    "origin_and_licence_read": "partial: catalogue statements only for the new tables",
    "freeze_lifted_and_authorization_bound": "not met: no authorization exists",
}
AUTHORIZATION_FIELDS = (
    "study",
    "purpose",
    "protocol",
    "unit",
    "groups",
    "detectors",
    "config_sha256",
)


def draft(candidates: dict, raw: bytes) -> dict:
    records = candidates["records"]
    cautious = len({r["cluster_cautious"] for r in records})
    best = len({r["cluster_best"] for r in records})
    return {
        "status": STATUS,
        "candidate_list_sha256": hashlib.sha256(raw).hexdigest(),
        "candidate_list_frozen_flag": candidates.get("frozen"),
        "records": len(records),
        "records_by_source": candidates["summary"]["records_by_source"],
        "clusters": {"cautious": cautious, "best": best},
        "required_clusters": REQUIRED,
        "margin_at_effect_0.10": {
            "cautious": cautious - REQUIRED["0.10"],
            "best": best - REQUIRED["0.10"],
        },
        "margin_family_joint_at_effect_0.10": {
            "cautious": cautious - REQUIRED["family_joint_0.10_k1.62"],
            "best": best - REQUIRED["family_joint_0.10_k1.62"],
        },
        "margin_at_effect_0.05": {
            "cautious": cautious - REQUIRED["0.05"],
            "best": best - REQUIRED["0.05"],
        },
        "amendment_conditions": CONDITIONS,
        "authorization_template": {
            k: f"<bound at authorization: {k}>" for k in AUTHORIZATION_FIELDS
        },
        "view_digests": {
            r["group"]: r["view_sha256"] for r in sorted(records, key=lambda r: r["group"])
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidates", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    raw = args.candidates.read_bytes()
    out = draft(json.loads(raw), raw)
    args.out.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(
        {
            k: out[k]
            for k in ("status", "clusters", "margin_at_effect_0.10", "margin_at_effect_0.05")
        }
    )


if __name__ == "__main__":
    main()
