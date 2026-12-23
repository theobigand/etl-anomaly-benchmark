"""The FAST shards cover every test file once, and a partial set of results is never merged."""

import json
import subprocess
import sys
import tomllib
from pathlib import Path
from xml.etree import ElementTree

import pytest

from verification import fast_shards as shards

ROOT = Path(__file__).resolve().parents[2]
WEIGHTS = {"tests/test_a.py": 9, "tests/test_b.py": 5, "research/tests/test_c.py": 4}
FILES = [
    "research/tests/test_c.py",
    "slides/tests/deep/e_test.py",
    "tests/test_a.py",
    "tests/test_b.py",
    "tests/test_d.py",
]
PLAN = [
    ["slides/tests/deep/e_test.py", "tests/test_a.py"],
    ["research/tests/test_c.py", "tests/test_b.py", "tests/test_d.py"],
]


@pytest.fixture
def repo(tmp_path):
    for name in [*FILES, "tests/helper.py", "other/test_z.py"]:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("")
    (tmp_path / "verification").mkdir()
    (tmp_path / shards.WEIGHTS).write_text(json.dumps(WEIGHTS))
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    subprocess.run(
        ["git", *identity, "commit", "-q", "--allow-empty", "-m", "c"], cwd=tmp_path, check=True
    )
    return tmp_path


def _finish(repo, index, status=0, artifacts=("junit.xml", "coverage.data"), count=2):
    results = repo / "results"
    shards.record(results, index, count, status, repo)
    for name in artifacts:
        text = '<testsuites><testsuite tests="3" failures="0"/></testsuites>'
        (results / f"fast-shard-{index}" / name).write_text(text)
    return results


def _edit(results, shard, **changes):
    path = results / f"fast-shard-{shard}" / "manifest.json"
    path.write_text(json.dumps(json.loads(path.read_text()) | changes))


def test_files_are_the_test_named_files_below_the_configured_test_roots(repo):
    assert shards.test_files(repo) == FILES
    with (ROOT / "pyproject.toml").open("rb") as handle:
        configured = tomllib.load(handle)["tool"]["pytest"]["ini_options"]["testpaths"]
    assert list(shards.TEST_ROOTS) == configured


def test_the_plan_is_balanced_longest_first_and_each_shard_is_sorted_by_name():
    assert shards.plan(FILES, WEIGHTS, 2) == PLAN
    assert shards.plan(FILES, WEIGHTS, 1) == [FILES]
    assert shards.plan(["tests/test_a.py"], {}, 2) == [["tests/test_a.py"], []]


@pytest.mark.parametrize("count", [0, -1])
def test_a_plan_needs_at_least_one_shard(count):
    with pytest.raises(ValueError, match="^shard count must be a positive integer$"):
        shards.plan(FILES, WEIGHTS, count)


@pytest.mark.parametrize("count", [1, 2, 4, 7])
def test_every_repository_test_file_is_in_exactly_one_shard(count):
    planned = [name for shard in shards.planned(ROOT, count) for name in shard]
    assert sorted(planned) == shards.test_files(ROOT) and len(planned) == len(set(planned))


def test_the_committed_weights_name_existing_test_files():
    weights = json.loads((ROOT / shards.WEIGHTS).read_text())
    assert set(weights) <= set(shards.test_files(ROOT))
    assert all(type(value) is int and value > 0 for value in weights.values())


def test_a_shard_records_what_it_ran_and_how_it_ended(repo):
    shards.record(repo / "out" / "deeper", 1, 2, 3, repo)
    written = (repo / "out/deeper/fast-shard-1/manifest.json").read_text()
    assert written == json.dumps(json.loads(written), indent=2) + "\n"
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True
    )
    assert shards.revision(repo) == head.stdout.strip()
    assert json.loads(written) == {
        "revision": shards.revision(repo),
        "index": 1,
        "count": 2,
        "files": PLAN[1],
        "exit_status": 3,
    }
    shards.record(repo / "out" / "deeper", 1, 2, 0, repo)  # a rerun replaces the record
    assert '"exit_status": 0' in (repo / "out/deeper/fast-shard-1/manifest.json").read_text()


def test_a_complete_passing_set_has_no_problem(repo):
    results = _finish(repo, 0)
    _finish(repo, 1)
    assert shards.check(results, 2, repo) == []


def test_a_shard_that_never_reported_is_refused(repo):
    results = _finish(repo, 0)
    assert shards.check(results, 2, repo) == ["shard 1: no readable manifest (FileNotFoundError)"]
    (results / "fast-shard-1").mkdir()
    (results / "fast-shard-1" / "manifest.json").write_text("{")
    assert shards.check(results, 2, repo) == ["shard 1: no readable manifest (JSONDecodeError)"]


def test_every_missing_shard_is_named_not_only_the_first(repo):
    assert shards.check(repo / "results", 2, repo) == [
        "shard 0: no readable manifest (FileNotFoundError)",
        "shard 1: no readable manifest (FileNotFoundError)",
    ]


@pytest.mark.parametrize("status", [1, 2, 5, None])
def test_a_shard_whose_tests_did_not_pass_is_refused(repo, status):
    results = _finish(repo, 0)
    _finish(repo, 1)
    _edit(results, 1, exit_status=status)
    assert shards.check(results, 2, repo) == [f"shard 1: tests did not pass (exit {status})"]


@pytest.mark.parametrize(
    "key,value",
    [("revision", "0" * 40), ("index", 0), ("count", 3), ("files", PLAN[1][1:])],
)
def test_a_result_of_another_commit_or_plan_is_refused(repo, key, value):
    results = _finish(repo, 0)
    _finish(repo, 1)
    _edit(results, 1, **{key: value})
    assert shards.check(results, 2, repo) == [f"shard 1: {key} does not match this commit and plan"]


@pytest.mark.parametrize("missing", ["junit.xml", "coverage.data"])
def test_a_shard_without_its_report_or_coverage_is_refused(repo, missing):
    results = _finish(repo, 0)
    _finish(repo, 1)
    (results / "fast-shard-0" / missing).unlink()
    assert shards.check(results, 2, repo) == [f"shard 0: {missing} is missing"]


def test_a_new_test_file_invalidates_results_that_did_not_run_it(repo):
    results = _finish(repo, 0)
    _finish(repo, 1)
    (repo / "tests" / "test_new.py").write_text("")
    assert any("files does not match" in line for line in shards.check(results, 2, repo))


def test_the_junit_reports_are_joined_whatever_their_root(tmp_path):
    for index, text in enumerate(
        [
            '<testsuites><testsuite name="a" tests="3"/>'
            '<testsuite name="b" tests="1"/></testsuites>',
            '<testsuite name="c" tests="2"/>',
            '<testsuite name="d"/>',
        ]
    ):
        (tmp_path / f"fast-shard-{index}").mkdir()
        (tmp_path / f"fast-shard-{index}" / "junit.xml").write_text(text)
    output = tmp_path / "out" / "deeper" / "pytest.xml"
    assert shards.merge_junit(tmp_path, 3, output) == 6
    assert output.read_text().startswith("<?xml version='1.0' encoding='utf-8'?>")
    joined = ElementTree.parse(output).getroot()
    assert joined.tag == "testsuites"
    assert [suite.get("name") for suite in joined] == ["a", "b", "c", "d"]
    assert shards.merge_junit(tmp_path, 1, output) == 4  # an existing directory is reused


def test_the_command_line_lists_records_and_checks(repo, capsys):
    for index in (0, 1):
        assert shards.main(["ignored", "--index", str(index), "--count", "2"], repo) == 0
        options = [f"--ignore={name}" for name in PLAN[1 - index]]
        assert capsys.readouterr().out == " ".join(options) + "\n"
    results = repo / "results"
    merged = repo / "pytest.xml"
    check = ["check", "--directory", str(results), "--count", "2", "--junit", str(merged)]
    _finish(repo, 0)
    record = ["record", "--index", "1", "--count", "2", "--directory", str(results)]
    assert shards.main([*record, "--status", "1"], repo) == 0
    manifest = json.loads((results / "fast-shard-1" / "manifest.json").read_text())
    assert manifest["exit_status"] == 1
    assert shards.main(check, repo) == 1 and not merged.exists()
    assert capsys.readouterr().out == (
        "INCOMPLETE: no coverage or evidence is produced from a partial run\n"
        "shard 1: tests did not pass (exit 1)\n"
        "shard 1: junit.xml is missing\n"
        "shard 1: coverage.data is missing\n"
    )
    _finish(repo, 1)
    assert shards.main(check, repo) == 0 and merged.is_file()
    assert capsys.readouterr().out == "all 2 shards passed on this commit: 6 tests\n"


@pytest.mark.parametrize("index", ["-1", "2"])
@pytest.mark.parametrize("command", ["ignored", "record"])
def test_an_index_outside_the_plan_is_an_error(repo, command, index, capsys):
    extra = ["--status", "0", "--directory", str(repo)] if command == "record" else []
    with pytest.raises(SystemExit):
        shards.main([command, "--index", index, "--count", "2", *extra], repo)
    assert capsys.readouterr().err.endswith("error: index must lie in [0, count)\n")


@pytest.mark.parametrize(
    "arguments",
    [
        [],
        ["ignored", "--count", "2"],
        ["ignored", "--index", "0"],
        ["record", "--index", "0", "--count", "2", "--directory", "d"],
        ["record", "--count", "2", "--status", "0", "--directory", "d"],
        ["record", "--index", "0", "--count", "2", "--status", "0"],
        ["check", "--count", "2", "--junit", "j"],
        ["check", "--count", "2", "--directory", "d"],
    ],
)
def test_the_command_line_requires_its_arguments(repo, arguments, capsys):
    with pytest.raises(SystemExit) as stopped:
        shards.main(arguments, repo)
    assert stopped.value.code == 2
    assert "required" in capsys.readouterr().err


def test_the_module_runs_as_a_command_from_the_repository_root():
    command = ["-m", "verification.fast_shards", "ignored", "--index", "0", "--count", "4"]
    done = subprocess.run(
        [sys.executable, *command], cwd=ROOT, capture_output=True, text=True, check=True
    )
    assert done.stdout.split() == shards.ignored(ROOT, 0, 4)


def test_the_help_states_what_the_check_accepts(repo, capsys):
    with pytest.raises(SystemExit):
        shards.main(["--help"], repo)
    assert "Split the FAST test run into shards" in capsys.readouterr().out


def test_a_shard_collects_like_the_unsharded_run_including_collect_ignore(repo):
    for name in FILES:
        (repo / name).write_text("def test_it():\n    pass\n")
    (repo / "research/tests/test_c.py").write_text("import a_package_that_is_not_installed\n")
    (repo / "research/tests/conftest.py").write_text('collect_ignore = ["test_c.py"]\n')
    (repo / "pyproject.toml").write_text(
        '[tool.pytest.ini_options]\ntestpaths = ["tests", "research/tests", "slides/tests"]\n'
        'addopts = "--import-mode=importlib"\n'
    )

    def collected(options):
        command = ["-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", *options]
        done = subprocess.run(
            [sys.executable, *command], cwd=repo, capture_output=True, text=True, check=True
        )
        return [line for line in done.stdout.splitlines() if "::" in line]

    parts = [collected(shards.ignored(repo, index, 2)) for index in range(2)]
    assert sorted(parts[0] + parts[1]) == sorted(collected([])) and all(parts)


def test_results_left_over_from_another_shard_count_are_refused(repo):
    results = _finish(repo, 0)
    _finish(repo, 1)
    for extra in ("fast-shard-5", "fast-shard-4"):
        (results / extra).mkdir()
    assert shards.check(results, 2, repo) == [
        "fast-shard-4: is not a shard of this plan",
        "fast-shard-5: is not a shard of this plan",
    ]
