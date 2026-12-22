"""The job stage of the project workflows (#468): it runs, resumes and cannot authorize anything."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def campaign(work: Path, variant: str, root: Path = ROOT) -> tuple[int, str, list[tuple[str, str]]]:
    env = {**os.environ, "WORK": str(work), "PY": sys.executable, "RUN": "r"}
    # a small runner must not defer the jobs under test
    env["ETLB_RESOURCES__MIN_FREE_DISK_GB"] = "0.001"
    env["ETLB_RESOURCES__MIN_AVAILABLE_RAM_GB"] = "0.001"
    run = subprocess.run(
        [str(root / "platform" / "workflow.sh"), "campaign", variant],
        env=env,
        capture_output=True,
        text=True,
        timeout=600,
    )
    ledger = work / "jobs" / "r" / "r.jsonl"
    entries = [json.loads(line) for line in ledger.read_text().splitlines()]
    return run.returncode, run.stdout + run.stderr, [(e["id"], e["status"]) for e in entries]


def test_a_failed_job_is_the_only_one_run_again(tmp_path):
    code, _, first = campaign(tmp_path, "flaky")
    assert code == 1 and sorted(first) == [("0000", "ok"), ("0001", "ok"), ("0002", "failed")]
    code, _, second = campaign(tmp_path, "flaky")
    assert code == 0 and second[len(first) :] == [("0002", "ok")]


@pytest.mark.parametrize(
    "variant,refusal",
    [
        ("unauthorized", "requires an explicit --authorization JSON file"),
        ("forged", "groups not covered by authorization"),
    ],
)
def test_a_real_run_without_a_valid_authorization_is_refused(tmp_path, variant, refusal):
    code, output, entries = campaign(tmp_path, variant)
    assert code == 1 and refusal in output
    assert ("0002", "failed") in entries
    attempt = tmp_path / "jobs" / "r" / "runs" / "0002" / "attempt-1"
    assert sorted(p.name for p in attempt.iterdir()) == ["MANIFEST.sha256", "STATUS.json"]


def test_paths_with_spaces_reach_the_jobs_whole(tmp_path):
    root = tmp_path / "a repo"
    root.symlink_to(ROOT, target_is_directory=True)
    code, _, entries = campaign(tmp_path / "a work", "flaky", root)
    assert code == 1 and sorted(entries) == [("0000", "ok"), ("0001", "ok"), ("0002", "failed")]
    code, output, _ = campaign(tmp_path / "a work", "forged", root)
    assert "groups not covered by authorization" in output
