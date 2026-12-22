"""Check that every quoted passage of the incident records occurs in the raw source page.

Fetches each record's URL, strips the markup and searches for the quoted strings (single-quoted in
the record text). Nothing is rewritten in the records.

    python tools/incident_quote_check.py --records JSON --cache DIR --output JSON
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import urllib.request
from collections.abc import Sequence
from pathlib import Path
from typing import Any

QUOTE = re.compile(r"(?<![A-Za-z])'([^']{8,}?)'(?![A-Za-z])")
FIELDS = ("what_happened", "documented_cause", "detector_visible_symptom")


def normal(text: str) -> str:
    """Lower case, plain quotes and dashes, single spaces."""
    for old, new in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'), ("–", "-"), ("—", "-")):
        text = text.replace(old, new)
    return " ".join(text.lower().split())


def page_text(raw: str) -> str:
    raw = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", raw)
    return normal(html.unescape(re.sub(r"<[^>]+>", " ", raw)))


def quotes(record: dict[str, Any]) -> list[str]:
    found = []
    for field in FIELDS:
        found += QUOTE.findall(str(record.get(field, "")))
    return found


def check(record: dict[str, Any], text: str) -> dict[str, Any]:
    wanted = quotes(record)
    missing = [q for q in wanted if normal(q).strip(" .,;") not in text]
    return {
        "id": record["id"],
        "quotes": len(wanted),
        "found": len(wanted) - len(missing),
        "not_found": missing,
    }


def fetch(url: str, cache: Path) -> str:
    target = cache / (hashlib.sha256(url.encode()).hexdigest()[:16] + ".html")
    if not target.exists():
        request = urllib.request.Request(url, headers={"User-Agent": "research-source-check/1.0"})
        with urllib.request.urlopen(request, timeout=60) as response:
            target.write_bytes(response.read())
    return target.read_text(errors="replace")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--records", type=Path, nargs="+", required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    args.cache.mkdir(parents=True, exist_ok=True)
    out = []
    for path in args.records:
        for record in json.loads(path.read_text())["records"]:
            try:
                text = page_text(fetch(record["url"], args.cache))
            except Exception as error:  # an unreachable source is listed, not skipped
                out.append({"id": record["id"], "error": f"{type(error).__name__}"})
                continue
            out.append(check(record, text))
    args.output.write_text(json.dumps({"records": out}, indent=1) + "\n")
    reached = [r for r in out if "error" not in r]
    print(
        json.dumps(
            {
                "records": len(out),
                "unreachable": len(out) - len(reached),
                "quotes": sum(r["quotes"] for r in reached),
                "found": sum(r["found"] for r in reached),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
