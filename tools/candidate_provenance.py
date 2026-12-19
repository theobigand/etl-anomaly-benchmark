"""Per-candidate licence and origin table, joined from existing evidence, with the gaps named.

Joins the unfrozen candidate list with the catalogue licence of the OpenML and Zenodo selections,
the model-assisted origin readings (catalogue descriptions only) and, for the earlier groups, the
acquired source registry. Reads no data file, label or score. A record without a licence or origin
reading is listed as a gap, not filled in.

    python -m tools.candidate_provenance --root <repo> --out <file>
"""

from __future__ import annotations

import argparse
import glob
import json
from collections import Counter
from pathlib import Path

EV = "verification/evidence"


def _json(path):
    return json.loads(Path(path).read_text())


def build(root: Path) -> dict:
    records = _json(root / EV / "confirmatory_candidates_2026-12-19/candidate_list.json")["records"]
    licence, origin = {}, {}
    sel = _json(root / EV / "acquisition_2026-12-18/selection.json")
    for key in ("reserve_candidates", "exploratory_candidates"):
        for r in sel[key]:
            licence[f"openml_{r['did']}"] = r.get("licence")
    for f in glob.glob(str(root / EV / "acquisition_zenodo*/selection.json")):
        for r in _json(f)["candidates"]:
            licence[f"zenodo_{r['id']}"] = r.get("licence")
    for f in glob.glob(str(root / EV / "*/origin_reading.json")):
        for r in _json(f)["rows"]:
            origin[str(r["did"])] = r["origin_class"]
    registry = {}
    for y in _json(root / EV / "dataset_registry_v2/acquired_sources.json")["entries"]:
        for k in (y["id"], y.get("family"), y.get("system")):
            if k:
                registry.setdefault(str(k).split(":")[-1], y["licence_class"])
    rows = []
    for r in records:
        g = r["group"]
        if r["source"] == "earlier":
            lic, org = registry.get(g), "earlier registry (origin read at its acquisition)"
        else:
            lic, org = licence.get(g), origin.get(g.split("_", 1)[1])
        rows.append({"group": g, "source": r["source"], "licence": lic, "origin_class": org})
    return {
        "records": len(rows),
        "licence_missing": [r["group"] for r in rows if not r["licence"]],
        "origin_missing": [r["group"] for r in rows if not r["origin_class"]],
        "licence_counts": dict(Counter(str(r["licence"]) for r in rows)),
        "origin_counts": dict(Counter(str(r["origin_class"]) for r in rows)),
        "rows": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = build(args.root)
    args.out.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(
        {
            k: (len(v) if isinstance(v, list) else v)
            for k, v in out.items()
            if k not in ("rows", "licence_counts", "origin_counts")
        }
    )


if __name__ == "__main__":
    main()
