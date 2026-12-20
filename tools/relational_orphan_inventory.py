"""Which relational sources carry natural orphans, from the recorded view manifests only.

The label-free rule of the relational load unit is calibrated on the orphan shares of clean loads,
so its behaviour depends on the natural orphan rate of the source: with none the threshold is zero
and the rule is trivial, with some it is noisy. This inventory counts, from the recorded relation
counts (``checked`` references and ``orphans`` per declared key; no table is opened), how many keys,
views and source families fall in each regime. A key is usable for a calibration study when it has
at least ``MIN_CHECKED`` references (enough rows for 100 loads of 24 rows) and a natural orphan
share between ``LOW`` and ``HIGH``.

    python -m tools.relational_orphan_inventory --root <repo> --out <file>
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

REGISTRY = "verification/evidence/dataset_registry_v2"
MIN_CHECKED, LOW, HIGH = 2400, 0.001, 0.30
#: the keys the unit does not model as a plain foreign key (research/relational_units.UNMODELLED)
UNMODELLED = {("fec_federal_campaign_finance_2024", "pas2.OTHER_ID")}


def family(view: str, child: str) -> str:
    """Source family: a StackExchange site is one family with its siblings."""
    return "stackexchange" if view == "stackexchange" or child.count("/") else view


def build(root: Path) -> dict:
    manifest = json.loads((root / REGISTRY / "experimental_views.json").read_text())
    supplement = json.loads((root / REGISTRY / "wave1_relational_relations.json").read_text())
    keys = []
    for view, entry in sorted(manifest.items()):
        for r in entry.get("relations") or supplement.get(view, []):
            if r["checked"] > 0 and (view, r["child"]) not in UNMODELLED:
                keys.append(
                    {
                        "view": view,
                        "family": family(view, r["child"]),
                        "child": r["child"],
                        "parent": r["parent"],
                        "checked": r["checked"],
                        "orphans": r["orphans"],
                        "share": r["orphans"] / r["checked"],
                    }
                )
    usable = [k for k in keys if k["checked"] >= MIN_CHECKED and LOW <= k["share"] <= HIGH]
    return {
        "keys": len(keys),
        "views": len({k["view"] for k in keys}),
        "zero_orphan_keys": sum(k["orphans"] == 0 for k in keys),
        "usable_keys": len(usable),
        "usable_views": len({k["view"] for k in usable}),
        "usable_families": sorted({k["family"] for k in usable}),
        "regimes": dict(
            Counter(
                "none"
                if k["orphans"] == 0
                else "low"
                if k["share"] < LOW
                else "usable"
                if k["share"] <= HIGH
                else "high"
                for k in keys
            )
        ),
        "usable": sorted(usable, key=lambda k: -k["checked"]),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = build(args.root)
    args.out.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print({k: v for k, v in out.items() if k != "usable"})


if __name__ == "__main__":
    main()
