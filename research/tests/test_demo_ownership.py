"""The demonstration removes only what it created, shown with a stand-in ``docker`` that records its calls."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
# `docker run` succeeds FAIL_AFTER times and then fails, as it does when a name or a port is taken
FAKE = """#!/bin/sh
echo "$*" >>"$CALLS"
[ "$1" = run ] || exit 0
n=$(grep -c '^run ' "$CALLS")
[ "$n" -le "$FAIL_AFTER" ] || exit 125
echo "created-$n"
"""


def call(tmp_path, command, fail_after):
    # a copy of the scripts, so that no run can touch this checkout's build directory
    repo = tmp_path / "repo"
    for name in ("Makefile", "platform/demo.sh", "platform/bi/run.sh"):
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, repo / name)
    calls = tmp_path / "calls"
    calls.write_text("")
    for name, body in (("docker", FAKE), ("sleep", "#!/bin/sh\n"), ("python", "#!/bin/sh\n")):
        tool = tmp_path / name
        tool.write_text(body)
        tool.chmod(0o755)
    env = os.environ | {
        "PATH": f"{tmp_path}:{os.environ['PATH']}",
        "CALLS": str(calls),
        "FAIL_AFTER": str(fail_after),
        "PY": "true",
    }
    done = subprocess.run(command, cwd=repo, env=env, capture_output=True, text=True, check=False)
    return done, calls.read_text().splitlines()


def removed(calls):
    return [line for line in calls if line.startswith("rm ")]


@pytest.mark.parametrize("stage", ["events", "database"])
def test_a_container_that_could_not_be_created_is_not_removed(tmp_path, stage):
    done, calls = call(tmp_path, ["bash", "platform/demo.sh", stage], fail_after=0)
    assert done.returncode != 0 and removed(calls) == []


def test_the_drill_removes_only_the_container_it_managed_to_create(tmp_path):
    done, calls = call(tmp_path, ["make", "incident-drill"], fail_after=1)
    assert done.returncode != 0 and removed(calls) == ["rm -f -v created-1"]
    done, calls = call(tmp_path, ["make", "incident-drill"], fail_after=0)
    assert done.returncode != 0 and removed(calls) == []


def test_each_checkout_has_its_own_projects_and_names(tmp_path):
    done, calls = call(tmp_path, ["bash", "platform/demo.sh", "down"], fail_after=0)
    assert done.returncode == 0, done.stderr
    projects = sorted({line.split()[2] for line in calls if line.startswith("compose -p ")})
    bi, demo = projects
    assert bi.startswith("etl-bi-") and demo.startswith("etl-demo-")
    assert bi.rsplit("-")[-1] == demo.rsplit("-")[-1]
    assert all("etl-demo-" in line for line in removed(calls))


def test_the_tracing_stage_runs_in_a_project_of_the_demonstration():
    demo = (ROOT / "platform/demo.sh").read_text()
    assert 'COMPOSE_PROJECT_NAME="$PROJECT-trace" platform/e2e_check.sh' in demo
    for name in ("e2e_check.sh", "e2e_check.py"):
        assert "COMPOSE_PROJECT_NAME" in (ROOT / "platform" / name).read_text()
