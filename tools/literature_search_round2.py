"""Second literature round: the registered queries against arXiv and DBLP.

Protocol: docs/roadmap/LITERATURE_REFRESH_PROTOCOL_2026-12-11.md. The queries are fixed in
QUERIES before any result is read. Every query goes to search_log.csv (appended) and every
returned work to candidates_round2.csv; works already in candidates_raw.csv are flagged, not
dropped. No account, key or personal detail is sent.

Usage: python -m tools.literature_search_round2 [--out verification/literature] [--per-query 15]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

ARXIV = "https://export.arxiv.org/api/query"
DBLP = "https://dblp.org/search/publ/api"
QUERIES: dict[str, list[str]] = {
    "A1": ["data pipeline anomaly detection", "ETL data quality monitoring"],
    "A2": ["data validation machine learning pipelines", "data unit tests"],
    "A3": ["tabular anomaly detection benchmark", "unsupervised outlier detection evaluation"],
    "A4": ["data error injection benchmark", "synthetic anomaly generation benchmark"],
    "A5": ["data error taxonomy", "data pipeline quality issues"],
    "A6": ["Bayesian comparison of classifiers", "statistical comparison multiple datasets"],
    "A7": ["outlier detection model selection", "algorithm selection anomaly detection"],
    "A8": ["concept drift detection benchmark", "data stream anomaly detection evaluation"],
    "A9": ["data observability", "machine learning monitoring production"],
    "A10": ["AIOps incident management", "root cause analysis microservices benchmark"],
    "A11": ["LLM agents incident remediation", "LLM agents data engineering"],
}
ATOM = "{http://www.w3.org/2005/Atom}"


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def parse_arxiv(xml_text: str) -> list[dict]:
    root = ET.fromstring(xml_text)  # noqa: S314 - fixed https endpoint, response is data only
    works = []
    for entry in root.findall(f"{ATOM}entry"):
        works.append(
            {
                "id": clean(entry.findtext(f"{ATOM}id")).rsplit("/abs/", 1)[-1],
                "title": clean(entry.findtext(f"{ATOM}title")),
                "year": clean(entry.findtext(f"{ATOM}published"))[:4],
                "venue": "arXiv",
                "doi": "",
                "abstract": clean(entry.findtext(f"{ATOM}summary")),
            }
        )
    return works


def parse_dblp(body: dict) -> list[dict]:
    hits = (body.get("result", {}).get("hits", {}) or {}).get("hit", []) or []
    works = []
    for hit in hits:
        info = hit.get("info", {})
        works.append(
            {
                "id": info.get("key", ""),
                "title": clean(str(info.get("title", ""))),
                "year": str(info.get("year", "")),
                "venue": clean(str(info.get("venue", ""))),
                "doi": info.get("doi", ""),
                "abstract": "",
            }
        )
    return works


def fetch(url: str, attempts: int = 4) -> bytes:
    """GET with a growing pause after a rate limit (HTTP 429); other errors are raised."""
    request = urllib.request.Request(url, headers={"User-Agent": "literature-review-script"})
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310 - https
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code != 429 or attempt == attempts - 1:
                raise
            time.sleep(30 * (attempt + 1))
    raise AssertionError("unreachable")


def search_arxiv(query: str, count: int) -> list[dict]:
    params = {"search_query": f"all:{query}", "max_results": str(count), "sortBy": "relevance"}
    return parse_arxiv(fetch(f"{ARXIV}?{urllib.parse.urlencode(params)}").decode())


def search_dblp(query: str, count: int) -> list[dict]:
    params = {"q": query, "format": "json", "h": str(count)}
    return parse_dblp(json.loads(fetch(f"{DBLP}?{urllib.parse.urlencode(params)}")))


def normal(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("verification/literature"))
    parser.add_argument("--per-query", type=int, default=15)
    args = parser.parse_args(argv)
    known = {normal(r["title"]) for r in csv.DictReader((args.out / "candidates_raw.csv").open())}
    today, log, rows = date.today().isoformat(), [], []
    for axis, queries in QUERIES.items():
        for query in queries:
            for index, search in (("arXiv", search_arxiv), ("DBLP", search_dblp)):
                try:
                    works = [
                        w for w in search(query, args.per_query) if int(w["year"] or 0) >= 2015
                    ]
                    status = len(works)
                except urllib.error.HTTPError as error:
                    works, status = [], f"failed: HTTP {error.code}"
                except (OSError, ValueError, ET.ParseError) as error:
                    works, status = [], f"failed: {type(error).__name__}"
                log.append(
                    {
                        "date": today,
                        "index": index,
                        "axis": axis,
                        "query": query,
                        "total_matches": "",
                        "returned": status,
                    }
                )
                rows += [
                    {
                        "index": index,
                        "axis": axis,
                        "query": query,
                        **w,
                        "in_round1": normal(w["title"]) in known,
                    }
                    for w in works
                ]
                time.sleep(3.0)
    with (args.out / "search_log.csv").open("a", newline="") as handle:
        csv.DictWriter(handle, fieldnames=list(log[0]), lineterminator="\n").writerows(log)
    with (args.out / "candidates_round2.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(log)} queries, {len(rows)} results")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
