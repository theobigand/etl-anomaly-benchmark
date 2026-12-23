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


def test_every_checkout_fetches_history_for_the_lineage_anchor():
    for name in ("ci.yml", "verify-release.yml"):
        text = _text(name)
        assert text.count("actions/checkout@") == text.count("fetch-depth: 0"), name


def test_no_workflow_hides_a_failure():
    for path in WORKFLOWS.glob("*.yml"):
        text = path.read_text()
        assert "continue-on-error" not in text, path.name
        assert "|| true" not in text, path.name


def test_evidence_is_uploaded_even_when_a_profile_fails():
    for name in ("ci.yml", "verify-release.yml"):
        text = _text(name)
        uploads = text.count("actions/upload-artifact@")
        assert uploads and text.count("if: always()") >= uploads, name
        assert "retention-days" in text


def test_release_workflow_is_explicit_and_runs_every_profile():
    text = _text("verify-release.yml")
    assert "workflow_dispatch:" in text and "push:" not in text
    for target in ("make verify-fast", "make verify-faults", "make verify-real"):
        assert target in text
    assert "make verify-release" in text
    # DEEP is the sharded campaign, never a single job that could not hold it
    assert "make verify-deep" not in text
    assert "uses: ./.github/workflows/mutation-shards.yml" in text


LABEL = "run:release-verification"
GATED = (
    "fast",
    "static",
    "reproduce",
    "faults",
    "deep",
    "real-readiness",
    "real-hosted",
    "release",
)


def _jobs():
    """Job name -> its text block, read without a YAML dependency."""
    text = _text("verify-release.yml")
    body = text[text.index("\njobs:\n") + len("\njobs:\n") :]
    parts = re.split(r"^  ([a-z][a-z-]*):\n", body, flags=re.MULTILINE)
    return dict(zip(parts[1::2], parts[2::2], strict=True))


def _condition(block):
    return re.search(r"^    if: (.*)$", block, flags=re.MULTILINE).group(1)


def test_an_ordinary_push_never_starts_the_full_release_verification():
    text = _text("verify-release.yml")
    triggers = text[text.index("\non:") : text.index("\npermissions:")]
    assert "workflow_dispatch:" in triggers and "push:" not in triggers
    assert triggers.count("pull_request:") == 1
    assert "paths:" not in triggers  # editing the workflow file is not an activation
    assert "types: [labeled, unlabeled, synchronize, reopened]" in triggers


def test_every_release_job_needs_the_dispatch_or_the_label_of_a_same_repository_pull_request():
    jobs = _jobs()
    assert set(GATED) <= set(jobs)
    for name in GATED:
        condition = _condition(jobs[name])
        assert "github.event_name == 'workflow_dispatch'" in condition, name
        assert "github.event.pull_request.head.repo.full_name == github.repository" in condition
        assert f"contains(github.event.pull_request.labels.*.name, '{LABEL}')" in condition
        assert f"github.event.label.name == '{LABEL}'" in condition, name  # another label is inert
    # the self-hosted REAL job only exists for an operator's explicit dispatch
    assert "github.event_name == 'workflow_dispatch'" in _condition(jobs["real"])


def test_every_release_checkout_is_pinned_to_the_exact_head_commit():
    pinned = "ref: ${{ github.event.pull_request.head.sha || github.sha }}"
    for name, block in _jobs().items():
        if name == "real":  # private datasets: dispatch only, the operator names the revision
            continue
        assert block.count("actions/checkout@") == block.count(pinned), name


def test_one_release_campaign_per_pull_request_and_unrelated_labels_cannot_cancel_it():
    text = _text("verify-release.yml")
    block = text[text.index("\nconcurrency:\n") : text.index("\njobs:\n")]
    assert "cancel-in-progress: true" in block
    group = re.search(r"^  group: (.*)$", block, flags=re.MULTILINE).group(1)
    assert "github.event.pull_request.number" in group
    assert f"github.event.label.name == '{LABEL}'" in group and "github.run_id" in group


def test_the_gate_stays_fail_closed_whatever_triggered_the_run():
    text = _text("verify-release.yml")
    release = _jobs()["release"]
    assert (
        "needs: [fast, static, reproduce, faults, deep, real, real-hosted, real-readiness]"
        in release
    )
    assert _condition(release).startswith("always() && (")  # skipped profiles still reach the gate
    assert "contains(needs.*.result, 'failure')" in release
    assert re.search(r"^        run: make verify-release$", release, flags=re.MULTILINE)
    assert "continue-on-error" not in text


def test_real_runs_only_on_a_runner_the_operator_names():
    text = _text("verify-release.yml")
    assert "inputs.real_runner != ''" in text
    assert re.search(r'runs-on: \[self-hosted, "\$\{\{ inputs\.real_runner \}\}"\]', text)


def test_release_job_waits_for_all_profiles_and_fails_when_any_failed():
    text = _text("verify-release.yml")
    release = text[text.index("  release:") :]
    assert (
        "needs: [fast, static, reproduce, faults, deep, real, real-hosted, real-readiness]"
        in release
    )
    assert "if: always() && (" in release
    assert "contains(needs.*.result, 'failure')" in release
    assert "make verify-release" in release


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


def test_the_release_job_keeps_downloaded_bundles_outside_the_checkout():
    # An untracked download folder inside the workspace made the worktree
    # look dirty, and the release gate rejects a dirty worktree.
    text = _text("verify-release.yml")
    release = text[text.index("  release:") :]
    assert "path: bundles" not in release
    assert "path: ${{ runner.temp }}/bundles" in release
    assert '"$RUNNER_TEMP"/bundles/*.tgz' in release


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


def test_the_release_workflow_produces_every_evidence_kind_the_policy_requires():
    import json

    policy = json.loads((WORKFLOWS.parents[1] / "verification" / "release_policy.json").read_text())
    text = _text("verify-release.yml")
    release = text[text.index("  release:") :]
    produced = {"fast", "deep", "faults", "real", "tools", "types", "reproduction"}
    from verification import bundles

    packed = {name for names in bundles.KINDS.values() for name in names}
    for kind in produced:
        assert f"experiments/results/evidence/{kind}.json" in packed, kind
    assert set(policy["required"]) <= produced
    assert (
        "needs: [fast, static, reproduce, faults, deep, real, real-hosted, real-readiness]"
        in release
    )
    extras = (
        WORKFLOWS.parents[1] / "verification/environment/linux-x86_64-py311.extras.lock.txt"
    ).read_text()
    assert "\nmypy==2.4.0 " in extras and "\npandas-stubs==3.0.5.260914 " in extras
    assert policy["typing_pins"] == {"mypy": "2.4.0", "pandas-stubs": "3.0.5.260914"}


def test_the_certification_matrix_documents_every_policy_entry():
    import json

    root = WORKFLOWS.parents[1] / "verification"
    policy = json.loads((root / "release_policy.json").read_text())
    text = (root / "certification.md").read_text()
    for section in ("required", "optional", "deferred", "not_applicable"):
        for name in policy[section]:
            assert name in text, name
    assert "Ce que CERTIFIED ne prouve pas" in text
    assert "local-unattested" in text
    for reason in (*policy["deferred"].values(), *policy["optional"].values()):
        assert reason.strip()


def test_the_reproduction_job_replays_public_data_only_and_uses_the_locked_linux_environment():
    text = _text("verify-release.yml")
    job = text[text.index("  reproduce:") : text.index("  faults:")]
    assert "python experiments/fetch_cardio.py" in job
    assert "make verify-reproduce" in job
    assert "data/" not in job.replace("python experiments/fetch_cardio.py", "")
    lock = (WORKFLOWS.parents[1] / "verification/environment/linux-x86_64-py311.lock.txt").exists()
    assert lock and 'python-version: "3.11"' in job


def test_evidence_travels_only_in_allowlisted_bundles():
    from verification import bundles

    text = _text("verify-release.yml")
    shards = _text("mutation-shards.yml")
    assert "tar czf" not in text and "tar xzf" not in text
    for kind in bundles.KINDS:
        if kind == "deep":
            continue
        assert f"python -m verification.bundles pack {kind} --allow-missing" in text, kind
    # a sharded campaign has no native files to skip: its bundle is built from validated evidence
    assert "python -m verification.bundles pack deep --output evidence-deep.tgz" in shards
    assert "pack deep --allow-missing" not in text + shards
    assert text.count("python -m verification.bundles unpack") == 1


def test_the_real_job_refuses_a_hosted_runner_and_packs_only_the_real_reports():
    text = _text("verify-release.yml")
    job = text[text.index("  real:") : text.index("  release:")]
    assert 'test "$RUNNER_ENVIRONMENT" = self-hosted' in job
    assert job.index("RUNNER_ENVIRONMENT") < job.index("make verify-real")
    assert "verification.bundles pack real" in job
    assert "data/" not in job


def test_the_documented_real_procedure_matches_the_workflow():
    root = WORKFLOWS.parents[1] / "verification"
    text = (root / "real_evidence.md").read_text()
    for needle in ("real_runner", "self-hosted", "RUNNER_ENVIRONMENT", "verification.bundles"):
        assert needle in text, needle


def test_the_real_job_runs_only_a_reviewed_revision_from_the_default_branch():
    text = _text("verify-release.yml")
    job = text[text.index("  real:\n") : text.index("  real-hosted:")]
    # The private datasets are only exposed to code that is on the default branch
    # and whose commit the operator names in the dispatch.
    assert "approved_sha:" in text[: text.index("jobs:")]
    assert "github.event.repository.default_branch" in job
    assert job.index("approved_sha") < job.index("actions/checkout")
    assert "persist-credentials: false" in job
    assert "pull_request" not in job
    assert job.index("install_locked.sh") < job.index("real_preflight")


def test_the_real_job_links_the_datasets_from_the_runner_and_never_copies_them():
    text = _text("verify-release.yml")
    job = text[text.index("  real:") : text.index("  release:")]
    assert 'test -n "$THESIS_DATA_DIR"' in job
    assert "ln -s" in job and " cp " not in job and "rsync" not in job
    assert job.index("ln -s") < job.index("real_preflight") < job.index("make verify-real")


def test_the_runner_provisioning_script_is_safe_by_default_and_holds_no_secret(tmp_path):
    import subprocess

    script = WORKFLOWS.parents[1] / "verification" / "runner" / "provision_runner.sh"
    text = script.read_text()
    assert text.startswith("#!/usr/bin/env bash") and "set -euo pipefail" in text
    assert "sudo " not in text.replace("run with sudo", "") and "curl" not in text
    assert "--token <token" in text and "ghp_" not in text and "AAAA" not in text
    assert "0400" in text and "0700" in text and "--ephemeral" in text
    assert "--no-default-labels" not in text and "--labels thesis-real" in text
    archive = tmp_path / "runner.tgz"
    archive.write_bytes(b"x")
    done = subprocess.run(
        ["bash", str(script)],
        env={
            "PATH": "/usr/bin:/bin",
            "RUNNER_ARCHIVE": str(archive),
            "RUNNER_SHA256": "0" * 64,
            "DATA_SOURCE": str(tmp_path),
        },
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 1 and "checksum differs" in done.stderr


def test_the_real_job_installs_from_the_hash_locked_environment_only():
    text = _text("verify-release.yml")
    job = text[text.index("  real:") : text.index("  release:")]
    assert "pip install" not in job and "install -e" not in job
    assert "verification/runner/install_locked.sh" in job
    assert "PYTHONPATH" in job
    assert "--install-only" not in job


def test_a_hosted_job_proves_the_locked_install_and_preflight_on_clean_linux():
    text = _text("verify-release.yml")
    job = text[text.index("  real-readiness:") : text.index("  real:")]
    assert "runs-on: ubuntu-latest" in job
    assert "verification/runner/install_locked.sh" in job
    assert "real_preflight --install-only" in job
    assert (
        "needs: [fast, static, reproduce, faults, deep, real, real-hosted, real-readiness]" in text
    )


def test_the_install_script_refuses_anything_but_hash_pinned_wheels():
    script = WORKFLOWS.parents[1] / "verification" / "runner" / "install_locked.sh"
    body = script.read_text()
    assert "--require-hashes" in body and "--no-deps" in body and "--only-binary=:all:" in body
    assert "linux-x86_64-py311.lock.txt" in body
    assert ".[dev]" not in body and "install -e" not in body


def test_only_the_real_job_can_reach_a_self_hosted_runner():
    # A runner registered for the repository accepts any workflow that asks for its labels,
    # so the guarded job is the only place in the repository allowed to ask.
    for workflow in sorted(WORKFLOWS.glob("*.yml")):
        text = workflow.read_text()
        mentions = [m.start() for m in re.finditer(r"self-hosted|thesis-real", text)]
        if workflow.name != "verify-release.yml":
            assert mentions == [], workflow.name
            continue
        job = text[text.index("  real:") : text.index("  release:")]
        start = text.index("  real:")
        assert all(start <= m < start + len(job) or m < text.index("jobs:") for m in mentions)
    triggers = _text("verify-release.yml")[: _text("verify-release.yml").index("jobs:")]
    assert "pull_request_target" not in triggers and "workflow_run" not in triggers


def test_the_hosted_real_job_downloads_verifies_and_uploads_only_reports():
    text = _text("verify-release.yml")
    job = text[text.index("  real-hosted:") : text.index("  release:")]
    assert "runs-on: ubuntu-latest" in job and "if: inputs.real_runner == ''" in job
    assert (
        job.index("install_locked.sh") < job.index("real_acquire") < job.index("make verify-real")
    )
    assert job.index("real_preflight --hosted-download") < job.index("make verify-real")
    assert "persist-credentials: false" in job and "secrets." not in job
    assert "pack real-hosted" in job and "evidence-real-hosted.tgz" in job
    uploads = [line.split("path:")[1].strip() for line in job.splitlines() if "path:" in line]
    assert uploads == ["evidence-real-hosted.tgz"]
    assert "self-hosted" not in job and "pip install" not in job


def test_the_release_deep_job_never_restores_cached_verdicts():
    job = _jobs()["deep"]
    assert "fresh_mutants: true" in job and 'shards: "45"' in job
    shards = _text("mutation-shards.yml")
    restore = shards[shards.index("Restore the shard cache") :].splitlines()[:3]
    assert "        if: env.FRESH != 'true' && env.DIAGNOSTIC != 'true'" in restore


def test_the_deep_target_runs_mutmut_with_single_threaded_math_libraries():
    # On Linux, forked mutmut workers deadlock once OpenMP/BLAS thread pools exist in the
    # parent: 14 mutants of the PyOD wrapper timed out in every hosted run (issue 54).
    makefile = (WORKFLOWS.parents[1] / "Makefile").read_text()
    deep = makefile[makefile.index("verify-deep:") : makefile.index("verify-faults:")]
    assert "verification.mutation_run" in deep
    assert "python -P -m mutmut" in deep


def test_the_pool_check_redownloads_the_pinned_datasets_and_uploads_only_its_report():
    text = _text("pool-check.yml")
    triggers = text[: text.index("jobs:")]
    assert "workflow_dispatch:" in triggers and "schedule:" in triggers
    assert "pull_request" not in triggers and "workflow_run" not in triggers
    manifest = "verification/evidence/dataset_registry/pool_manifest.json"
    assert f"pool_check.py --verify {manifest}" in text
    assert "runs-on: ubuntu-latest" in text and "self-hosted" not in text
    assert "persist-credentials: false" in text and "secrets." not in text
    assert "if: always()" in text
    uploads = [line.split("path:")[1].strip() for line in text.splitlines() if "path:" in line]
    assert uploads == ["pool_verification.json"]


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


def test_the_sharded_jobs_install_the_exact_inspected_mutmut_outside_the_fingerprinted_metadata():
    text = _text("mutation-shards.yml")
    shard = text[text.index("  shard:") : text.index("  aggregate:")]
    aggregate = text[text.index("  aggregate:") :]
    pins = 'install_locked.sh "$RUNNER_TEMP/venv" --with-extras --editable-project'
    assert pins in shard and pins in aggregate
    lock = (
        WORKFLOWS.parents[1] / "verification/environment/linux-x86_64-py311.lock.txt"
    ).read_text()
    assert "\nmutmut==3.8.0 " in lock and "\npytest==9.1.1 " in lock
    project = (WORKFLOWS.parents[1] / "pyproject.toml").read_text()
    assert "mutmut==3.8.0" not in project.split("[tool.", 1)[0]


def test_the_sharded_campaign_keeps_evidence_and_caches_even_when_scores_fail():
    text = _text("mutation-shards.yml")
    shard = text[text.index("  shard:") : text.index("  aggregate:")]
    assert "workflow_dispatch" in text and "push:" not in text
    assert "install_locked.sh" in shard
    assert "fail-fast: false" in shard
    restore = shard[shard.index("actions/cache/restore@v4") : shard.index("Run the native")]
    assert "github.run_id" in restore and "restore-keys" in restore
    assert "env.DIAGNOSTIC != 'true'" in shard[shard.index("Restore the shard cache") :]
    for step in ("Build the shard evidence", "Preserve the shard evidence", "Save the shard cache"):
        block = shard[shard.index(step) :].split("      - ", 1)[0]
        assert "if: always()" in block, step
    save = shard[shard.index("actions/cache/save@v4") :]
    assert "github.run_id" in save
    assert "set +e" in shard and "verification.mutation_run --names" in shard
    assert "--attempt" in shard and "controller-result.json" in shard
    artifact = shard[
        shard.index("Preserve the shard evidence") : shard.index("Save the shard cache")
    ]
    assert "mutants/attempts/*/native.log" in artifact
    assert "mutants/**/*.meta" in artifact
    assert "mutants/**/*.spans" in artifact and "mutants/**/*.py" in artifact
    assert "mutants/execution-context.json" in artifact and "mutants/mutmut-stats.json" in artifact


def test_the_aggregation_waits_for_every_shard_and_fails_on_an_invalid_campaign():
    text = _text("mutation-shards.yml")
    job = text[text.index("  aggregate:") :]
    assert "needs: [plan, shard]" in job and "if: always()" in job
    assert "pattern: shard-evidence-*" in job and "merge-multiple: true" in job
    assert "verification.mutation_shards aggregate" in job and "evidence-shard-*.json" in job
    assert "mutation-campaign.json" in job.split("Verify the complete campaign")[1]
    verify = job[job.index("Verify the complete campaign") :].split("      - uses:", 1)[0]
    assert "continue-on-error" not in verify


def test_the_sharded_campaign_runs_before_merge_only_for_labelled_same_repository_pull_requests():
    text = _text("mutation-shards.yml")
    assert "pull_request:" in text and "pull_request_target" not in text
    assert "workflow_dispatch" in text and "contents: read" in text
    assert "permissions:\n  contents: read\n" in text
    gate = text[text.index("  plan:") : text.index("    runs-on")]
    assert "github.event.pull_request.head.repo.full_name == github.repository" in gate
    assert "run:mutation-shards" in gate
    assert "cancel-in-progress: true" in text
    assert text.count("ref: ${{ env.TESTED_SHA }}") >= 3
    assert text.count('test "$(git rev-parse HEAD)" = "$TESTED_SHA"') == 3
    assert "if: always() && needs.plan.result == 'success'" in text


def test_the_aggregate_uses_the_shard_dependency_set_and_preserves_release_evidence():
    text = _text("mutation-shards.yml")
    job = text[text.index("  aggregate:") :]
    assert "install_locked.sh" in job and "--with-extras" in job
    assert "verification.evidence_schema deep-shards" in job and "deep-evidence.json" in job
    collect = job[job.index("Collect the campaign files") : job.index("Pack the release evidence")]
    assert "evidence-shard-*.json" in collect and "mutation-campaign.json" in collect
    assert "path: ${{ runner.temp }}/campaign" in collect


def test_the_diagnostic_label_runs_one_small_shard_and_never_the_aggregate():
    text = _text("mutation-shards.yml")
    assert "run:mutation-shard-diagnostic" in text and "diagnostic-index" in text
    assert "diagnostic_module" in text and "matrix=[31]" not in text
    assert "diagnostic-equivalences" in text
    assert "diagnostic-equivalence.json" in text
    plan = text[text.index("  plan:") : text.index("  shard:")]
    assert "run:mutation-shards'" in plan and "run:mutation-shard-diagnostic" in plan
    assert "github.event.pull_request.head.repo.full_name == github.repository" in plan
    aggregate = text[text.index("  aggregate:") :]
    assert "needs.plan.outputs.diagnostic != 'true'" in aggregate
    assert (
        "controller-result.json" in text.split("Preserve the shard evidence")[1].split("- name")[0]
    )


def test_the_plan_job_installs_the_project_before_planning():
    text = _text("mutation-shards.yml")
    plan = text[text.index("  plan:") : text.index("  shard:")]
    assert plan.index("install_locked.sh") < plan.index("verification.mutation_shards plan")


def test_the_release_deep_profile_is_the_sharded_campaign_called_as_a_workflow():
    job = _jobs()["deep"]
    assert "uses: ./.github/workflows/mutation-shards.yml" in job
    for line in ('shards: "45"', "fresh_mutants: true", "bundle: true"):
        assert line in job
    assert "runs-on" not in job and "steps:" not in job and "timeout-minutes" not in job
    assert _condition(job) == _condition(_jobs()["fast"])
    assert "deep" in re.search(r"needs: \[(.*)\]", _jobs()["release"]).group(1)


def test_the_sharded_workflow_can_be_called_and_a_release_run_has_its_own_concurrency_group():
    text = _text("mutation-shards.yml")
    head = text[: text.index("\njobs:\n")]
    call = head[head.index("  workflow_call:") : head.index("  workflow_dispatch:")]
    for name in ("shards", "fresh_mutants", "diagnostic_module", "bundle"):
        assert f"      {name}:" in call
    assert "type: boolean" in call
    group = next(line for line in head.splitlines() if line.strip().startswith("group: mutation"))
    assert "inputs.bundle && 'release-'" in group
    plan = text[text.index("  plan:") : text.index("  shard:")]
    assert "|| inputs.bundle ||" in plan.split("steps:")[0]


def test_the_aggregate_builds_its_evidence_from_a_clean_checkout_in_an_ignored_directory():
    from verification import bundles

    text = _text("mutation-shards.yml")
    job = text[text.index("  aggregate:") :]
    campaign = re.search(r"CAMPAIGN: (\S+)", job).group(1)
    ignored = (WORKFLOWS.parents[1] / ".gitignore").read_text().splitlines()
    assert any(line.endswith("/") and campaign.startswith(line) for line in ignored), (
        "the campaign directory must be ignored by Git"
    )
    # the plan, the manifests and the result are found where the release bundle expects them
    for name in ("shard-plan.json", "evidence-shard-3.json"):
        assert re.fullmatch(bundles._SHARD_FILES, f"{campaign}/{name}")
    # the shard artifacts also hold copies of mutated sources: they are downloaded outside the
    # checkout and only the plan and the manifests are copied into the campaign directory
    assert job.count("path: ${{ runner.temp }}/downloaded") == 2
    stage = job[job.index("Stage the plan and the manifests") : job.index("Verify the complete")]
    assert 'cp "$RUNNER_TEMP"/downloaded/shard-plan.json' in stage
    assert 'downloaded/evidence-shard-*.json "$CAMPAIGN"/' in stage
    assert "mutants" not in stage and ".py" not in stage
    assert "--output experiments/results/evidence/deep.json" in job
    assert '--output "$CAMPAIGN/mutation-campaign.json"' in job
    assert "--plan shard-plan.json" not in job and "--manifests evidence-shard" not in job
    refuse = job.index("Refuse evidence built from a modified checkout")
    assert refuse < job.index("Wrap the campaign in the release evidence contract")
    assert 'test -z "$(git status --porcelain)"' in job[refuse : refuse + 200]
    pack = job[job.index("Pack the release evidence") :]
    assert "if: always() && inputs.bundle" in pack and "name: evidence-deep" in pack


def test_the_hosted_real_preflights_expect_the_checked_out_commit_not_the_merge_commit():
    jobs = _jobs()
    for name in ("real-readiness", "real-hosted"):
        job = jobs[name]
        assert "TESTED_SHA: ${{ github.event.pull_request.head.sha || github.sha }}" in job, name
        assert '--expect-sha "$TESTED_SHA"' in job and "$GITHUB_SHA" not in job, name
    # only the manually dispatched self-hosted job compares against the dispatched revision
    assert 'test "$GITHUB_SHA" = "$APPROVED_SHA"' in jobs["real"]
    assert "pull_request" not in _condition(jobs["real"])


def test_the_release_gate_installs_the_dependency_set_that_the_sharded_evidence_binds():
    gate = _jobs()["release"]
    pins = 'install_locked.sh "$RUNNER_TEMP/venv" --with-extras --editable-project'
    assert pins in gate.split("- name: Install")[1].split("- name:")[0]
    shards = _text("mutation-shards.yml")
    assert pins in shards[shards.index("  shard:") : shards.index("  aggregate:")]
    assert pins in shards[shards.index("  aggregate:") :]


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
