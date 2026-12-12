import json
import subprocess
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


def test_a_changed_data_file_selects_the_tests_that_name_it(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "research").mkdir()
    (tmp_path / "research" / "mod.py").write_text("X = 1\n")
    (tmp_path / "tests" / "test_reads.py").write_text('import mod\nP = "docs/x/alpha.json"\n')
    (tmp_path / "tests" / "test_other.py").write_text("import mod\n")
    config = {"domains": [{"name": "d", "patterns": ["^research/"]}], "allow": {"d": []}}
    everything, tests, domains = affected.select(tmp_path, config, ["docs/x/alpha.json"])
    assert not everything and domains == set()
    assert tests == ["tests/test_reads.py"]
    _, tests, _ = affected.select(tmp_path, config, ["docs/y/beta.json"])
    assert tests == []


def test_a_changed_data_file_read_by_a_source_module_marks_that_domain(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "research").mkdir()
    (tmp_path / "research" / "mod.py").write_text('PATH = "docs/x/alpha.json"\n')
    (tmp_path / "tests" / "test_mod.py").write_text("import mod\n")
    config = {"domains": [{"name": "d", "patterns": ["^research/"]}], "allow": {"d": []}}
    _, tests, domains = affected.select(tmp_path, config, ["docs/x/alpha.json"])
    assert domains == {"d"} and tests == ["tests/test_mod.py"]


def test_changed_files_are_read_between_two_revisions(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", "/dev/null")

    def git(*args):
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=tmp_path, check=True, capture_output=True,
        )  # fmt: skip

    git("init", "-q")
    (tmp_path / "a.txt").write_text("1")
    git("add", "a.txt")
    git("commit", "-q", "-m", "first")
    (tmp_path / "b.txt").write_text("2")
    git("add", "b.txt")
    git("commit", "-q", "-m", "second")
    (tmp_path / "c.txt").write_text("3")
    git("add", "c.txt")
    git("commit", "-q", "-m", "third")
    assert affected.changed_files(tmp_path, "HEAD~2", "HEAD~1") == ["b.txt"]
    assert affected.changed_files(tmp_path, "HEAD~2", "HEAD") == ["b.txt", "c.txt"]
