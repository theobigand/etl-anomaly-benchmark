"""Issue-level inventory from a read-only snapshot of the GitHub issues (one row per issue).

Counts acceptance-criteria boxes and classifies each issue. It counts boxes; it does not re-check
a criterion against the implementation.

Usage: python -m tools.issue_inventory SNAPSHOT_DIR [--plan PLAN_JSON] [--csv PATH]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from dataclasses import asdict, dataclass, fields
from pathlib import Path

LEGACY_LAST = 54  # issues #2 to #54 were reconciled against their closing evidence on 2026-12-06


@dataclass(frozen=True)
class Row:
    number: int
    title: str
    state: str
    old_milestone: str
    new_milestone: str
    ticked: int
    unticked: int
    klass: str


def classify(
    number: int, state: str, ticked: int, unticked: int, moved: bool, reopened: bool
) -> str:
    if reopened:
        return "closed-reopened"
    if state == "open":
        return "open-moved" if moved else "open-unmoved"
    if ticked + unticked == 0:
        return "closed-no-checkboxes"
    if unticked == 0:
        return "closed-all-criteria-ticked"
    if ticked == 0 and number <= LEGACY_LAST:
        return "closed-unticked-legacy-reconciled-2026-12-06"
    return "closed-partly-ticked-needs-criterion-review"


def build(snapshot: Path, plan: dict) -> list[Row]:
    moves = plan.get("issues", {})
    reopen = {int(n) for n in plan.get("reopen", [])}
    out = []
    for path in sorted(
        (snapshot / "issues").glob("[0-9]*.json"), key=lambda p: int(p.stem.split(".")[0])
    ):
        if path.name.endswith(".comments.json"):
            continue
        doc = json.loads(path.read_text())
        body = doc.get("body") or ""
        ticked = len(re.findall(r"^\s*- \[[xX]\]", body, re.M))
        unticked = len(re.findall(r"^\s*- \[ \]", body, re.M))
        old = (doc.get("milestone") or {}).get("title", "")
        number = doc["number"]
        new = moves.get(str(number), {}).get("milestone", old)
        out.append(
            Row(
                number,
                doc["title"],
                doc["state"],
                old,
                new,
                ticked,
                unticked,
                classify(
                    number, doc["state"], ticked, unticked, str(number) in moves, number in reopen
                ),
            )
        )
    return out


def write_csv(rows: list[Row], path: Path) -> None:
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=[f.name for f in fields(Row)], lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(asdict(r) for r in rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument(
        "--plan", type=Path, default=Path("docs/maintenance/traceability/issue_plan_existing.json")
    )
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args(argv)
    rows = build(args.snapshot, json.loads(args.plan.read_text()))
    if args.csv:
        write_csv(rows, args.csv)
    counts: dict[str, int] = {}
    for row in rows:
        counts[row.klass] = counts.get(row.klass, 0) + 1
    print(json.dumps({"issues": len(rows), "classes": counts}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
