"""Outcome-blind candidate discovery of flat tables in the OpenML catalogue.

Reads catalogue metadata only (name, size, licence, origin); no data file is downloaded, no label,
score or detector result is looked at. The admission rules below are fixed before the first run and
every candidate gets a logged decision with its reason (append-only JSON lines).

    python -m tools.openml_candidates --out <dir> [--limit N]

The catalogue pages are cached in ``<dir>/cache`` so a rerun does not ask the service again.
"""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "https://www.openml.org/api/v1/json"
ROWS = (1000, 2_000_000)  # the executor needs at least 1000 test units
FEATURES = (5, 500)
LICENCE_OK = re.compile(r"^(public|cc0|cc[- ]by|public domain|odbl|odc|open)", re.I)
UCI = re.compile(r"archive\.ics\.uci\.edu|\bUCI\b|uci machine learning", re.I)


def _get(url: str, cache: Path) -> dict:
    if cache.exists():
        return json.loads(cache.read_text())
    request = urllib.request.Request(
        url, headers={"User-Agent": "etl-benchmark-discovery (academic research)"}
    )
    for wait in (0, 10, 30, 90, 240):  # the service answers 429 under load; wait and retry
        time.sleep(wait)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310 - fixed https host
                body = response.read().decode("utf-8")
            break
        except urllib.error.HTTPError as error:
            if error.code != 429:
                raise
    else:
        raise RuntimeError(f"still rate limited: {url}")
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(body)
    time.sleep(0.4)
    return json.loads(body)


def listing(cache_dir: Path, limit: int | None) -> list[dict]:
    out: list[dict] = []
    offset = 0
    while True:
        url = (
            f"{API}/data/list/status/active/limit/1000/offset/{offset}"
            f"/number_instances/{ROWS[0]}..{ROWS[1]}/number_features/{FEATURES[0]}..{FEATURES[1]}"
        )
        try:
            page = _get(url, cache_dir / f"list_{offset}.json")["data"]["dataset"]
        except urllib.error.HTTPError as error:  # an empty page is a 412 on this service
            if error.code == 412:
                break
            raise
        out.extend(page)
        if len(page) < 1000 or (limit and len(out) >= limit):
            break
        offset += 1000
    return out[:limit] if limit else out


def quality(entry: dict, name: str) -> float | None:
    for item in entry.get("quality", []):
        if item["name"] == name:
            return float(item["value"])
    return None


def decide(
    detail: dict, rows: float | None, features: float | None, known: set[str]
) -> tuple[str, str]:
    """The admission rules, in order; the first that fails is the logged reason."""
    d = detail["data_set_description"]
    if rows is None or not ROWS[0] <= rows <= ROWS[1]:
        return "rejected", "rows outside 1000..2000000"
    if features is None or not FEATURES[0] <= features <= FEATURES[1]:
        return "rejected", "features outside 5..500"
    if not LICENCE_OK.match(str(d.get("licence") or "")):
        return "rejected", "licence missing or not an open or research licence"
    text = f"{d.get('original_data_url') or ''} {d.get('description') or ''}"
    if UCI.search(text):
        return "rejected", "origin is UCI (curator already dominant)"
    if re.sub(r"[^a-z0-9]", "", d["name"].lower()) in known:
        return "rejected", "name already in the registry"
    return "admitted_candidate", "meets the fixed rules; not yet registered"


def run(out: Path, limit: int | None, known: set[str]) -> dict[str, int]:
    out.mkdir(parents=True, exist_ok=True)
    cache = out / "cache"
    seen: set[str] = set()
    counts: dict[str, int] = {}
    log = out / "discovery_log.jsonl"
    done = {json.loads(x)["did"] for x in log.read_text().splitlines()} if log.exists() else set()
    with log.open("a") as handle:
        for entry in sorted(listing(cache, limit), key=lambda e: (e["name"], int(e["version"]))):
            did = str(entry["did"])
            if did in done:
                continue
            name_key = re.sub(r"[^a-z0-9]", "", entry["name"].lower())
            if name_key in seen:
                decision, reason = "rejected", "older or later version of a name already examined"
                detail = {
                    "data_set_description": {
                        "name": entry["name"],
                        "licence": None,
                        "original_data_url": None,
                    }
                }
            else:
                seen.add(name_key)
                detail = _get(f"{API}/data/{did}", cache / f"data_{did}.json")
                decision, reason = decide(
                    detail,
                    quality(entry, "NumberOfInstances"),
                    quality(entry, "NumberOfFeatures"),
                    known,
                )
            d = detail["data_set_description"]
            handle.write(
                json.dumps(
                    {
                        "did": did,
                        "name": entry["name"],
                        "version": entry["version"],
                        "rows": quality(entry, "NumberOfInstances"),
                        "features": quality(entry, "NumberOfFeatures"),
                        "licence": d.get("licence"),
                        "origin_url": d.get("original_data_url"),
                        "decision": decision,
                        "reason": reason,
                    },
                    sort_keys=True,
                )
                + "\n"
            )
            counts[decision] = counts.get(decision, 0) + 1
    return counts


def known_names(root: Path) -> set[str]:
    """Names of the groups already in the registry, normalised the same way."""
    names: set[str] = set()
    for rel in ("verification/evidence/dataset_registry_v2/source_attributes.json",):
        path = root / rel
        if path.exists():
            names |= {re.sub(r"[^a-z0-9]", "", k.lower()) for k in json.loads(path.read_text())}
    inventory = root / "verification/evidence/dataset_registry/inventory.json"
    if inventory.exists():
        text = inventory.read_text()
        names |= {
            re.sub(r"[^a-z0-9]", "", m.lower()) for m in re.findall(r'"name":\s*"([^"]+)"', text)
        }
    return names


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    print(json.dumps(run(args.out, args.limit, known_names(Path.cwd())), indent=1))


if __name__ == "__main__":
    main()
