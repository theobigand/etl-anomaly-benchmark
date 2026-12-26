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


def unsupported(edges, root=ROOT):
    """Edges whose supporting file is missing or does not contain what the edge claims."""
    bad = []
    for edge in edges:
        path = root / edge["support"]["path"]
        if not path.is_file() or edge["support"]["contains"] not in path.read_text():
            bad.append((edge["from"], edge["to"]))
    return bad


def test_every_drawn_edge_has_code_support_between_drawn_nodes():
    assert unsupported(REGISTER["edges"]) == []


def test_every_edge_endpoint_is_a_declared_node_of_registered_technologies():
    nodes = REGISTER["nodes"]
    names = {t["name"] for t in TECHNOLOGIES}
    assert {end for e in REGISTER["edges"] for end in (e["from"], e["to"])} <= set(nodes)
    assert {name for node in nodes.values() for name in node["technologies"]} <= names
    assert all((ROOT / path).exists() for node in nodes.values() for path in node["code"])


def test_a_seeded_edge_without_support_is_reported():
    seeded = {"from": "airflow", "to": "spark", "label": "schedules"}
    seeded["support"] = {"path": "platform/dags/elt_pipeline.py", "contains": "spark_elt"}
    assert unsupported([seeded]) == [("airflow", "spark")]


def test_every_named_path_exists():
    named = [p for t in TECHNOLOGIES for p in t["consumers"] + t["evidence"]]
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
    names = {re.split(r"[<>=!~\[; ]", d)[0].lower() for d in declared}
    registered = {p for t in TECHNOLOGIES for p in t["packages"]}
    assert names - registered == set()


ADOPTIONS = {
    "integrated",
    "validated on synthetic scenarios",
    "demonstrated only",
    "restricted",
    "optional",
    "not adopted",
    "removed",
}
DETAILS = (
    "why",
    "inputs",
    "outputs",
    "used_by",
    "verified",
    "resources",
    "limits",
    "without",
    "inspect",
)


@pytest.mark.parametrize("entry", TECHNOLOGIES, ids=lambda t: t["name"])
def test_each_entry_says_how_it_is_used_and_where_to_look(entry):
    assert entry["adoption"] in ADOPTIONS
    assert all(entry[key].strip() for key in DETAILS)
    assert (entry["adoption"] in {"not adopted", "removed"}) == (not entry["consumers"])


def test_the_generated_references_are_current():
    sys.path.insert(0, str(ROOT / "tools"))
    import generate_reference

    assert generate_reference.main(["--check"]) == 0


def test_a_hand_edited_corpus_count_is_rewritten():
    sys.path.insert(0, str(ROOT / "tools"))
    import generate_reference

    current = (ROOT / "README.md").read_text()
    edited = current.replace("registered dataset records", "registered records")
    assert edited != current and generate_reference.corpus_state(edited) == current
