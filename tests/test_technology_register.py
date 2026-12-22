"""The technology register keeps architecture claims true to the code (#464)."""

import json
import re
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REGISTER = json.loads((ROOT / "docs/architecture/technology_register.json").read_text())
TECHNOLOGIES = REGISTER["technologies"]
sys.path.insert(0, str(ROOT / "research"))
import site_export as se  # noqa: E402


def unsupported(edges, root=ROOT):
    """Edges whose supporting file is missing or does not contain what the edge claims."""
    bad = []
    for edge in edges:
        path = root / edge["support"]["path"]
        if not path.is_file() or edge["support"]["contains"] not in path.read_text():
            bad.append((edge["from"], edge["to"]))
    return bad


def test_every_drawn_edge_has_code_support_between_drawn_nodes():
    nodes = {n["id"] for plane in se.ARCHITECTURE_PLANES for n in plane["nodes"]}
    assert unsupported(REGISTER["edges"]) == []
    assert all(e["from"] in nodes and e["to"] in nodes for e in REGISTER["edges"])


def test_a_seeded_edge_without_support_is_reported():
    seeded = {"from": "airflow", "to": "spark", "label": "schedules"}
    seeded["support"] = {"path": "platform/dags/elt_pipeline.py", "contains": "spark_elt"}
    assert unsupported([seeded]) == [("airflow", "spark")]


def test_every_named_path_exists():
    named = [p for t in TECHNOLOGIES for p in t["consumers"] + t["evidence"]]
    named += [n["path"] for plane in se.ARCHITECTURE_PLANES for n in plane["nodes"]]
    assert [p for p in named if not (ROOT / p).exists()] == []


@pytest.mark.parametrize("entry", TECHNOLOGIES, ids=lambda t: t["name"])
def test_each_entry_is_complete_for_its_status(entry):
    assert entry["status"] in {"used", "demonstrated", "installed", "candidate", "removed"}
    if entry["status"] in {"used", "demonstrated"}:
        assert entry["consumers"] and entry["evidence"]
    else:
        assert not entry["consumers"]


def test_every_declared_dependency_and_container_package_is_registered():
    document = tomllib.loads((ROOT / "pyproject.toml").read_text())
    project = document["project"]
    declared = list(project["dependencies"])
    groups = [*project["optional-dependencies"].values(), *document["dependency-groups"].values()]
    for extra in groups:
        declared += extra
    compose = (ROOT / "platform/compose.yaml").read_text()
    for packages in re.findall(r'PACKAGES: "([^"]*)"', compose):
        declared += packages.split()
    site = json.loads((ROOT / "site/package.json").read_text())
    declared += list(site["dependencies"])
    names = {re.split(r"[<>=!~\[; ]", d)[0].lower() for d in declared}
    registered = {p for t in TECHNOLOGIES for p in t["packages"]}
    assert names - registered == set()


def test_the_explorer_list_is_generated_from_the_register():
    shown = [t["name"] for t in TECHNOLOGIES if "explorer_layer" in t]
    assert [s["name"] for s in se.TECHNOLOGY_STACK] == shown
    assert [
        {k: e[k] for k in ("from", "to", "label")} for e in REGISTER["edges"]
    ] == se.ARCHITECTURE_EDGES
