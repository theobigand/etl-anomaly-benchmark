"""Fetch the selected OpenML candidates and check their structure (no labels, no detectors).

For each candidate of ``selection.json`` the catalogue's parquet file is stored under
``<root>/<did>/raw`` with its address, SHA-256, size and collection time (``fetch_log.jsonl``,
append-only; a stored file is never fetched again). The structural check reads the table only to
count rows and columns, constant columns, missing shares and duplicate rows, and writes
``structure.jsonl``. A candidate is structurally usable when it keeps at least 1000 rows and at
least 4 non-constant columns with at most half of their values missing. Nothing about a target
column, a score or an anomaly is read.

    python -m tools.openml_fetch fetch --selection <selection.json> --root <dir> --part reserve
    python -m tools.openml_fetch check --root <dir> --out <structure.jsonl>
    python -m tools.openml_fetch register --selection <selection.json> \\
        --structure <structure.jsonl> --out <registered_groups.json>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

API = "https://www.openml.org/api/v1/json/data"
MAX_BYTES = 300_000_000
MIN_ROWS, MIN_COLUMNS, MAX_MISSING = 1000, 4, 0.5


def _open(url: str) -> bytes:
    request = urllib.request.Request(
        url, headers={"User-Agent": "etl-benchmark-acquisition (academic research)"}
    )
    for wait in (0, 10, 30, 90):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(request, timeout=120) as response:  # noqa: S310 - https only
                return response.read(MAX_BYTES + 1)
        except urllib.error.HTTPError as error:
            if error.code != 429:
                raise
    raise RuntimeError(f"still rate limited: {url}")


def fetch(selection: Path, root: Path, part: str) -> dict[str, int]:
    chosen = json.loads(selection.read_text())[f"{part}_candidates"]
    root.mkdir(parents=True, exist_ok=True)
    log = root / "fetch_log.jsonl"
    done = {json.loads(x)["did"] for x in log.read_text().splitlines()} if log.exists() else set()
    counts: dict[str, int] = {}
    with log.open("a") as handle:
        for entry in chosen:
            did = entry["did"]
            if did in done:
                continue
            record = {"did": did, "name": entry["name"], "part": part, "licence": entry["licence"]}
            try:
                meta = json.loads(_open(f"{API}/{did}"))["data_set_description"]
                url = meta.get("parquet_url") or meta.get("url")
                body = _open(url)
                if len(body) > MAX_BYTES:
                    record |= {"status": "skipped", "reason": "file larger than the size limit"}
                else:
                    target = root / did / "raw"
                    target.mkdir(parents=True, exist_ok=True)
                    (target / "dataset.pq").write_bytes(body)
                    record |= {
                        "status": "stored",
                        "url": url,
                        "sha256": hashlib.sha256(body).hexdigest(),
                        "bytes": len(body),
                        "format": "parquet" if url.endswith(".pq") else "other",
                        "collected_at": datetime.now(UTC).isoformat(timespec="seconds"),
                        "md5_catalogue": meta.get("md5_checksum"),
                    }
            except (urllib.error.URLError, RuntimeError, KeyError, ValueError) as error:
                record |= {"status": "failed", "reason": f"{type(error).__name__}: {error}"[:200]}
            handle.write(json.dumps(record, sort_keys=True) + "\n")
            counts[record["status"]] = counts.get(record["status"], 0) + 1
    return counts


def check(root: Path, out: Path) -> dict[str, int]:
    import pandas as pd

    stored = [
        json.loads(x) for x in (root / "fetch_log.jsonl").read_text().splitlines() if x.strip()
    ]
    counts: dict[str, int] = {}
    with out.open("w") as handle:
        for record in stored:
            if record["status"] != "stored":
                continue
            row = {"did": record["did"], "name": record["name"], "sha256": record["sha256"]}
            try:
                frame = pd.read_parquet(root / record["did"] / "raw" / "dataset.pq")
                varying = [c for c in frame.columns if frame[c].nunique(dropna=True) > 1]
                usable = [c for c in varying if frame[c].isna().mean() <= MAX_MISSING]
                row |= {
                    "rows": len(frame),
                    "columns": frame.shape[1],
                    "non_constant": len(varying),
                    "usable_columns": len(usable),
                    "numeric": int(sum(pd.api.types.is_numeric_dtype(frame[c]) for c in usable)),
                    "missing_share": round(float(frame.isna().mean().mean()), 4),
                    "duplicate_rows": int(frame.duplicated().sum()),
                }
                ok = len(frame) >= MIN_ROWS and len(usable) >= MIN_COLUMNS
                row |= {
                    "usable": ok,
                    "reason": "meets the structural rule"
                    if ok
                    else "too few rows or usable columns",
                }
            except Exception as error:  # noqa: BLE001 - any unreadable file is logged, not fatal
                row |= {"usable": False, "reason": f"unreadable: {type(error).__name__}"}
            handle.write(json.dumps(row, sort_keys=True) + "\n")
            key = "usable" if row["usable"] else "not_usable"
            counts[key] = counts.get(key, 0) + 1
    return counts


KNOWN_COLLECTION = re.compile(
    r"\buci\b|machine learning repository|adbench|statlog|\bkdd|libsvm|openml-cc18|delve"
    r"|r package|datasets package|scikit|sklearn|\bogb\b|mnist",
    re.I,
)


def provenance_flag(cache: Path | None, did: str) -> str | None:
    """A fixed text rule: the catalogue description or tags name a known benchmark collection.

    Such a table was probably used in earlier benchmark studies, so it cannot stay in the protected
    reserve; it remains registered for exploratory use. A table whose description is silent is not
    thereby shown to be unexposed (see the limits in the record).
    """
    if cache is None or not (cache / f"data_{did}.json").exists():
        return None
    d = json.loads((cache / f"data_{did}.json").read_text())["data_set_description"]
    tags = d.get("tag") or []
    tags = [tags] if isinstance(tags, str) else tags
    found = KNOWN_COLLECTION.search(f"{d.get('description') or ''} {' '.join(tags)}")
    return f"description or tags mention {found.group(0)!r}" if found else None


def register(
    selection: Path, structure: Path, out: Path, cache: Path | None = None
) -> dict[str, int]:
    """Registry records for the structurally usable candidates, never opened for outcomes."""
    chosen = json.loads(selection.read_text())
    meta = {
        e["did"]: (part, e)
        for part in ("reserve", "exploratory")
        for e in chosen[f"{part}_candidates"]
    }
    groups = []
    for line in structure.read_text().splitlines():
        row = json.loads(line)
        if not row["usable"]:
            continue
        part, entry = meta[row["did"]]
        origin = entry.get("origin_url") or ""
        flag = provenance_flag(cache, row["did"])
        host = urllib.parse.urlparse(origin).netloc or "unstated"
        groups.append(
            {
                "id": f"openml:{row['did']}",
                "name": row["name"],
                "partition": part,
                "protected_reserve": part == "reserve" and flag is None,
                "provenance_flag": flag,
                "curator": host,
                "origin_url": origin or None,
                "licence": entry["licence"],
                "licence_basis": "catalogue statement; upstream terms not read",
                "rows": row["rows"],
                "columns": row["columns"],
                "sha256": row["sha256"],
                "exposure": "none: no label, score or detector result has been read",
            }
        )
    out.write_text(json.dumps({"groups": groups}, indent=1, sort_keys=True) + "\n")
    return {
        "registered": len(groups),
        "protected_reserve": sum(g["protected_reserve"] for g in groups),
        "flagged_for_known_collection": sum(g["provenance_flag"] is not None for g in groups),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--selection", type=Path, required=True)
    f.add_argument("--root", type=Path, required=True)
    f.add_argument("--part", choices=("reserve", "exploratory"), required=True)
    c = sub.add_parser("check")
    c.add_argument("--root", type=Path, required=True)
    c.add_argument("--out", type=Path, required=True)
    r = sub.add_parser("register")
    r.add_argument("--selection", type=Path, required=True)
    r.add_argument("--structure", type=Path, required=True)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--catalogue-cache", type=Path)
    args = parser.parse_args()
    if args.command == "register":
        print(json.dumps(register(args.selection, args.structure, args.out, args.catalogue_cache)))
    elif args.command == "fetch":
        print(json.dumps(fetch(args.selection, args.root, args.part)))
    else:
        print(json.dumps(check(args.root, args.out)))


if __name__ == "__main__":
    main()
