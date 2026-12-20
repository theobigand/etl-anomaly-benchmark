"""Licence classes of the confirmatory candidate list and their effect on the cluster counts.

Zenodo licences are the record statements of the three acquisition draws (upstream terms not
read). OpenML licences are the catalogue strings recorded at selection; the bare string "Public" is
reported as ambiguous because OpenML uses it as a visibility value. Earlier tables take the class
and the upstream status of their entry in ``dataset_registry_v2/acquired_sources.json``.
"""

from __future__ import annotations

import argparse
import glob
import json
from collections import Counter
from pathlib import Path
from typing import Any

READINGS = {
    "all": lambda k: False,
    "without_non_commercial_or_no_derivatives": lambda k: k.endswith(
        ("non_commercial", "no_derivatives")
    ),
    "strict": lambda k: (
        k.endswith(("non_commercial", "no_derivatives", "ambiguous_public", "unstated"))
        or (k.startswith("earlier:") and k != "earlier:open/verified")
    ),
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


def openml_licences(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if "did" in node and "licence" in node:
                out["openml_" + str(node["did"])] = node["licence"]
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    for path in sorted(glob.glob(str(root / "acquisition*/selection.json"))):
        walk(json.loads(Path(path).read_text()))
    return out


def earlier_licences(root: Path) -> dict[str, str]:
    """Group -> ``licence_class/upstream_status`` in the acquired-sources register."""
    entries = json.loads((root / "dataset_registry_v2/acquired_sources.json").read_text())[
        "entries"
    ]
    out: dict[str, set[str]] = {}
    for e in entries:
        for key in (e.get("family"), e.get("system")):
            if key:
                out.setdefault(key, set()).add(f"{e['licence_class']}/{e.get('upstream_status')}")
    return {k: ",".join(sorted(v)) for k, v in out.items()}


def openml_class(licence: str | None) -> str:
    if licence is None:
        return "unstated"
    if licence.strip().lower() == "public":
        return "ambiguous_public"
    return licence_class(licence.lower().replace(" ", "-").replace("cc0:-public-domain", "cc-zero"))


def build(
    candidates: list[dict[str, Any]],
    licences: dict[str, str | None],
    openml: dict[str, str] | None = None,
    earlier: dict[str, str] | None = None,
) -> dict[str, Any]:
    classes = {}
    for r in candidates:
        if r["source"] == "zenodo":
            classes[r["group"]] = licence_class(licences.get(r["group"]))
        elif r["source"] == "openml" and openml is not None:
            classes[r["group"]] = "openml:" + openml_class(openml.get(r["group"]))
        elif r["source"] == "earlier" and earlier is not None:
            classes[r["group"]] = "earlier:" + earlier.get(r["group"], "not joined")
        else:
            classes[r["group"]] = "n/a"
    effect = {}
    for name, dropped in READINGS.items():
        kept = [r for r in candidates if not dropped(classes[r["group"]])]
        effect[name] = {
            "records": len(kept),
            "cautious_clusters": len({r["cluster_cautious"] for r in kept}),
            "best_case_clusters": len({r["cluster_best"] for r in kept}),
        }
    return {
        "classes": dict(sorted(Counter(classes.values()).items())),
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
    result = build(
        candidates,
        zenodo_licences(args.evidence),
        openml_licences(args.evidence),
        earlier_licences(args.evidence),
    )
    args.output.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(json.dumps(result["effect"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
