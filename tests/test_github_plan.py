"""Rendering and planning of the GitHub restructuring (tools/github_plan.py); no network."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools import github_plan as gp

ENTRY = {
    "key": "X-01",
    "milestone": "M05 Experimental Engine",
    "title": "[Engine] Something",
    "priority": "p1",
    "origin": "brief",
    "depends": "A-01, E-02",
    "objective": "Do it.",
    "scope": "Scope.",
    "non_goals": "None.",
    "acceptance": ["one", "two"],
    "evidence": "Tests.",
    "authorization": gp.SCI,
}
KEYMAP = {"A-01": 301, "E-02": 302}


def test_a_new_issue_body_has_every_required_section_and_resolved_dependencies():
    body = gp.render_new_body(ENTRY, KEYMAP)
    for heading in (
        "## Objective",
        "## Scope",
        "## Non-goals",
        "## Origin",
        "## Dependencies",
        "## Priority",
        "## Acceptance criteria",
        "## Definition of Done",
        "## Required evidence",
        "## Authorization status",
    ):
        assert heading in body
    assert "- [ ] one" in body and "- [ ] two" in body
    assert (
        "#301" in body
        and "#302" in body
        and "A-01" not in body.split("## Dependencies")[1].split("##")[0]
    )


def test_labels_follow_milestone_priority_and_authorization():
    labels = gp.labels_for(ENTRY)
    assert {
        "program:2026-12",
        "priority:p1",
        "scientific:approval-required",
        "area:experimental-engine",
    } <= set(labels)
    owner = dict(ENTRY, authorization=gp.OWN)
    assert "status:awaiting-owner" in gp.labels_for(owner)
    eng = dict(ENTRY, authorization=gp.ENG)
    assert "status:actionable" in gp.labels_for(eng)


def test_the_status_block_replaces_an_existing_one_and_keeps_the_old_text():
    block = gp.status_block(
        milestone="M09 X", counts={"COMPLETED": 2, "INCOMPLETE": 3}, note="Next."
    )
    first = gp.apply_status_block("Old body", block)
    second = gp.apply_status_block(
        first, gp.status_block(milestone="M05 Y", counts={}, note="Later.")
    )
    assert first.endswith("Old body") and "M09 X" in first
    assert (
        second.count("<!-- program-status -->") == 1 and "M05 Y" in second and "M09 X" not in second
    )
    assert second.endswith("Old body")


def test_the_committed_plan_is_complete_and_unique():
    root = Path(__file__).resolve().parents[1]
    plan = json.loads((root / "docs/maintenance/traceability/issue_plan_new.json").read_text())
    keys = [e["key"] for e in plan]
    assert len(keys) == len(set(keys))
    titles = [e["title"] for e in plan]
    assert len(titles) == len(set(titles))
    milestones = {e["milestone"] for e in plan}
    assert len(milestones) == 18
    for e in plan:
        assert e["acceptance"] and e["priority"] in {"p0", "p1", "p2"}
        for dep in e["depends"].replace(" ", "").split(","):
            assert dep == "-" or dep in keys, (e["key"], dep)


def test_every_existing_issue_mapping_names_a_known_milestone():
    root = Path(__file__).resolve().parents[1]
    plan = json.loads((root / "docs/maintenance/traceability/issue_plan_new.json").read_text())
    known = {e["milestone"] for e in plan}
    existing = json.loads(
        (root / "docs/maintenance/traceability/issue_plan_existing.json").read_text()
    )
    assert {m["milestone"] for m in existing["issues"].values()} <= known
    assert existing["reopen"] and {str(n) for n in existing["reopen"]} <= set(existing["issues"])


@pytest.mark.parametrize("n,expected", [(77, "M04"), (260, "M16"), (131, "M05")])
def test_known_issues_land_in_the_expected_milestone(n, expected):
    root = Path(__file__).resolve().parents[1]
    existing = json.loads(
        (root / "docs/maintenance/traceability/issue_plan_existing.json").read_text()
    )
    assert existing["issues"][str(n)]["milestone"].startswith(expected)


def test_task_identifiers_are_compressed_into_ranges():
    assert (
        gp.compress(["T126", "T127", "T128", "T131", "T133", "T134"])
        == "T126-T128, T131, T133-T134"
    )
    assert gp.compress([]) == ""


def test_the_status_block_lists_tasks_links_priority_and_precedence_over_the_old_block():
    block = gp.status_block("M05 X", {"INCOMPLETE": 2}, "Note.", "T258-T263", "#330, #331", "p1")
    assert "T258-T263" in block and "#330, #331" in block and "Priority: P1" in block
    assert "this block takes precedence" in block and "2 incomplete" in block


def test_every_link_of_an_existing_issue_names_a_planned_key():
    root = Path(__file__).resolve().parents[1]
    keys = {
        e["key"]
        for e in json.loads(
            (root / "docs/maintenance/traceability/issue_plan_new.json").read_text()
        )
    }
    existing = json.loads(
        (root / "docs/maintenance/traceability/issue_plan_existing.json").read_text()
    )
    for number, item in existing["issues"].items():
        assert set(item.get("links", [])) <= keys, number


def test_label_changes_drop_stale_labels_but_keep_the_chosen_status():
    have = {"roadmap:D-future", "status:awaiting-owner", "status:if-time", "area:datasets"}
    assert gp.label_changes(have, "status:actionable") == (
        ["program:2026-12", "status:actionable"],
        ["roadmap:D-future", "status:awaiting-owner", "status:if-time"],
    )
    assert gp.label_changes(have, "status:awaiting-owner") == (
        ["program:2026-12"],
        ["roadmap:D-future", "status:if-time"],
    )


def test_sync_boxes_ticks_verified_tasks_and_unticks_incomplete_ones_with_a_note():
    rows = {
        "T001": {"status": "COMPLETED", "issue": "#9", "carried_by": ""},
        "T002": {"status": "INCOMPLETE", "issue": "#9", "carried_by": "#315"},
        "T003": {"status": "SUPERSEDED", "issue": "#9", "carried_by": ""},
    }
    body = "intro\n- [ ] T001 a\n- [x] T002 b\n- [x] T003 c\n- [x] T004 unknown\n- [x] plain"
    new, changes = gp.sync_boxes(body, rows)
    lines = new.split("\n")
    assert lines[1].startswith("- [x] T001 a") and "verified" in lines[1]
    assert lines[2].startswith("- [ ] T002 b") and "carried by #315" in lines[2]
    assert lines[3:] == ["- [x] T003 c", "- [x] T004 unknown", "- [x] plain"]
    assert changes == [("T001", "ticked"), ("T002", "unticked")]
    assert gp.sync_boxes(new, rows)[1] == []
