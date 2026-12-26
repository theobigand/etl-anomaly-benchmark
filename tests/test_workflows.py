"""The CI definitions keep the failure semantics the release gate relies on."""

import re
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"


def _text(name):
    return (WORKFLOWS / name).read_text()


def test_normal_ci_runs_fast_and_faults_on_every_push_and_pull_request():
    text = _text("ci.yml")
    assert "pull_request:" in text and "branches: [main]" in text
    assert "make verify-shard " in text and "make verify-fast-merge" in text
    assert "make verify-faults" in text


def test_no_workflow_hides_a_failure():
    for path in WORKFLOWS.glob("*.yml"):
        text = path.read_text()
        assert "continue-on-error" not in text, path.name
        assert "|| true" not in text, path.name


def test_workflows_request_read_only_permissions():
    for path in WORKFLOWS.glob("*.yml"):
        text = path.read_text()
        assert "permissions:\n  contents: read" in text, path.name


def test_verifier_coverage_is_enforced_and_reported_apart_from_fast():
    assert "make verify-tools" in _text("ci.yml")
    makefile = (WORKFLOWS.parents[1] / "Makefile").read_text()
    # One pytest run measures both scopes; the verifier scope is exported apart from the FAST
    # coverage.json. verify-tools gates on that export, and measures it itself only without one.
    assert "--cov=verification" in makefile
    assert "--include='verification/*' -o experiments/results/verifier_coverage.json" in makefile
    assert "--include='src/etl_benchmark/*,experiments/*' -o coverage.json" in makefile
    tools = makefile[makefile.index("verify-tools:\n") : makefile.index("verify-reproduce:")]
    # the 100 percent gate lives here, on the exported JSON and not on the shared .coverage file
    assert "--cov-fail-under=100" in tools
    assert "missing_lines']==0 and t['missing_branches']==0" in tools
    assert "coverage report" not in tools
    # the fresh-checkout path used by the release workflow still measures by itself
    assert "if [ ! -f experiments/results/verifier_coverage.json ]" in tools


def test_the_deep_job_exports_its_surviving_mutants_for_inspection():
    from verification import bundles

    assert "mutants/results.txt" in bundles.KINDS["deep"]
    makefile = (WORKFLOWS.parents[1] / "Makefile").read_text()
    target = makefile[makefile.index("verify-deep:") : makefile.index("verify-faults:")]
    assert "python -m verification.mutation_run > mutants/controller-result.json" in target
    assert "python -P -m mutmut results --all true > mutants/results.txt" in target
    assert "--results mutants/results.txt --run mutants/controller-result.json" in target
    assert "rm -f $(EVIDENCE)/deep.json mutants/controller-result.json" in target
    assert "mutants/mutmut-cicd-stats.json" not in next(
        row for row in target.splitlines() if row.startswith("\t@rm -f")
    )


def test_the_install_script_refuses_anything_but_hash_pinned_wheels():
    script = WORKFLOWS.parents[1] / "verification" / "runner" / "install_locked.sh"
    body = script.read_text()
    assert "--require-hashes" in body and "--no-deps" in body and "--only-binary=:all:" in body
    assert "linux-x86_64-py311.lock.txt" in body
    assert ".[dev]" not in body and "install -e" not in body


def test_the_deep_target_runs_mutmut_with_single_threaded_math_libraries():
    # On Linux, forked mutmut workers deadlock once OpenMP/BLAS thread pools exist in the
    # parent: 14 mutants of the PyOD wrapper timed out in every hosted run (issue 54).
    makefile = (WORKFLOWS.parents[1] / "Makefile").read_text()
    deep = makefile[makefile.index("verify-deep:") : makefile.index("verify-faults:")]
    assert "verification.mutation_run" in deep
    assert "python -P -m mutmut" in deep


def test_frozen_pool_preparation_has_a_separate_coverage_and_defect_gate():
    assert "make verify-preprocessing" in _text("ci.yml")
    makefile = (WORKFLOWS.parents[1] / "Makefile").read_text()
    target = makefile[makefile.index("verify-preprocessing:") : makefile.index("verify-deep:")]
    assert "--cov=research.pool_preprocessing" in target
    assert "--cov=research.pool_train_only" in target
    assert "--cov-fail-under=100" in target
    assert "pytest -m fault tests/test_pool_preprocessing_faults.py" in target


def test_deep_target_creates_the_directory_it_redirects_into():
    makefile = (WORKFLOWS.parents[1] / "Makefile").read_text()
    deep = makefile[makefile.index("verify-deep:") : makefile.index("verify-faults:")]
    assert "mkdir -p $(EVIDENCE) mutants" in deep
    assert deep.index("mkdir -p") < deep.index("> mutants/controller-result.json")


def _ci_job(name):
    text = _text("ci.yml")
    body = text[text.index("\njobs:\n") + len("\njobs:\n") :]
    parts = re.split(r"^  ([a-z][a-z-]*):\n", body, flags=re.MULTILINE)
    return dict(zip(parts[1::2], parts[2::2], strict=True))[name]


def test_a_superseded_pull_request_run_is_cancelled_and_main_never_is():
    text = _text("ci.yml")
    block = text[text.index("\nconcurrency:\n") : text.index("\nenv:\n")]
    assert "group: ci-${{ github.event.pull_request.number || github.run_id }}" in block
    assert "cancel-in-progress: ${{ github.event_name == 'pull_request' }}" in block


def test_every_ci_suite_stops_at_its_first_failure():
    assert re.search(r"^  PYTEST_FLAGS: -x\b", _text("ci.yml"), flags=re.MULTILINE)
    makefile = (WORKFLOWS.parents[1] / "Makefile").read_text()
    for target in ("verify-fast", "verify-gate", "verify-shard", "verify-faults", "verify-slides"):
        block = makefile[makefile.index(f"\n{target}:") :].split("\n\n")[0]
        assert "$(PYTEST_FLAGS)" in block, target
    for target in ("verify-preprocessing", "verify-platform"):
        block = makefile[makefile.index(f"\n{target}:") :].split("\n\n")[0]
        assert block.count("$(PYTEST_FLAGS)") == block.count("pytest ") > 0, target


def test_the_expensive_jobs_wait_for_the_cheap_checks_but_faults_always_runs():
    for name in ("fast-shard", "platform"):
        assert "\n    needs: checks\n" in "\n" + _ci_job(name), name
    assert "needs:" not in _ci_job("faults")  # required: it must never be skipped, hence "passed"
    checks = _ci_job("checks")
    for target in ("make verify-gate", "make verify-types", "make verify-preprocessing"):
        assert target in checks


def test_the_required_test_check_fails_closed_on_anything_but_a_complete_run():
    test = _ci_job("test")
    assert "needs: [checks, fast-shard]" in test and "\n    if: always()\n" in "\n" + test
    guard = (
        'run: test "${{ needs.checks.result }} ${{ needs.fast-shard.result }}" = "success success"'
    )
    assert guard in test
    # the guard is the first step, and no later step other than the upload runs after it fails
    assert test.index(guard) < test.index("actions/checkout@")
    assert test.count("if: always()") == 2  # the job itself and the evidence upload
    assert test.index("make verify-fast-merge") < test.index("make verify-tools")


def test_the_shard_matrix_matches_the_shard_count_and_keeps_each_result():
    text = _text("ci.yml")
    count = int(re.search(r'^  SHARDS: "(\d+)"$', text, flags=re.MULTILINE).group(1))
    job = _ci_job("fast-shard")
    assert f"index: {list(range(count))}" in job and "fail-fast: false" in job
    assert "make verify-shard SHARD=${{ matrix.index }}" in job
    assert "name: fast-shard-${{ matrix.index }}" in job and "overwrite: true" in job
    assert "actions/cache" not in text  # only downloads are cached, never a test result


def test_partial_shards_produce_no_coverage_and_no_evidence():
    makefile = (WORKFLOWS.parents[1] / "Makefile").read_text()
    merge = makefile[makefile.index("\nverify-fast-merge:") : makefile.index("\ntest-failed:")]
    # a make recipe line of its own: its failure stops the target before anything is combined
    gate = merge.index("\n\tpython -m verification.fast_shards check ")
    assert gate < merge.index("coverage combine") < merge.index("$(FAST_REPORT)")
    assert "rm -f $(FAST_OUTPUTS)" in merge[:gate]
    shard = makefile[makefile.index("\nverify-shard:") : makefile.index("\nverify-fast-merge:")]
    assert "evidence_schema" not in shard and "coverage json" not in shard
    assert shard.split("\n# ")[0].rstrip().endswith("exit $$tests_status")


def test_downloaded_shard_results_do_not_dirty_the_worktree_of_the_evidence():
    # the FAST envelope records whether the worktree was dirty, and the release gate rejects it
    root = WORKFLOWS.parents[1]
    directory = re.search(
        r"^SHARD_DIR := (\S+)$", (root / "Makefile").read_text(), flags=re.M
    ).group(1)
    assert f"\n{directory}/\n" in (root / ".gitignore").read_text()
    assert f"path: {directory}\n" in _ci_job("test")
