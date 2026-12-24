"""Task-level traceability matrix for the thesis remediation backlog (T001 onwards).

Reads the canonical checklist volumes, checks the evidence each section cites and assigns every task
one status of the 2026-12-11 program vocabulary plus a revised objective, milestone and issue.
Earlier LIM, OPT, NA and LOCK dispositions are recorded as history and never as exemptions;
a ticked box without verifiable evidence is IMPLEMENTED_UNVERIFIED.

Usage: python -m tools.traceability_matrix [--root .] [--csv PATH] [--summary PATH]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path

VOLUME_DIR = "docs/thesis-remediation"
TRACE_DIR = "docs/maintenance/traceability"
TASK = re.compile(r"^\s*- \[([ x])\] (T\d{3})\b(.*)$")
TAG = re.compile(r"_\((\d{4}-\d{2}-\d{2}): ([A-Z]+)")
HEADING = re.compile(r"^## (\d+[a-c]?)\.")
LINK = re.compile(r"\]\(([^)#\s]+\.(?:md|json|csv|py|sh|tex|pdf|sha256))")
TICKS = re.compile(
    r"`([^`\s]+\.(?:py|md|json|csv|sh|yml|yaml|toml|tex|pdf|sha256|ts|sql|bib)(?:::\S+)?)`"
)

# Section number -> original tracking issue (tracking.json, issue titles R01-R16).
SECTION_ISSUE = {
    **{s: "#88" for s in ("01", "02", "03")},
    **{s: "#89" for s in ("04", "05")},
    "06": "#90",
    "07": "#91",
    "08": "#92",
    "09": "#92",
    "10": "#93",
    "11": "#93",
    "12": "#94",
    "13": "#95",
    "13b": "#95",
    "13c": "#95",
    "14a": "#96",
    "14b": "#96",
    "14c": "#96",
    "15": "#97",
    "16": "#97",
    "17": "#98",
    "18": "#98",
    "19a": "#99",
    "19b": "#99",
    "19c": "#99",
    "20": "#100",
    "21": "#101",
    "22": "#102",
    "23": "#103",
}
VOLUME_ISSUE = {"13": "#131"}
# Tasks that name an existing issue in their own text are tracked there.
TASK_ISSUE = {
    "T403": "#79",
    "T404": "#82",
    "T405": "#77",
    "T406": "#78",
    "T407": "#80",
    "T408": "#81",
    "T409": "#83",
    "T410": "#84",
}
# Milestone that owns the already-completed work of a volume.
VOLUME_MILESTONE = {
    **{v: "M03" for v in ("01", "02", "03")},
    "04": "M09",
    "05": "M09",
    "06": "M06",
    "07": "M07",
    "08": "M08",
    "09": "M05",
    "10": "M18",
    "11": "M17",
    "12": "M17",
    "13": "M05",
}
# Old disposition -> status of an unticked task. NA and LIM are reopened by the 2026-12-11 brief.
DISPOSITION_STATUS = {
    "LIM": "INCOMPLETE",
    "OPT": "INCOMPLETE",
    "NA": "INCOMPLETE",
    "LOCK": "BLOCKED",
    "SUP": "SUPERSEDED",
    "OWN": "OWNER_DEPENDENT",
    "REV": "OWNER_DEPENDENT",
    "": "OWNER_DEPENDENT",
}
# (first, last, milestone, revised objective, authorization, depends)
AUTH_NONE = "authorized by the 2026-12-11 brief; needs a registered protocol before any run"
AUTH_OWNER = "owner action or approval required"
AUTH_LOCK = "blocked by the confirmatory lock; owner decision on protected evidence"
REVISIONS: tuple[tuple[int, int, str, str, str, str], ...] = (
    (
        131,
        135,
        "M09",
        "Frequentist and hierarchical Bayesian comparison with prespecified ROPE bounds",
        AUTH_NONE,
        "M05 results",
    ),
    (149, 149, "M18", "Superseded by the reconstructed manuscript; keep the pointer", "none", "-"),
    (
        152,
        157,
        "M07",
        "Operational metrics: false alerts per 1,000 rows, duplicate handling and removal errors",
        AUTH_NONE,
        "M05 engine",
    ),
    (
        172,
        172,
        "M09",
        "Main-table promotion of oracle and label-free results, decided with the new analysis plan",
        AUTH_NONE,
        "M09",
    ),
    (
        175,
        198,
        "M06",
        "Fair rule-versus-model factorial comparison with domain rules and richer encodings",
        AUTH_NONE,
        "M05 engine; M04 corpus",
    ),
    (
        199,
        208,
        "M07",
        "Training-contamination and robust-statistics sensitivity study",
        AUTH_NONE,
        "M05 engine",
    ),
    (
        212,
        232,
        "M07",
        "Independent injectors for multivariate, cross-column, format and duplicate faults",
        AUTH_NONE,
        "M05 engine",
    ),
    (
        234,
        245,
        "M08",
        "Multi-stage adaptive hybrid pipelines with equal-budget and incremental-cost evaluation",
        AUTH_NONE,
        "M06 detectors; M07 faults",
    ),
    (
        247,
        256,
        "M06",
        "Original-versus-adapted detector ablations with an appendix table",
        AUTH_NONE,
        "M06 ecosystem",
    ),
    (
        258,
        263,
        "M05",
        "Equal-budget nested tuning, AutoML and multi-objective selection (issue #80)",
        AUTH_NONE,
        "M05 engine",
    ),
    (
        273,
        282,
        "M05",
        "Drift, recalibration, window-level monitors and valid-sequence LSTM re-assessment",
        AUTH_NONE,
        "M04 temporal sources",
    ),
    (
        283,
        284,
        "M10",
        "Industrial streams and sensor series through the event-driven platform",
        AUTH_NONE,
        "M04; M10",
    ),
    (
        287,
        303,
        "M05",
        "Isolated latency, memory, throughput and cost campaigns, capped and uncapped apart",
        AUTH_NONE,
        "M05 engine",
    ),
    (
        304,
        335,
        "M18",
        "Manuscript results and conclusions updated after each campaign; owner approves reviews",
        AUTH_OWNER,
        "M09 analyses",
    ),
    (337, 339, "M17", "Release and DOI after owner authorisation", AUTH_OWNER, "M17"),
    (342, 342, "M17", "Environment descriptions for every run environment", AUTH_NONE, "M17"),
    (344, 344, "M17", "Comparison with a newly obtained authorised data copy", AUTH_LOCK, "M04"),
    (
        349,
        349,
        "M17",
        "Publish raw scores or sufficient intermediates in the reproducible package",
        AUTH_OWNER,
        "M17",
    ),
    (365, 365, "M17", "New release consistent with the final PDF", AUTH_OWNER, "M18"),
    (
        372,
        373,
        "M18",
        "Funding and competing-interest declarations from the owner's real situation",
        AUTH_OWNER,
        "owner",
    ),
    (
        378,
        379,
        "M18",
        "Institutional disclosure and school formatting requirements",
        AUTH_OWNER,
        "owner; school rules",
    ),
    (
        381,
        381,
        "M04",
        "Semi-realistic ETL dataset with complete business constraints",
        AUTH_NONE,
        "M04",
    ),
    (
        382,
        382,
        "M04",
        "Search and verify documented real incidents; never invent incident evidence",
        AUTH_NONE,
        "M04",
    ),
    (
        383,
        387,
        "M07",
        "Collective, conditional, cross-table, schema-evolution and seasonal batch faults",
        AUTH_NONE,
        "M05 engine; M04",
    ),
    (
        388,
        389,
        "M12",
        "Model ageing and retraining policies in the MLOps lifecycle",
        AUTH_NONE,
        "M12",
    ),
    (
        390,
        392,
        "M13",
        "Rule maintenance burden, human investigation time and explanation quality",
        AUTH_NONE,
        "M13",
    ),
    (
        393,
        395,
        "M06",
        "Quality, cost, memory, interpretability and cardinality trade-offs",
        AUTH_NONE,
        "M06",
    ),
    (
        396,
        397,
        "M10",
        "Complete hybrid ETL monitoring architecture validated across scenarios",
        AUTH_NONE,
        "M10; M11",
    ),
    (
        402,
        402,
        "M17",
        "Audit of skipped detectors, failed runs and denominators in every result summary",
        AUTH_NONE,
        "M17",
    ),
    (
        404,
        404,
        "M05",
        "Replay of scientifically relevant legacy archives (issue #82); archives stay immutable",
        AUTH_NONE,
        "M05; archive",
    ),
    (
        405,
        405,
        "M04",
        "Alternate protocols for the 94 injection-ineligible tables (issue #77)",
        AUTH_NONE,
        "M04; M07",
    ),
    (
        406,
        406,
        "M05",
        "Chronological coverage where a real time variable exists (issue #78)",
        AUTH_NONE,
        "M04",
    ),
    (
        407,
        408,
        "M05",
        "Fit-cap and tuning ablation and isolated timings (issues #80 and #81)",
        AUTH_NONE,
        "M05",
    ),
    (
        409,
        409,
        "M09",
        "Source overlap, label-rule sensitivity, ten seeds and formal inference (issue #83)",
        AUTH_NONE,
        "M05",
    ),
    (
        410,
        410,
        "M17",
        "Independent attestation, Linux lock and survivor review (issue #84)",
        AUTH_OWNER,
        "second machine",
    ),
    (
        413,
        414,
        "M09",
        "Severity-curve uncertainty, multiplicity and failure-to-score handling",
        AUTH_NONE,
        "M05",
    ),
    (423, 423, "M05", "Plumbing pilot on the real batch series (descriptive)", AUTH_NONE, "M05"),
    (
        424,
        425,
        "M05",
        "Batch variance pilot and relational_load unit (issue #131)",
        AUTH_NONE,
        "M04; M05",
    ),
    (
        428,
        428,
        "M09",
        "Natural-label realism check against injected batches",
        AUTH_NONE,
        "M04 anchors",
    ),
    (
        429,
        430,
        "M18",
        "Synchronise manuscript, slides and coverage with batch results; family-aware coverage",
        AUTH_NONE,
        "M05",
    ),
)


@dataclass(frozen=True)
class Row:
    task: str
    volume: str
    section: str
    text: str
    source: str
    checked: bool
    old_disposition: str
    status: str
    evidence_state: str
    evidence: str
    milestone: str
    issue: str
    revised_objective: str
    authorization: str
    depends: str
    carried_by: str = ""


def _paths(line: str) -> list[str]:
    return LINK.findall(line) + TICKS.findall(line)


CODE_ROOTS = (
    "src",
    "research",
    "experiments",
    "verification",
    "tests",
    "paper",
    "slides",
    "platform",
)


def _resolve(root: Path, ref: str) -> str | None:
    ref = ref.split("::")[0]
    for base in ("", VOLUME_DIR + "/"):
        if (root / (base + ref)).exists():
            return base + ref
    if "/" not in ref:  # bare module name: accept a unique match in the code roots
        hits = sorted(
            str(p.relative_to(root))
            for r in CODE_ROOTS
            if (root / r).is_dir()
            for p in (root / r).rglob(ref)
            if "node_modules" not in p.parts
        )
        if len(hits) == 1:
            return hits[0]
    return None


TASK_REF = re.compile(r"T(\d{3})(?:\s*[-\u2013]\s*T?(\d{3}))?")


def _named_tasks(text: str) -> set[int] | None:
    """Tasks named in the lead of an evidence paragraph; None when it covers the whole section."""
    lead = re.split(r"[:`(]", text, maxsplit=1)[0]
    if "checked tasks" in lead and not TASK_REF.search(lead):
        return None
    found: set[int] = set()
    for a, b in TASK_REF.findall(lead):
        found.update(range(int(a), int(b or a) + 1))
    return found or None


def _section_evidence(lines: list[str]) -> dict[str, list[tuple[set[int] | None, list[str]]]]:
    """Map section id -> (tasks named or None, cited paths) of its 'Evidence for' paragraphs."""
    out: dict[str, list[tuple[set[int] | None, list[str]]]] = {}
    section = ""
    for i, line in enumerate(lines):
        m = HEADING.match(line)
        if m:
            section = m.group(1)
        elif line.startswith("## "):
            section = line[3:].strip()
        if line.startswith("Evidence"):
            para = [line]
            for nxt in lines[i + 1 :]:
                if not nxt.strip() or nxt.startswith(("- ", "#")):
                    break
                para.append(nxt)
            out.setdefault(section, []).append((_named_tasks(para[0]), _paths(" ".join(para))))
    return out


def _revision(number: int) -> tuple[str, str, str, str] | None:
    for lo, hi, milestone, objective, auth, depends in REVISIONS:
        if lo <= number <= hi:
            return milestone, objective, auth, depends
    return None


def _verdicts(root: Path) -> dict[str, dict[str, str]]:
    """Task-by-task verdicts read against the implementation; a later review overrides."""
    found: dict[str, dict[str, str]] = {}
    for date in ("2026-12-11", "2026-12-24"):
        name = "R02" if date == "2026-12-11" else "R03"
        path = root / TRACE_DIR / f"{name}_VERDICTS_{date}.csv"
        if path.exists():
            with path.open() as handle:
                found |= {r["task"]: r | {"date": date} for r in csv.DictReader(handle)}
    return found


def _apply_verdict(row: Row, verdict: dict[str, str]) -> Row:
    status = verdict["status"]
    state = {
        "COMPLETED": f"verified-{verdict.get('date', '2026-12-11')}",
        "SUPERSEDED": "superseded-recorded",
        "LIMITATION": "limitation-recorded",
        "DEFERRED": "deferral-recorded",
    }.get(status, "absence-recorded")
    return replace(
        row,
        status=status,
        evidence_state=state,
        evidence=verdict["evidence"],
        carried_by=verdict.get("issue") or row.carried_by,
        revised_objective=verdict["note"] if status != "COMPLETED" else row.revised_objective,
    )


def build(root: Path) -> list[Row]:
    rows: dict[str, Row] = {}
    for path in sorted((root / VOLUME_DIR).glob("[0-9][0-9]-*.md")):
        volume = path.name[:2]
        lines = path.read_text().splitlines()
        evidence = _section_evidence(lines)
        section = ""
        for number, line in enumerate(lines, 1):
            h = HEADING.match(line)
            if h:
                section = h.group(1)
            elif line.startswith("## "):
                section = line[3:].strip()
            m = TASK.match(line)
            if not m:
                continue
            task, text = m.group(2), m.group(3).strip()
            tag = TAG.search(text)
            old = tag.group(2) if tag else ""
            checked = m.group(1) == "x"
            scoped = [
                p
                for named, paths in evidence.get(section, [])
                if named is None or int(task[1:]) in named
                for p in paths
            ]
            rows[task] = _row(
                root, volume, section, task, text, f"{path.name}:{number}", checked, old, scoped
            )
    verdicts = _verdicts(root)
    return [
        _apply_verdict(rows[t], verdicts[t]) if t in verdicts else rows[t] for t in sorted(rows)
    ]


def _row(root, volume, section, task, text, source, checked, old, cited) -> Row:
    number = int(task[1:])
    revision = _revision(number)
    cited = _paths(text) + cited
    resolved = [_resolve(root, c) for c in cited]
    found = sorted({r for r in resolved if r})
    if checked:
        state = (
            "no-evidence-pointer"
            if not cited
            else ("evidence-path-missing" if None in resolved else "section-evidence-exists")
        )
        status = "COMPLETED" if state == "section-evidence-exists" else "IMPLEMENTED_UNVERIFIED"
    else:
        state = "not-applicable-unticked"
        status = DISPOSITION_STATUS.get(old, "OWNER_DEPENDENT")
    milestone = revision[0] if revision and not checked else VOLUME_MILESTONE.get(volume, "M17")
    clean = re.sub(r"\s*_\(.*", "", text).strip()
    return Row(
        task=task,
        volume=volume,
        section=section,
        text=clean[:160],
        source=source,
        checked=checked,
        old_disposition=old,
        status=status,
        evidence_state=state,
        evidence=";".join(found),
        milestone=milestone,
        issue=TASK_ISSUE.get(task)
        or VOLUME_ISSUE.get(volume)
        or SECTION_ISSUE.get(section, "#103"),
        revised_objective=""
        if checked
        else (revision[1] if revision else "Owner decision pending; no revised objective recorded"),
        authorization="" if checked else (revision[2] if revision else AUTH_OWNER),
        depends="" if checked else (revision[3] if revision else "owner"),
    )


def write_csv(rows: list[Row], path: Path) -> None:
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=[f.name for f in fields(Row)], lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(asdict(r) for r in rows)


def summarise(rows: list[Row]) -> dict[str, dict[str, int]]:
    return {
        "status": dict(Counter(r.status for r in rows)),
        "evidence_state": dict(Counter(r.evidence_state for r in rows)),
        "old_disposition": dict(Counter(r.old_disposition or "none" for r in rows)),
        "milestone": dict(sorted(Counter(r.milestone for r in rows).items())),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--summary", type=Path)
    args = parser.parse_args(argv)
    rows = build(args.root)
    if args.csv:
        write_csv(rows, args.csv)
    summary = summarise(rows)
    if args.summary:
        args.summary.write_text(
            json.dumps({"tasks": len(rows), **summary}, indent=2, sort_keys=True) + "\n"
        )
    print(json.dumps({"tasks": len(rows), **summary}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
