"""The import-boundary ratchet (tools/boundaries.py)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools import boundaries as bd

CONFIG = {
    "domains": [
        {"name": "kernel", "patterns": ["^src/pkg/"]},
        {"name": "science", "patterns": ["^research/sci_"]},
        {"name": "platform", "patterns": ["^research/plat_"]},
    ],
    "allow": {"kernel": [], "science": ["kernel"], "platform": ["kernel"]},
    "baseline": [],
}


def entry(src: str, dst: str, reason: str = "flat layout", ticket: str = "#327") -> dict:
    return {"from": src, "to": dst, "reason": reason, "ticket": ticket}


def write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    write(tmp_path, "src/pkg/core.py", "x = 1\n")
    write(tmp_path, "research/sci_a.py", "from pkg import core\n")
    write(tmp_path, "research/plat_b.py", "import pkg.core\n")
    return tmp_path


def test_allowed_imports_pass_and_modules_are_assigned(tree):
    result = bd.check(tree, CONFIG)
    assert result.violations == [] and result.unassigned == [] and result.stale == []


def test_a_forbidden_cross_domain_import_is_reported_with_both_domains(tree):
    write(tree, "research/plat_b.py", "from research import sci_a\n")
    result = bd.check(tree, CONFIG)
    assert result.violations == [("research/plat_b.py", "research/sci_a.py", "platform", "science")]


def test_a_bare_sibling_import_inside_research_is_resolved(tree):
    write(tree, "research/plat_b.py", "import sci_a\n")
    assert bd.check(tree, CONFIG).violations[0][:2] == ("research/plat_b.py", "research/sci_a.py")


def test_a_baselined_violation_is_tolerated_and_a_new_one_is_not(tree):
    write(tree, "research/plat_b.py", "from research import sci_a\n")
    cfg = dict(CONFIG, baseline=[entry("research/plat_b.py", "research/sci_a.py")])
    assert bd.check(tree, cfg).violations == []
    write(tree, "research/plat_c.py", "from research import sci_a\n")
    assert [v[0] for v in bd.check(tree, cfg).violations] == ["research/plat_c.py"]


def test_a_baseline_entry_that_no_longer_occurs_is_stale(tree):
    cfg = dict(CONFIG, baseline=[entry("research/plat_b.py", "research/sci_a.py")])
    assert bd.check(tree, cfg).stale == [("research/plat_b.py", "research/sci_a.py")]


def test_a_module_matching_no_domain_is_unassigned(tree):
    write(tree, "research/orphan.py", "x = 1\n")
    assert bd.check(tree, CONFIG).unassigned == ["research/orphan.py"]


def test_a_module_matching_two_domains_is_rejected(tree):
    dup = {"name": "dup", "patterns": ["^research/sci_"]}
    cfg = dict(CONFIG, domains=[*CONFIG["domains"], dup])
    with pytest.raises(ValueError, match="research/sci_a.py"):
        bd.check(tree, cfg)


def test_test_modules_and_caches_are_ignored(tree):
    write(tree, "research/tests/test_x.py", "from research import sci_a\n")
    write(tree, "research/__pycache__/junk.py", "x = 1\n")
    assert bd.check(tree, CONFIG).unassigned == []


def test_the_committed_configuration_passes_on_the_repository():
    root = Path(__file__).resolve().parents[1]
    config = json.loads((root / "docs/architecture/boundaries.json").read_text())
    result = bd.check(root, config)
    assert (result.violations, result.unassigned, result.stale, result.unjustified) == (
        [],
        [],
        [],
        [],
    )


def test_replacing_one_baselined_violation_by_another_is_a_new_violation(tree):
    write(tree, "research/plat_b.py", "x = 1\n")
    write(tree, "research/plat_c.py", "from research import sci_a\n")
    cfg = dict(CONFIG, baseline=[entry("research/plat_b.py", "research/sci_a.py")])
    result = bd.check(tree, cfg)
    assert [v[0] for v in result.violations] == ["research/plat_c.py"]
    assert result.stale == [("research/plat_b.py", "research/sci_a.py")]


def test_a_baseline_entry_needs_a_reason_and_a_ticket(tree):
    write(tree, "research/plat_b.py", "from research import sci_a\n")
    bare = {"from": "research/plat_b.py", "to": "research/sci_a.py", "reason": "", "ticket": ""}
    result = bd.check(tree, dict(CONFIG, baseline=[bare]))
    assert result.violations == [] and result.unjustified == [
        ("research/plat_b.py", "research/sci_a.py")
    ]


def test_relative_imports_are_resolved(tree):
    write(tree, "research/plat_b.py", "from . import sci_a\n")
    assert bd.check(tree, CONFIG).violations[0][:2] == ("research/plat_b.py", "research/sci_a.py")
    write(tree, "research/plat_b.py", "from .sci_a import thing\n")
    assert bd.check(tree, CONFIG).violations[0][:2] == ("research/plat_b.py", "research/sci_a.py")


def test_an_import_of_a_package_resolves_to_its_init_module(tree):
    write(tree, "research/zpkg/__init__.py", "x = 1\n")
    cfg = dict(
        CONFIG, domains=[*CONFIG["domains"], {"name": "pk", "patterns": ["^research/zpkg/"]}]
    )
    cfg["allow"] = dict(CONFIG["allow"], pk=[])
    write(tree, "research/plat_b.py", "from research.zpkg import x\n")
    assert bd.check(tree, cfg).violations == [
        ("research/plat_b.py", "research/zpkg/__init__.py", "platform", "pk")
    ]


def test_a_sys_path_insertion_makes_a_bare_import_reach_another_folder(tree):
    write(tree, "platform/probe.py", "import sys\nsys.path.insert(0, 'research')\nimport sci_a\n")
    cfg = dict(CONFIG, domains=[*CONFIG["domains"], {"name": "probe", "patterns": ["^platform/"]}])
    cfg["allow"] = dict(CONFIG["allow"], probe=["kernel"])
    assert bd.check(tree, cfg).violations == [
        ("platform/probe.py", "research/sci_a.py", "probe", "science")
    ]
    write(tree, "platform/probe.py", "import sci_a\n")
    assert bd.check(tree, cfg).violations == []


def test_a_literal_dynamic_import_is_resolved_and_a_computed_one_is_reported(tree):
    write(
        tree, "research/plat_b.py", "import importlib\nimportlib.import_module('research.sci_a')\n"
    )
    assert bd.check(tree, CONFIG).violations[0][:2] == ("research/plat_b.py", "research/sci_a.py")
    write(
        tree, "research/plat_b.py", "import importlib\nname = 'x'\nimportlib.import_module(name)\n"
    )
    result = bd.check(tree, CONFIG)
    assert result.violations == [] and result.dynamic == ["research/plat_b.py: 1"]
