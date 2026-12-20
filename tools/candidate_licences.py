"""Licence classes of the confirmatory candidate list and their effect on the cluster counts.

Zenodo licences are the record statements of the three acquisition draws (upstream terms not
read); OpenML tables passed the open-licence filter of ``openml_candidates``; earlier tables are
covered by ``verification/dataset_licence_register.md``. Only the Zenodo records are classified.
"""

from __future__ import annotations

import argparse
import glob
import json
from collections import Counter
from pathlib import Path
from typing import Any

DROPS = {
    "all": set(),
    "without_no_derivatives": {"no_derivatives"},
    "without_non_commercial_or_no_derivatives": {"no_derivatives", "non_commercial"},
}


def licence_class(licence: str | None) -> str:
    if licence is None:
        return "unstated"
    parts = licence.split("-")
    if "nd" in parts[2:]:
        return "no_derivatives"
    if "nc" in parts[2:]:
        return "non_commercial"
    return "open"


def zenodo_licences(root: Path) -> dict[str, str | None]:
    out: dict[str, str | None] = {}
    for path in sorted(glob.glob(str(root / "acquisition_zenodo*/registered_groups.json"))):
        for records in json.loads(Path(path).read_text()).values():
            for record in records:
                out["zenodo_" + record["id"].split(":")[1]] = record.get("licence")
    return out


def build(candidates: list[dict[str, Any]], licences: dict[str, str | None]) -> dict[str, Any]:
    classes = {
        r["group"]: licence_class(licences.get(r["group"])) if r["source"] == "zenodo" else "n/a"
        for r in candidates
    }
    effect = {}
    for name, drop in DROPS.items():
        kept = [r for r in candidates if classes[r["group"]] not in drop]
        effect[name] = {
            "records": len(kept),
            "cautious_clusters": len({r["cluster_cautious"] for r in kept}),
            "best_case_clusters": len({r["cluster_best"] for r in kept}),
        }
    return {
        "classes": dict(sorted(Counter(classes.values()).items())),
        "licences": dict(
            sorted(
                Counter(licences.get(g) for g, k in classes.items() if k != "n/a").items(),
                key=lambda kv: str(kv[0]),
            )
        ),
        "effect": effect,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--evidence", type=Path, default=Path("verification/evidence"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    candidates = json.loads(
        (args.evidence / "confirmatory_candidates_2026-12-20/candidate_list.json").read_text()
    )["records"]
    result = build(candidates, zenodo_licences(args.evidence))
    args.output.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(json.dumps(result["effect"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
