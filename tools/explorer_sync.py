"""Keep the local Thesis Explorer in step with the repository.

``docs/maintenance/explorer_coverage.json`` maps each tracked area to the Explorer pages that
explain it (longest prefix wins; ``""`` covers root files only). A tracked file outside every
area, or an area with no file left, fails the check. When the local Explorer is present, the page
identifiers are verified too and its own exporter is run, which rejects broken links, unknown
values, missing sources and unlisted studies, detectors or technologies.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COVERAGE = "docs/maintenance/explorer_coverage.json"
EXPLORER = "private/explorer"


def area_of(path: str, areas: dict[str, list[str]]) -> str | None:
    if "/" not in path:
        return "" if "" in areas else None
    matches = [a for a in areas if a and path.startswith(a)]
    return max(matches, key=len) if matches else None


def check(files: list[str], areas: dict[str, list[str]], pages: set[str] | None) -> list[str]:
    used: set[str] = set()
    problems = []
    for path in files:
        area = area_of(path, areas)
        if area is None:
            problems.append(f"not covered by the Explorer: {path}")
        else:
            used.add(area)
    problems += [f"area has no tracked file: {a!r}" for a in areas if a not in used]
    problems += [f"area {a!r} lists no page" for a, ids in areas.items() if not ids]
    if pages is not None:
        problems += [
            f"area {a!r}: unknown page {i}"
            for a, ids in areas.items()
            for i in ids
            if i not in pages
        ]
    return problems


def tracked(root: Path) -> list[str]:
    out = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"], check=True, capture_output=True, text=True
    ).stdout
    return [p for p in out.split("\0") if p]


def main(argv: list[str], root: Path = ROOT) -> int:
    areas = json.loads((root / COVERAGE).read_text())
    explorer = root / EXPLORER
    topics = explorer / "content" / "topics"
    full = "--coverage-only" not in argv and topics.is_dir()
    pages = {p.stem for p in topics.glob("*.md")} if full else None
    problems = check(tracked(root), areas, pages)
    for p in problems:
        print(p)
    if pages is None:
        print("coverage map checked; Explorer pages not verified")
        return 1 if problems else 0
    export = subprocess.run(
        [sys.executable, "-B", str(explorer / "tools" / "export_data.py")], cwd=root
    )
    return 1 if problems or export.returncode else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
