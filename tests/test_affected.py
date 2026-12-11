import json
from pathlib import Path

from tools import affected

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "docs/architecture/boundaries.json").read_text())


def test_dependents_add_every_domain_that_may_import_a_changed_one():
    result = affected.dependents(CONFIG, {"observability"})
    assert {"observability", "industrial", "aiops", "engine", "publication"} <= result
    assert "kernel" not in result and "datasets" not in result
    assert affected.dependents(CONFIG, set()) == set()


def test_a_change_to_shared_configuration_or_tooling_selects_everything():
    for path in ("pyproject.toml", "config/defaults.toml", "tools/scratch.py", "Makefile"):
        assert affected.select(ROOT, CONFIG, [path])[0] is True


def test_an_unassigned_python_file_selects_everything():
    assert affected.select(ROOT, CONFIG, ["scripts_nobody_owns/x.py"])[0] is True


def test_a_leaf_domain_change_selects_its_own_and_higher_tests_only():
    everything, tests, domains = affected.select(ROOT, CONFIG, ["verification/mutation_run.py"])
    assert not everything and domains == {"verification", "publication"}
    assert "tests/verifier/test_mutation_run.py" in tests
    assert "research/tests/test_pilot_runner.py" not in tests


def test_a_changed_test_file_is_always_selected():
    changed = ["tests/test_boundaries.py"]
    everything, tests, domains = affected.select(ROOT, CONFIG, changed)
    assert not everything and domains == set() and "tests/test_boundaries.py" in tests


def test_imported_domains_resolve_dotted_and_bare_imports(tmp_path):
    names = {"pilot_runner": {"engine"}, "verification.mutation_run": {"verification"}}
    path = tmp_path / "test_x.py"
    path.write_text("import pilot_runner as pr\nfrom verification import mutation_run\n")
    assert affected.imported_domains(path, names) == {"engine", "verification"}
    path.write_text("import pilot_runner\n")
    assert affected.imported_domains(path, names) == {"engine"}
    path.write_text("from verification.mutation_run import run\nimport os\n")
    assert affected.imported_domains(path, names) == {"verification"}


def test_a_dynamic_import_by_string_literal_is_resolved(tmp_path):
    names = {"verification.mutation_run": {"verification"}}
    path = tmp_path / "test_y.py"
    path.write_text(
        'import importlib\napi = importlib.import_module("verification.mutation_run")\n'
    )
    assert affected.imported_domains(path, names) == {"verification"}
