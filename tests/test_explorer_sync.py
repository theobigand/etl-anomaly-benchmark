"""The coverage map between the repository and the local Thesis Explorer."""

from __future__ import annotations

from tools import explorer_sync as sync

AREAS = {"": ["a"], "docs/": ["b"], "docs/roadmap/": ["c"]}


def test_longest_prefix_wins_and_root_covers_root_files_only() -> None:
    assert sync.area_of("docs/roadmap/x.md", AREAS) == "docs/roadmap/"
    assert sync.area_of("docs/x.md", AREAS) == "docs/"
    assert sync.area_of("Makefile", AREAS) == ""
    assert sync.area_of("newdir/x.py", AREAS) is None


def test_reports_uncovered_files_dead_areas_and_unknown_pages() -> None:
    problems = sync.check(["newdir/x.py", "docs/a.md", "README.md"], AREAS, {"a", "b"})
    assert problems == [
        "not covered by the Explorer: newdir/x.py",
        "area has no tracked file: 'docs/roadmap/'",
        "area 'docs/roadmap/': unknown page c",
    ]
