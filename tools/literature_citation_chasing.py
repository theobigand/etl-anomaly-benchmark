"""Third literature round: backward and forward citation chasing through OpenAlex.

Protocol: docs/roadmap/LITERATURE_REFRESH_PROTOCOL_2026-12-11.md. Seeds are the included works of
verification/literature/extraction.csv. Backward: works cited by at least MIN_LINKS seeds.
Forward: works citing at least MIN_LINKS seeds. The threshold is fixed here before any result is
read. Every returned link is counted, none is judged by this script; screening is a separate,
recorded step. No account, key or personal detail is sent.

Usage: python -m tools.literature_citation_chasing [--out verification/literature]
"""

from __future__ import annotations

import argparse
import csv
import json
import time
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date
from pathlib import Path

API = "https://api.openalex.org"
MIN_LINKS = 3
PAGE = 200


def short(identifier: str) -> str:
    return identifier.rsplit("/", 1)[-1]


def aggregate(links: dict[str, list[str]], minimum: int = MIN_LINKS) -> list[tuple[str, int]]:
    """Works linked from at least ``minimum`` distinct seeds, by count then identifier."""
    counts: Counter[str] = Counter()
    for seed, targets in links.items():
        counts.update(set(targets) - {seed})
    return sorted(((w, n) for w, n in counts.items() if n >= minimum), key=lambda p: (-p[1], p[0]))


def _get(path: str, params: dict[str, str]) -> dict:
    url = f"{API}{path}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(url, headers={"User-Agent": "literature-review-script"})  # noqa: S310
    with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310 - fixed https host
        return json.load(response)


def backward(seed: str) -> list[str]:
    work = _get(f"/works/{seed}", {"select": "id,referenced_works"})
    return [short(w) for w in work.get("referenced_works", [])]


def forward(seed: str) -> list[str]:
    ids: list[str] = []
    cursor = "*"
    while cursor and len(ids) < 2000:
        page = _get(
            "/works",
            {"filter": f"cites:{seed}", "select": "id", "per-page": str(PAGE), "cursor": cursor},
        )
        ids += [short(w["id"]) for w in page["results"]]
        cursor = page["meta"].get("next_cursor")
        time.sleep(0.2)
    return ids


def describe(ids: list[str]) -> dict[str, dict]:
    found: dict[str, dict] = {}
    for start in range(0, len(ids), 50):
        batch = ids[start : start + 50]
        page = _get(
            "/works",
            {
                "filter": "openalex:" + "|".join(batch),
                "select": "id,title,publication_year,primary_location,doi,type",
                "per-page": "50",
            },
        )
        for w in page["results"]:
            source = (w.get("primary_location") or {}).get("source") or {}
            found[short(w["id"])] = {
                "title": w.get("title") or "",
                "year": w.get("publication_year") or "",
                "venue": source.get("display_name") or "",
                "doi": w.get("doi") or "",
                "type": w.get("type") or "",
            }
        time.sleep(0.2)
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=Path("verification/literature"))
    args = parser.parse_args(argv)
    with (args.out / "extraction.csv").open() as handle:
        seeds = [row["openalex"] for row in csv.DictReader(handle)]
    seen = set()
    with (args.out / "screening.csv").open() as handle:
        seen = {short(row.get("openalex") or row.get("id") or "") for row in csv.DictReader(handle)}
    rows = []
    for direction, fetch in (("backward", backward), ("forward", forward)):
        links = {}
        for seed in seeds:
            try:
                links[seed] = fetch(seed)
            except OSError as error:
                links[seed] = []
                print(f"{direction} {seed}: {error}")
        chosen = aggregate(links)
        info = describe([w for w, _ in chosen])
        for work, count in chosen:
            row = info.get(work, {})
            rows.append(
                {
                    "direction": direction,
                    "openalex": work,
                    "links_from_seeds": count,
                    "seen_in_round1": work in seen,
                    "title": row.get("title", ""),
                    "year": row.get("year", ""),
                    "venue": row.get("venue", ""),
                    "doi": row.get("doi", ""),
                    "type": row.get("type", ""),
                    "date": date.today().isoformat(),
                }
            )
    with (args.out / "candidates_round3.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=list(rows[0]) if rows else ["direction"], lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"seeds": len(seeds), "candidates": len(rows)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
