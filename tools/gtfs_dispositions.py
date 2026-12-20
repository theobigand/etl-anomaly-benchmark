"""Explicit disposition of every selected transit feed from the recorded evidence.

One record per selected candidate, in this order of cause: not downloaded (the fetch reason),
downloaded but not a usable feed (the structure reason), usable and loaded (floors met).
Reads recorded evidence only; no feed is opened and no score exists. A loaded feed is not a
protected reserve cluster (the registry marks ``protected_reserve`` false); its pathway is the
relational load unit under the calibration amendment drafts, with the registered floor deciding
whether it is eligible for the registered unit or only for the small-source descriptive pathway.

    python -m tools.gtfs_dispositions --root <repo> --out <file>
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

DISCOVERY = "verification/evidence/acquisition_gtfs_2026-12-19"
REGISTRY = "verification/evidence/confirmatory_registry_gtfs_2026-12-19"


def view_name(feed_id: str) -> str:
    return "gtfs_" + re.sub(r"[^a-z0-9]+", "_", feed_id.lower()).strip("_")


def _lines(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def build(root: Path) -> dict:
    sel = json.loads((root / DISCOVERY / "selection.json").read_text())["candidates"]
    fetch = {r["id"]: r for r in _lines(root / DISCOVERY / "fetch_log.jsonl")}
    structure = {r["id"]: r for r in _lines(root / DISCOVERY / "structure.jsonl")}
    loadable = {
        g["view"]: g
        for g in json.loads((root / REGISTRY / "loadability.json").read_text())["groups"]
    }
    rows = []
    for c in sel:
        fid, view = c["id"], view_name(c["id"])
        if not fetch.get(fid, {}).get("ok"):
            row = ("not_downloaded", fetch.get(fid, {}).get("reason") or "no fetch record")
        elif not structure.get(fid, {}).get("usable"):
            row = ("not_usable", structure.get(fid, {}).get("reason") or "no structure record")
        elif view in loadable and loadable[view]["registered_floor"]:
            row = ("relational_registered_floor_met", "loaded; trips and stop times meet the floor")
        elif view in loadable and loadable[view]["small_source_floor"]:
            row = ("relational_small_source_only", "loaded; meets only the small-source floor")
        else:
            row = ("not_usable", "usable by structure but absent from the loadability record")
        rows.append({"id": fid, "view": view, "disposition": row[0], "reason": row[1]})
    return {
        "candidates": len(rows),
        "counts": dict(Counter(r["disposition"] for r in rows)),
        "rows": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = build(args.root)
    args.out.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(out["counts"])


if __name__ == "__main__":
    main()
