"""Outcome-blind acquisition of single-file open tables from Zenodo, with stated authors.

Why a second catalogue: the OpenML candidates mostly carry no stated origin, so their independence
cannot be read. Zenodo records state their authors and licence, so a provenance cluster can be
formed from the metadata (records sharing an author are one cluster). Rules fixed before the first
run: dataset records with open access, one tabular file (csv, csv.gz or tsv) of 50 KB to 80 MB,
an open licence, a month window from 2012 to 2026, and no description naming a benchmark
collection, a mirror of another repository, or generated data. Only metadata is read until the
fetch step, and the fetch step reads structure only (rows, columns), never a label or a score.

    python -m tools.zenodo_acquire discover --out <dir>
    python -m tools.zenodo_acquire select --out <dir> --seed 20261219 --count 400
    python -m tools.zenodo_acquire fetch --out <dir> --root <raw dir>
    python -m tools.zenodo_acquire register --out <dir> --root <raw dir> --groups <file>
"""

from __future__ import annotations

import argparse
import calendar
import gzip
import hashlib
import io
import json
import random
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

API = "https://zenodo.org/api/records"
LICENCE_OK = re.compile(r"^(cc0|cc-zero|cc-by|odbl|pddl|odc)", re.I)  # cc-zero is the id of CC0
TABLE = re.compile(r"\.(csv|csv\.gz|tsv)$", re.I)
EXCLUDED = re.compile(
    r"synthetic|simulated|artificial|generated|benchmark|openml|\buci\b|kaggle|mirror of|"
    r"imagenet|mnist|cifar|bnlearn",
    re.I,
)
SIZE = (50_000, 80_000_000)
ROWS = (1000, 500_000)
MIN_COLUMNS = 4
MONTHS = [(y, m) for y in range(2012, 2027) for m in range(1, 13) if (y, m) <= (2026, 11)]
PAGES, PAGE_SIZE = 8, 25  # the anonymous API caps a page at 25 records


def _open(url: str) -> bytes:
    request = urllib.request.Request(
        url, headers={"User-Agent": "etl-benchmark-acquisition (academic research)"}
    )
    for wait in (1.1, 10, 30, 90):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(request, timeout=120) as response:  # noqa: S310 - https only
                return response.read(SIZE[1] + 1)
        except urllib.error.HTTPError as error:
            if error.code != 429:
                raise
    raise RuntimeError(f"still rate limited: {url}")


def admission(hit: dict[str, Any]) -> dict[str, Any]:
    """Logged decision of one record: ``decision`` is ``candidate`` or ``removed`` with a reason."""
    meta = hit["metadata"]
    licence = (meta.get("license") or {}).get("id") or ""
    tables = [f for f in hit.get("files", []) if TABLE.search(f["key"])]
    text = " ".join(
        [meta.get("title") or "", meta.get("description") or "", *meta.get("keywords", [])]
    )
    reason = None
    if not LICENCE_OK.match(licence):
        reason = f"licence not open: {licence or 'none'}"
    elif len(tables) != 1:
        reason = f"{len(tables)} tabular files, one needed"
    elif not SIZE[0] <= tables[0]["size"] <= SIZE[1]:
        reason = "file size outside the window"
    elif EXCLUDED.search(text):
        reason = "description names a benchmark, a mirror or generated data"
    elif not meta.get("creators"):
        reason = "no stated author"
    return {
        "creators": [c.get("name", "") for c in meta.get("creators", [])],
        "decision": "removed" if reason else "candidate",
        "file": tables[0]["key"] if len(tables) == 1 else None,
        "id": str(hit["id"]),
        "licence": licence,
        "published": meta.get("publication_date"),
        "reason": reason,
        "size": tables[0]["size"] if len(tables) == 1 else None,
        "title": meta.get("title"),
        "url": (tables[0].get("links") or {}).get("self") if len(tables) == 1 else None,
    }


def clusters(rows: list[dict[str, Any]]) -> dict[str, str]:
    """Provenance cluster per record id.

    Records sharing a normalised author are one cluster, and so are records whose titles open with
    the same five words (an institution uploading one record per collector, for example).
    """
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for row in rows:
        names = [re.sub(r"\W+", " ", n).strip().lower() for n in row["creators"]]
        title = re.sub(r"^data from:?\s*", "", (row.get("title") or "").lower())
        family = " ".join(re.findall(r"\w+", title)[:5])
        keys = [f"a:{n}" for n in names if n] + ([f"t:{family}"] if family else [])
        for key in keys:
            parent[find(key)] = find(f"r:{row['id']}")
        find(f"r:{row['id']}")
    return {r["id"]: find(f"r:{r['id']}") for r in rows}


def discover(out: Path) -> dict[str, int]:
    out.mkdir(parents=True, exist_ok=True)
    log = out / "discovery_log.jsonl"
    seen = {json.loads(x)["id"] for x in log.read_text().splitlines()} if log.exists() else set()
    counts = {"candidate": 0, "removed": 0}
    with log.open("a") as handle:
        for year, month in MONTHS:
            last = f"{year}-{month:02d}-{calendar.monthrange(year, month)[1]}"
            query = (
                f"resource_type.type:dataset AND filetype:csv AND "
                f"publication_date:[{year}-{month:02d}-01 TO {last}]"
            )
            for page in range(1, PAGES + 1):
                params = {"q": query, "size": PAGE_SIZE, "page": page, "access_status": "open"}
                hits = json.loads(_open(f"{API}?{urllib.parse.urlencode(params)}"))["hits"]["hits"]
                for hit in hits:
                    row = admission(hit)
                    if row["id"] in seen:
                        continue
                    seen.add(row["id"])
                    handle.write(json.dumps(row, sort_keys=True) + "\n")
                    counts[row["decision"]] += 1
                if len(hits) < PAGE_SIZE:
                    break
    return counts


def select(out: Path, seed: int, count: int) -> dict[str, int]:
    rows = [json.loads(x) for x in (out / "discovery_log.jsonl").read_text().splitlines()]
    candidates = sorted((r for r in rows if r["decision"] == "candidate"), key=lambda r: r["id"])
    cluster_of = clusters(candidates)
    first: dict[str, dict[str, Any]] = {}
    for (
        row
    ) in candidates:  # one record per cluster, the lowest id, so a cluster is not counted twice
        first.setdefault(cluster_of[row["id"]], row)
    pool = sorted(first.values(), key=lambda r: r["id"])
    random.Random(seed).shuffle(pool)
    chosen = pool[:count]
    (out / "selection.json").write_text(
        json.dumps({"seed": seed, "candidates": chosen, "pool": len(pool)}, indent=1) + "\n"
    )
    return {"candidates": len(candidates), "clusters": len(pool), "selected": len(chosen)}


def _read(body: bytes, name: str):
    import pandas as pd

    raw = gzip.decompress(body) if name.lower().endswith(".gz") else body
    sep = "\t" if name.lower().replace(".gz", "").endswith(".tsv") else None
    engine = "python" if sep is None else "c"
    try:
        return pd.read_csv(io.BytesIO(raw), sep=sep, engine=engine)
    except (
        UnicodeDecodeError
    ):  # shortcut: latin-1 reads any byte, so a wrong guess garbles text only
        return pd.read_csv(io.BytesIO(raw), sep=sep, engine=engine, encoding="latin-1")


def fetch(out: Path, root: Path) -> dict[str, int]:
    chosen = json.loads((out / "selection.json").read_text())["candidates"]
    root.mkdir(parents=True, exist_ok=True)
    log = root / "fetch_log.jsonl"
    rows = [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []
    done = {r["id"] for r in rows if r["status"] != "failed"}  # a failed record is tried again
    counts: dict[str, int] = {}
    with log.open("a") as handle:
        for entry in chosen:
            if entry["id"] in done:
                continue
            record = {"id": entry["id"], "title": entry["title"], "url": entry["url"]}
            try:
                body = _open(entry["url"])
                frame = _read(body, entry["file"])
                usable = ROWS[0] <= len(frame) <= ROWS[1] and frame.shape[1] >= MIN_COLUMNS
                target = root / entry["id"] / "raw"
                target.mkdir(parents=True, exist_ok=True)
                (target / entry["file"].replace("/", "_")).write_bytes(body)
                record |= {
                    "bytes": len(body),
                    "collected_at": datetime.now(UTC).isoformat(timespec="seconds"),
                    "columns": int(frame.shape[1]),
                    "rows": int(len(frame)),
                    "sha256": hashlib.sha256(body).hexdigest(),
                    "status": "stored" if usable else "unusable",
                }
                if usable:
                    frame.to_parquet(target / "dataset.pq")
            except Exception as error:  # noqa: BLE001 - one bad file must not stop the run
                record |= {"status": "failed", "reason": f"{type(error).__name__}: {error}"[:200]}
            handle.write(json.dumps(record, sort_keys=True) + "\n")
            counts[record["status"]] = counts.get(record["status"], 0) + 1
    return counts


def register(out: Path, root: Path, groups: Path) -> dict[str, int]:
    meta = {e["id"]: e for e in json.loads((out / "selection.json").read_text())["candidates"]}
    cluster_of = clusters(list(meta.values()))
    stored = [json.loads(x) for x in (root / "fetch_log.jsonl").read_text().splitlines()]
    records = []
    for row in stored:
        if row["status"] != "stored":
            continue
        entry = meta[row["id"]]
        records.append(
            {
                "cluster": cluster_of[row["id"]],
                "columns": row["columns"],
                "curator": "; ".join(entry["creators"][:3]),
                "exposure": "none: no label, score or detector result has been read",
                "id": f"zenodo:{row['id']}",
                "licence": entry["licence"],
                "licence_basis": "record statement; upstream terms not read",
                "name": entry["title"],
                "origin_url": f"https://zenodo.org/records/{row['id']}",
                "partition": "reserve",
                "protected_reserve": True,
                "provenance_flag": None,
                "rows": row["rows"],
                "sha256": row["sha256"],
            }
        )
    groups.write_text(json.dumps({"groups": records}, indent=1, sort_keys=True) + "\n")
    return {"registered": len(records), "clusters": len({r["cluster"] for r in records})}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="step", required=True)
    for name in ("discover", "select", "fetch", "register"):
        step = sub.add_parser(name)
        step.add_argument("--out", type=Path, required=True)
        if name == "select":
            step.add_argument("--seed", type=int, required=True)
            step.add_argument("--count", type=int, required=True)
        if name in ("fetch", "register"):
            step.add_argument("--root", type=Path, required=True)
        if name == "register":
            step.add_argument("--groups", type=Path, required=True)
    args = parser.parse_args()
    steps = {
        "discover": lambda: discover(args.out),
        "select": lambda: select(args.out, args.seed, args.count),
        "fetch": lambda: fetch(args.out, args.root),
        "register": lambda: register(args.out, args.root, args.groups),
    }
    print(json.dumps(steps[args.step]()))


if __name__ == "__main__":
    main()
