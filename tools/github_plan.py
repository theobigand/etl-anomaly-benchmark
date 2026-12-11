"""Plan and apply the 2026-12-11 GitHub restructuring through the authenticated gh CLI.

Dry-run by default; every write is idempotent and the key -> issue number map is saved after
each creation so an interrupted run resumes. Old issue text is never deleted: a status block is
added above it.

Usage: python -m tools.github_plan {milestones,new,existing} [--apply]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import time
from collections import Counter
from pathlib import Path

REPO = "theobigand/etl-anomaly-benchmark"
TRACE = Path("docs/maintenance/traceability")
ENG = "Authorized by the 2026-12-11 owner brief (engineering, synthetic data, local only)."
OWN = (
    "Owner decision required before any change of visibility, release, publication, cost "
    "or protected evidence."
)
SCI = (
    "Engineering and protocol design authorized by the 2026-12-11 owner brief. "
    "Any scientific run needs a registered protocol, unit approval, a bound authorization record "
    "and the freeze lifted; protected evidence stays sealed."
)
MARK = ("<!-- program-status -->", "<!-- /program-status -->")
AREA = {
    "M01": "area:planning",
    "M02": "area:governance",
    "M03": "area:methods",
    "M04": "area:datasets",
    "M05": "area:experimental-engine",
    "M06": "area:machine-learning",
    "M07": "area:experiments",
    "M08": "area:machine-learning",
    "M09": "area:statistics",
    "M10": "area:data-engineering",
    "M11": "area:observability",
    "M12": "area:mlops",
    "M13": "area:aiops",
    "M14": "area:agentic",
    "M15": "area:analytics",
    "M16": "area:portfolio",
    "M17": "area:reproducibility",
    "M18": "area:publication",
}
STALE_LABELS = ("roadmap:C-optional", "roadmap:D-future", "status:if-time", "status:awaiting-owner")
DOD = (
    "All acceptance criteria are met and each is backed by a recorded command, test or artifact; "
    "relevant tests and gates pass locally; the paper, slides and Explorer are updated or a "
    "justified no-change outcome is recorded; no protected evidence was opened; the issue body "
    "lists what was not checked."
)


def _numbers(text: str, keymap: dict[str, int]) -> str:
    if text.strip() in ("-", ""):
        return "None."
    return ", ".join(f"#{keymap[k]}" if k in keymap else k for k in re.split(r",\s*", text.strip()))


def render_new_body(entry: dict, keymap: dict[str, int]) -> str:
    criteria = "\n".join(f"- [ ] {c}" for c in entry["acceptance"])
    return (
        f"## Objective\n{entry['objective']}\n\n## Scope\n{entry['scope']}\n\n"
        f"## Non-goals\n{entry['non_goals']}\n\n"
        f"## Origin\n{entry['origin']}. Program of 2026-12-11 "
        "(traceability: `docs/maintenance/traceability/`).\n\n"
        f"## Dependencies\n{_numbers(entry['depends'], keymap)}\n\n"
        f"## Priority\n{entry['priority'].upper()}; milestone {entry['milestone']}.\n\n"
        f"## Acceptance criteria\n{criteria}\n\n## Definition of Done\n{DOD}\n\n"
        f"## Required evidence\n{entry['evidence']}\n\n"
        f"## Authorization status\n{entry['authorization']}\n"
    )


def labels_for(entry: dict) -> list[str]:
    scope = "scope:engineering" if entry["authorization"] == ENG else "scope:thesis"
    out = ["program:2026-12", scope, f"priority:{entry['priority']}", AREA[entry["milestone"][:3]]]
    auth = entry["authorization"]
    out.append("status:awaiting-owner" if auth == OWN else "status:actionable")
    if auth == SCI:
        out.append("scientific:approval-required")
    return out


def compress(ids: list[str]) -> str:
    """Compact a sorted list of T-identifiers into ranges (T126-T158, T200)."""
    nums = sorted(int(i[1:]) for i in ids)
    out, start = [], 0
    while start < len(nums):
        end = start
        while end + 1 < len(nums) and nums[end + 1] == nums[end] + 1:
            end += 1
        out.append(f"T{nums[start]:03d}" + (f"-T{nums[end]:03d}" if end > start else ""))
        start = end + 1
    return ", ".join(out)


def status_block(
    milestone: str,
    counts: dict[str, int],
    note: str,
    tasks: str = "",
    links: str = "",
    priority: str = "",
) -> str:
    tally = ", ".join(f"{v} {k.lower().replace('_', ' ')}" for k, v in sorted(counts.items()))
    lines = [
        f"{MARK[0]}",
        f"**Program status (2026-12-11).** Milestone: {milestone}."
        + (f" Priority: {priority.upper()}." if priority else ""),
        f"Historical tasks ({tally or 'no task rows'}): {tasks or 'none mapped to this issue'}.",
        note,
    ]
    if links:
        lines.append(f"Work now continues in: {links}.")
    lines += [
        "Authorization: engineering is authorized by the owner brief of 2026-12-11; a scientific "
        "run needs a registered protocol, unit approval, a bound authorization record and the "
        "freeze lifted. Definition of Done: the criteria below plus the program Definition of "
        "Done of the linked issues. Where the roadmap-status block below (2026-12-10) says "
        "optional or future, this block takes precedence.",
        "Nothing here records an approval, attestation or human check.",
        MARK[1],
    ]
    return "\n".join(lines) + "\n\n"


def apply_status_block(body: str, block: str) -> str:
    pattern = re.compile(re.escape(MARK[0]) + r".*?" + re.escape(MARK[1]) + r"\n*", re.S)
    return block + pattern.sub("", body or "", count=1)


def label_changes(have: set[str], status: str) -> tuple[list[str], list[str]]:
    """Labels to add and to remove for an existing issue; the chosen status is never removed."""
    drop = sorted((have & set(STALE_LABELS)) - {status})
    add = sorted({"program:2026-12", status} - have)
    return add, drop


BOX = re.compile(r"^(\s*- \[)([ xX])(\] )(T\d{3})\b(.*)$")


def sync_boxes(body: str, rows: dict[str, dict]) -> tuple[str, list[tuple[str, str]]]:
    """Tick or untick task checkboxes from the matrix; return the body and (task, change) pairs.

    A COMPLETED task is ticked, an INCOMPLETE, BLOCKED or OWNER_DEPENDENT task is not; a task that
    loses its tick gets a dated note naming the issue that now carries it. Other lines are kept.
    """
    out, changes = [], []
    for line in body.split("\n"):
        m = BOX.match(line)
        row = rows.get(m.group(4)) if m else None
        if not m or not row or row["status"] == "SUPERSEDED":
            out.append(line)
            continue
        ticked = m.group(2) in "xX"
        want = row["status"] == "COMPLETED"
        if ticked == want:
            out.append(line)
        elif want:
            note = "_(2026-12-11: verified, see the traceability matrix)_"
            out.append(f"{m.group(1)}x{m.group(3)}{m.group(4)}{m.group(5)} {note}")
            changes.append((m.group(4), "ticked"))
        else:
            where = row.get("carried_by") or row.get("issue", "")
            note = f"_(2026-12-11: {row['status']}, carried by {where})_"
            out.append(f"{m.group(1)} {m.group(3)}{m.group(4)}{m.group(5)} {note}")
            changes.append((m.group(4), "unticked"))
    return "\n".join(out), changes


def gh(*args: str, stdin: str | None = None, tries: int = 5) -> str:
    if args[:2] == ("issue", "create"):
        tries = 1  # a lost reply must not create a duplicate; the title match adopts it on re-run
    for attempt in range(tries):
        run = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True)
        if run.returncode == 0:
            return run.stdout
        if "connection reset" not in run.stderr and "timeout" not in run.stderr.lower():
            raise RuntimeError(run.stderr.strip())
        time.sleep(3 * (attempt + 1))
    raise RuntimeError("gh failed after retries: " + run.stderr.strip())


def load_plan(root: Path) -> list[dict]:
    return json.loads((root / TRACE / "issue_plan_new.json").read_text())


def milestone_titles(plan: list[dict]) -> list[str]:
    return sorted({e["milestone"] for e in plan})


def order(plan: list[dict]) -> list[dict]:
    done: set[str] = set()
    out: list[dict] = []
    pending = list(plan)
    while pending:
        ready = [
            e
            for e in pending
            if all(d in done or d in ("-", "") for d in e["depends"].replace(" ", "").split(","))
        ]
        if not ready:
            raise ValueError("dependency cycle")
        for e in ready:
            out.append(e)
            done.add(e["key"])
            pending.remove(e)
    return out


def task_rows(root: Path, issue: int) -> list[dict]:
    rows = csv.DictReader((root / TRACE / "TASK_MATRIX_2026-12-11.csv").open())
    return [r for r in rows if r["issue"] == f"#{issue}"]


def task_counts(root: Path, issue: int) -> dict[str, int]:
    return dict(Counter(r["status"] for r in task_rows(root, issue)))


def cmd_milestones(root: Path, apply: bool) -> None:
    plan = load_plan(root)
    have = {
        m["title"] for m in json.loads(gh("api", f"repos/{REPO}/milestones?state=all&per_page=100"))
    }
    for title in milestone_titles(plan):
        if title in have:
            continue
        print("milestone", title)
        if apply:
            gh(
                "api",
                f"repos/{REPO}/milestones",
                "-f",
                f"title={title}",
                "-f",
                "description=Program 2026-12-11",
            )


def cmd_new(root: Path, apply: bool) -> None:
    plan = load_plan(root)
    path = root / TRACE / "issue_map.json"
    keymap: dict[str, int] = json.loads(path.read_text()) if path.exists() else {}
    existing = {
        i["title"]: i["number"]
        for i in json.loads(
            gh(
                "issue",
                "list",
                "--repo",
                REPO,
                "--state",
                "all",
                "--limit",
                "800",
                "--json",
                "number,title",
            )
        )
    }
    for entry in order(plan):
        if entry["key"] in keymap:
            continue
        if entry["title"] in existing:
            keymap[entry["key"]] = existing[entry["title"]]
            continue
        print("issue", entry["key"], entry["title"])
        if not apply:
            continue
        args = [
            "issue",
            "create",
            "--repo",
            REPO,
            "--title",
            entry["title"],
            "--milestone",
            entry["milestone"],
        ]
        for label in labels_for(entry):
            args += ["--label", label]
        url = gh(*args, "--body-file", "-", stdin=render_new_body(entry, keymap)).strip()
        keymap[entry["key"]] = int(url.rsplit("/", 1)[1])
        path.write_text(json.dumps(keymap, indent=1, sort_keys=True) + "\n")
        time.sleep(2)


def cmd_existing(root: Path, apply: bool) -> None:
    spec = json.loads((root / TRACE / "issue_plan_existing.json").read_text())
    keymap = json.loads((root / TRACE / "issue_map.json").read_text())
    plan = {e["key"]: e for e in load_plan(root)}
    for number, item in sorted(spec["issues"].items(), key=lambda kv: int(kv[0])):
        view = json.loads(
            gh("issue", "view", number, "--repo", REPO, "--json", "body,state,title,labels")
        )
        rows = task_rows(root, int(number))
        links = ", ".join(f"#{keymap[k]}" for k in item.get("links", []) if k in keymap)
        priority = ", ".join(
            sorted({plan[k]["priority"] for k in item.get("links", [])}, reverse=False)[:1]
        )
        block = status_block(
            item["milestone"],
            task_counts(root, int(number)),
            item["note"],
            compress([r["task"] for r in rows]),
            links,
            item.get("priority", priority),
        )
        body = apply_status_block(view["body"], block)
        have = {label["name"] for label in view["labels"]}
        add, drop = label_changes(have, item.get("status", "status:actionable"))
        print(
            "issue",
            number,
            item["milestone"],
            "reopen" if int(number) in spec["reopen"] else "",
            add,
            drop,
        )
        if not apply:
            continue
        args = [
            "issue",
            "edit",
            number,
            "--repo",
            REPO,
            "--milestone",
            item["milestone"],
            "--body-file",
            "-",
        ]
        if item.get("title"):
            args += ["--title", item["title"]]
        for label in add:
            args += ["--add-label", label]
        for label in drop:
            args += ["--remove-label", label]
        gh(*args, stdin=body)
        first_application = MARK[0] not in view["body"]
        if int(number) in spec["reopen"] and view["state"] == "CLOSED" and first_application:
            gh("issue", "reopen", number, "--repo", REPO)
        time.sleep(1)


def cmd_sync(root: Path, apply: bool) -> None:
    rows = {
        r["task"]: r for r in csv.DictReader((root / TRACE / "TASK_MATRIX_2026-12-11.csv").open())
    }
    spec = json.loads((root / TRACE / "issue_plan_existing.json").read_text())
    numbers = sorted(
        {int(n) for n in spec["issues"]} | {int(r["issue"][1:]) for r in rows.values()}
    )
    for number in numbers:
        view = json.loads(gh("issue", "view", str(number), "--repo", REPO, "--json", "body,state"))
        body, changes = sync_boxes(view["body"] or "", rows)
        if not changes:
            continue
        unticked = [t for t, c in changes if c == "unticked"]
        reopen = view["state"] == "CLOSED" and bool(unticked)
        print(
            "issue",
            number,
            view["state"],
            f"{len(changes) - len(unticked)} ticked, {len(unticked)} unticked",
            "REOPEN" if reopen else "",
        )
        if apply:
            gh("issue", "edit", str(number), "--repo", REPO, "--body-file", "-", stdin=body)
            if reopen:
                gh("issue", "reopen", str(number), "--repo", REPO)
            time.sleep(1)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("milestones", "new", "existing", "sync"))
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args(argv)
    {"milestones": cmd_milestones, "new": cmd_new, "existing": cmd_existing, "sync": cmd_sync}[
        args.command
    ](args.root, args.apply)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
