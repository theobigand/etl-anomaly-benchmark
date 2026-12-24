"""Behaviour of the task-level traceability matrix generator (tools/traceability_matrix.py)."""

from __future__ import annotations

import csv
import re
from pathlib import Path

import pytest

from tools import traceability_matrix as tm

VOL = """# Volume 04

## 10. Paired inference (P0; Thesis 02)

- [x] T126 Recompute comparisons.
- [x] T127 Compare paired differences.
- [ ] T131 Define a ROPE. _(2026-12-06: NA, see X.md)_
- [ ] T152 Add false alerts. _(2026-12-06: LIM, see X.md)_

Evidence for the checked tasks of this section: [analysis](EVID.md) and `research/real.py`.

## 11. Metrics (P1; Thesis 02)

- [x] T140 Ticked without any evidence paragraph.
- [ ] T141 Owner step. _(2026-12-06: OWN, see X.md)_
- [ ] T142 Locked. _(2026-12-06: LOCK, see X.md)_
- [ ] T143 Replaced. _(2026-12-06: SUP, see X.md)_
- [ ] T144 Needs review. _(2026-12-06: REV, see X.md)_
- [ ] T145 Optional. _(2026-12-06: OPT, see X.md)_
- [ ] T146 No disposition recorded.
"""


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    vol = tmp_path / "docs/thesis-remediation"
    vol.mkdir(parents=True)
    (vol / "04-statistical-validity.md").write_text(VOL)
    (vol / "EVID.md").write_text("evidence")
    (tmp_path / "research").mkdir()
    (tmp_path / "research/real.py").write_text("x = 1\n")
    return tmp_path


def by_id(repo: Path) -> dict[str, tm.Row]:
    return {r.task: r for r in tm.build(repo)}


def test_a_ticked_task_with_existing_section_evidence_is_completed(repo):
    row = by_id(repo)["T126"]
    assert (row.status, row.evidence_state) == ("COMPLETED", "section-evidence-exists")
    assert row.evidence == "docs/thesis-remediation/EVID.md;research/real.py"


def test_a_ticked_task_without_evidence_is_only_implemented_unverified(repo):
    row = by_id(repo)["T140"]
    assert (row.status, row.evidence_state) == ("IMPLEMENTED_UNVERIFIED", "no-evidence-pointer")


def test_a_ticked_task_citing_a_missing_path_is_implemented_unverified(repo):
    (repo / "research/real.py").unlink()
    row = by_id(repo)["T126"]
    assert (row.status, row.evidence_state) == ("IMPLEMENTED_UNVERIFIED", "evidence-path-missing")


def test_an_unticked_task_is_never_completed_and_old_dispositions_are_not_exemptions(repo):
    rows = by_id(repo)
    assert rows["T152"].status == "INCOMPLETE"  # LIM: scheduled, not exempt
    assert rows["T145"].status == "INCOMPLETE"  # OPT: adopted
    assert rows["T131"].status == "INCOMPLETE"  # NA reopened by the 2026-12-11 brief
    assert rows["T141"].status == rows["T144"].status == "OWNER_DEPENDENT"
    assert rows["T142"].status == "BLOCKED"
    assert rows["T143"].status == "SUPERSEDED"
    assert (
        rows["T146"].status == "OWNER_DEPENDENT"
    )  # no recorded disposition: never silently complete
    assert {r.old_disposition for r in rows.values() if r.task == "T146"} == {""}


def test_every_row_carries_a_milestone_and_an_issue(repo):
    for row in tm.build(repo):
        assert row.milestone.startswith("M") and row.issue.startswith("#")


def test_the_csv_round_trips_and_the_summary_counts_every_task(repo, tmp_path):
    rows = tm.build(repo)
    out = tmp_path / "m.csv"
    tm.write_csv(rows, out)
    back = list(csv.DictReader(out.open()))
    assert [r["task"] for r in back] == [r.task for r in rows] == sorted(r.task for r in rows)
    summary = tm.summarise(rows)
    assert sum(summary["status"].values()) == len(rows) == 11


def test_a_task_listed_in_two_volumes_is_kept_once_with_the_later_volume(tmp_path):
    vol = tmp_path / "docs/thesis-remediation"
    vol.mkdir(parents=True)
    (vol / "12-x.md").write_text(
        "## 22. Opt (P2)\n\n- [ ] T381 first. _(2026-12-06: OWN, see X.md)_\n"
    )
    (vol / "13-y.md").write_text(
        "## Promoted\n\n- [ ] T381 second. _(2026-12-06: OWN, see X.md)_\n"
    )
    rows = tm.build(tmp_path)
    assert [(r.task, r.volume) for r in rows] == [("T381", "13")]


def test_an_evidence_paragraph_that_names_tasks_covers_only_those_tasks(tmp_path):
    vol = tmp_path / "docs/thesis-remediation"
    vol.mkdir(parents=True)
    (vol / "05-thresholds.md").write_text(
        "## 12. Thresholds\n\n- [x] T159 a.\n- [x] T160 b.\n- [x] T200 c.\n\n"
        "Evidence for T159-T160: [note](N.md).\n"
    )
    (vol / "N.md").write_text("n")
    rows = {r.task: r for r in tm.build(tmp_path)}
    assert rows["T160"].status == "COMPLETED"
    assert rows["T200"].status == "IMPLEMENTED_UNVERIFIED"


def test_a_bare_module_name_resolves_when_it_is_unique(tmp_path):
    vol = tmp_path / "docs/thesis-remediation"
    vol.mkdir(parents=True)
    (vol / "04-x.md").write_text(
        "## 10. S\n\n- [x] T126 a.\n\n"
        "Evidence for the checked tasks of this section: `pipeline.py`.\n"
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src/pipeline.py").write_text("")
    assert tm.build(tmp_path)[0].evidence == "src/pipeline.py"


def test_the_csv_uses_unix_line_endings(repo, tmp_path):
    out = tmp_path / "m.csv"
    tm.write_csv(tm.build(repo), out)
    assert b"\r" not in out.read_bytes()


def test_a_dated_evidence_paragraph_without_task_names_covers_the_section(tmp_path):
    vol = tmp_path / "docs/thesis-remediation"
    vol.mkdir(parents=True)
    (vol / "01-x.md").write_text(
        "## 01. S\n\n- [x] T010 a.\n\nEvidence (2026-11-19): see [note](N.md).\n"
    )
    (vol / "N.md").write_text("n")
    assert tm.build(tmp_path)[0].status == "COMPLETED"


def test_a_task_that_names_an_existing_issue_is_tracked_there(tmp_path):
    vol = tmp_path / "docs/thesis-remediation"
    vol.mkdir(parents=True)
    (vol / "12-x.md").write_text(
        "## 23. Gates\n\n- [ ] T407 Coordinate with issue #80.\n- [ ] T411 Other.\n"
    )
    rows = {r.task: r for r in tm.build(tmp_path)}
    assert (rows["T407"].issue, rows["T411"].issue) == ("#80", "#103")


def test_a_verdict_overrides_the_status_and_evidence_of_a_ticked_task(tmp_path):
    vol = tmp_path / "docs/thesis-remediation"
    vol.mkdir(parents=True)
    (vol / "12-x.md").write_text("## 23. Gates\n\n- [x] T407 Done on paper.\n- [x] T411 Also.\n")
    trace = tmp_path / "docs/maintenance/traceability"
    trace.mkdir(parents=True)
    (trace / "R02_VERDICTS_2026-12-11.csv").write_text(
        "task,status,evidence,note,issue\n"
        "T407,INCOMPLETE,,the claim is absent,#315\n"
        "T411,COMPLETED,paper/a.tex:3,,\n"
    )
    rows = {r.task: r for r in tm.build(tmp_path)}
    assert (rows["T407"].status, rows["T407"].carried_by, rows["T407"].evidence_state) == (
        "INCOMPLETE",
        "#315",
        "absence-recorded",
    )
    assert (rows["T411"].status, rows["T411"].evidence) == ("COMPLETED", "paper/a.tex:3")


def test_each_recorded_verdict_is_backed_by_the_content_it_cites() -> None:
    root = Path(__file__).resolve().parents[1]
    table = root / "docs/maintenance/traceability/R03_VERDICTS_2026-12-24.csv"
    with table.open() as handle:
        verdicts = list(csv.DictReader(handle))
    assert len({v["task"] for v in verdicts}) == len(verdicts)
    for v in verdicts:
        assert v["status"] in {
            "COMPLETED",
            "SUPERSEDED",
            "LIMITATION",
            "OWNER_DEPENDENT",
            "DEFERRED",
        }, v["task"]
        if v["status"] == "COMPLETED":
            assert v["evidence"] and v["probe"], v["task"]
        else:
            assert v["note"], v["task"]
        if v["evidence"]:
            text = (root / v["evidence"]).read_text()
            assert re.search(v["probe"], text), (v["task"], v["evidence"], v["probe"])
