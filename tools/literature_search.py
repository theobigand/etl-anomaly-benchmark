"""Run the registered literature queries against OpenAlex and log every query and result.

Protocol: docs/roadmap/LITERATURE_REFRESH_PROTOCOL_2026-12-11.md. Queries are fixed in
QUERIES before any result is read; every query, its date and its result count go to
search_log.csv; every returned
work goes to candidates_raw.csv for screening. No account, key or personal detail is sent.

Usage: python -m tools.literature_search [--out verification/literature] [--per-page 25]
"""

from __future__ import annotations

import argparse
import csv
import json
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

API = "https://api.openalex.org/works"
FROM_DATE = "2015-01-01"
QUERIES: dict[str, list[str]] = {
    "A1": [
        "anomaly detection ETL data pipeline",
        "data pipeline failure detection data quality monitoring",
        "ELT data warehouse anomaly detection machine learning",
    ],
    "A2": [
        "automating large-scale data quality verification",
        "data validation machine learning pipelines constraints",
        "declarative data quality rules unit tests for data",
    ],
    "A3": [
        "tabular anomaly detection benchmark deep learning",
        "unsupervised anomaly detection algorithms comparative evaluation",
        "anomaly detection library PyOD",
    ],
    "A4": [
        "synthetic anomaly injection benchmark realism",
        "data error injection benchmark data cleaning",
        "time series anomaly benchmark flaws evaluation",
    ],
    "A5": [
        "taxonomy of data quality problems",
        "taxonomy of data errors dirty data",
        "data pipeline quality issues empirical study",
    ],
    "A6": [
        "statistical comparison of classifiers multiple datasets",
        "Bayesian comparison of classifiers region of practical equivalence",
        "cluster bootstrap dependent datasets benchmark inference",
    ],
    "A7": [
        "algorithm selection anomaly detection meta-learning",
        "model selection unsupervised outlier detection",
        "automated machine learning anomaly detection",
    ],
    "A8": [
        "concept drift detection data streams survey",
        "anomaly detection streaming data evaluation",
        "dataset shift tabular data benchmark temporal",
    ],
    "A9": [
        "data observability data pipelines",
        "MLOps monitoring machine learning model lifecycle",
        "service level objectives error budget reliability",
    ],
    "A10": [
        "AIOps incident management survey",
        "multimodal log metric trace anomaly detection microservices",
        "root cause analysis microservices benchmark dataset",
    ],
    "A11": [
        "LLM agents incident remediation operations",
        "agentic AI safe tool use evaluation",
        "LLM agents for data engineering pipelines",
    ],
}


def abstract_of(work: dict) -> str:
    index = work.get("abstract_inverted_index") or {}
    words = sorted((pos, word) for word, positions in index.items() for pos in positions)
    return " ".join(word for _, word in words)


def search(query: str, per_page: int) -> dict:
    params = {
        "search": query,
        "filter": f"from_publication_date:{FROM_DATE},type:article|preprint",
        "per-page": str(per_page),
        "select": (
            "id,doi,title,publication_year,type,cited_by_count,"
            "primary_location,abstract_inverted_index"
        ),
    }
    url = f"{API}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url, timeout=60) as response:  # noqa: S310 - fixed https endpoint
        return json.load(response)


def row_of(axis: str, query: str, work: dict) -> dict:
    venue = ((work.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
    return {
        "axis": axis,
        "query": query,
        "openalex": work["id"].rsplit("/", 1)[-1],
        "doi": work.get("doi") or "",
        "title": (work.get("title") or "").replace("\n", " "),
        "year": work.get("publication_year") or "",
        "venue": venue,
        "type": work.get("type") or "",
        "cited_by": work.get("cited_by_count") or 0,
        "abstract": abstract_of(work).replace("\n", " "),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("verification/literature"))
    parser.add_argument("--per-page", type=int, default=25)
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    log, rows = [], []
    for axis, queries in QUERIES.items():
        for query in queries:
            data = search(query, args.per_page)
            works = data.get("results", [])
            log.append(
                {
                    "date": today,
                    "index": "OpenAlex",
                    "axis": axis,
                    "query": query,
                    "total_matches": data.get("meta", {}).get("count", 0),
                    "returned": len(works),
                }
            )
            rows += [row_of(axis, query, w) for w in works]
            time.sleep(0.3)
    for name, content in (("search_log.csv", log), ("candidates_raw.csv", rows)):
        with (args.out / name).open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(content[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(content)
    print(f"{len(log)} queries, {len(rows)} results")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
