"""Issue-level inventory built from a read-only snapshot (tools/issue_inventory.py)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from tools import issue_inventory as ii


def snap(root: Path, number: int, state: str, body: str, milestone: str | None = "Old") -> None:
    issues = root / "issues"
    issues.mkdir(parents=True, exist_ok=True)
    doc = {
        "number": number,
        "title": f"t{number}",
        "state": state,
        "body": body,
        "milestone": {"title": milestone} if milestone else None,
    }
    (issues / f"{number}.json").write_text(json.dumps(doc))
    (issues / f"{number}.comments.json").write_text("[]")


@pytest.fixture
def root(tmp_path: Path) -> Path:
    snap(tmp_path, 3, "closed", "- [ ] a\n- [ ] b\n")
    snap(tmp_path, 70, "closed", "- [x] a\n- [x] b\n")
    snap(tmp_path, 71, "closed", "- [x] a\n- [ ] b\n")
    snap(tmp_path, 72, "closed", "no boxes here")
    snap(tmp_path, 77, "open", "- [x] a\n- [ ] b\n")
    return tmp_path


def rows(root: Path) -> dict[int, ii.Row]:
    plan = {"issues": {"77": {"milestone": "M04 Dataset Engineering"}}, "reopen": []}
    return {r.number: r for r in ii.build(root, plan)}


def test_every_snapshot_issue_has_a_row_with_box_counts(root):
    r = rows(root)
    assert sorted(r) == [3, 70, 71, 72, 77]
    assert (r[71].ticked, r[71].unticked) == (1, 1)


def test_classes_separate_ticked_unticked_and_boxless_closed_issues(root):
    r = rows(root)
    assert r[70].klass == "closed-all-criteria-ticked"
    assert r[72].klass == "closed-no-checkboxes"
    assert r[3].klass == "closed-unticked-legacy-reconciled-2026-12-06"
    assert r[71].klass == "closed-partly-ticked-needs-criterion-review"
    assert r[77].klass == "open-moved"


def test_the_new_milestone_comes_from_the_plan_else_stays(root):
    r = rows(root)
    assert r[77].new_milestone == "M04 Dataset Engineering"
    assert r[70].new_milestone == "Old"


def test_a_reopened_issue_is_classified_as_reopened(root):
    plan = {"issues": {"71": {"milestone": "M18 X"}}, "reopen": [71]}
    assert {r.number: r for r in ii.build(root, plan)}[71].klass == "closed-reopened"


def test_the_csv_is_written_with_unix_line_endings(root, tmp_path):
    out = tmp_path / "inv.csv"
    ii.write_csv(ii.build(root, {"issues": {}, "reopen": []}), out)
    assert b"\r" not in out.read_bytes()
    assert [r["number"] for r in csv.DictReader(out.open())] == ["3", "70", "71", "72", "77"]
