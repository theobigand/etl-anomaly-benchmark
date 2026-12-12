"""Layered settings (tools/settings.py) and bounded scratch (tools/scratch.py)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from contracts.resources import GIB
from tools import scratch, settings

ROOT = Path(__file__).resolve().parents[1]


def tree(tmp_path: Path, defaults: str, local: str = "") -> Path:
    (tmp_path / "config/environments").mkdir(parents=True)
    (tmp_path / "config/defaults.toml").write_text(defaults)
    (tmp_path / "config/environments/local.toml").write_text(local)
    return tmp_path


BASE = (
    "[resources]\nmax_workers = 2\n"
    '[scratch]\ndir = ""\nkeep_on_success = false\nkeep_on_failure = true\n'
    '[platform]\ncompose_profiles = ["core"]\n'
    '[logging]\nlevel = "INFO"\n'
)


def test_environment_file_overrides_defaults_and_the_process_environment_wins(tmp_path):
    root = tree(tmp_path, BASE, "[resources]\nmax_workers = 3\n")
    assert settings.load(root, "local", {}).resources.max_workers == 3
    loaded = settings.load(root, "local", {"ETLB_RESOURCES__MAX_WORKERS": "1"})
    assert loaded.resources.max_workers == 1


def test_a_secret_like_key_an_unknown_key_and_a_bad_value_are_refused(tmp_path):
    with pytest.raises(ValueError, match="looks like a secret"):
        settings.load(tree(tmp_path / "a", BASE + "api_token = 'x'\n"), "local", {})
    with pytest.raises(ValueError, match="unknown key"):
        settings.load(tree(tmp_path / "b", BASE, "[resources]\nmax_worker = 2\n"), "local", {})
    with pytest.raises(ValueError, match="unknown section"):
        settings.load(tree(tmp_path / "c", BASE + "[seed]\nvalue = 1\n"), "local", {})
    with pytest.raises(ValueError, match="not int"):
        settings.load(tree(tmp_path / "d", BASE), "local", {"ETLB_RESOURCES__MAX_WORKERS": "many"})


def test_the_committed_environments_load_and_keep_to_the_schema():
    for name in ("local", "ci", "platform"):
        loaded = settings.load(ROOT, name, {})
        assert loaded.environment == name and loaded.resources.max_workers >= 1
    assert "core" in settings.load(ROOT, "ci", {}).compose_profiles


def test_compose_profiles_named_by_the_environments_exist_in_the_compose_file():
    compose = (ROOT / "platform/compose.yaml").read_text()
    for name in ("local", "ci", "platform"):
        for profile in settings.load(ROOT, name, {}).compose_profiles:
            assert f"profiles: [{profile}]" in compose, (name, profile)


def test_scratch_is_removed_after_success_and_kept_after_failure(tmp_path):
    ok = scratch.create(tmp_path, "ok")
    out = scratch.run_bounded([sys.executable, "-c", "pass"], ok, GIB, poll_seconds=0.05)
    assert (out.returncode, out.kept) == (0, False) and not ok.exists()
    bad = scratch.create(tmp_path, "bad")
    out = scratch.run_bounded(
        [sys.executable, "-c", "raise SystemExit(3)"], bad, GIB, poll_seconds=0.05
    )
    assert (out.returncode, out.kept) == (3, True) and bad.exists()


def test_a_command_that_exceeds_the_scratch_budget_is_stopped_and_its_scratch_kept(tmp_path):
    area = scratch.create(tmp_path, "big")
    code = (
        "import os, time\n"
        "d = os.environ['TMPDIR']\n"
        "open(d + '/blob', 'wb').write(b'x' * 3_000_000)\n"
        "time.sleep(30)\n"
    )
    out = scratch.run_bounded([sys.executable, "-c", code], area, 1_000_000, poll_seconds=0.05)
    assert out.over_budget and out.returncode == 1 and out.kept and out.peak_bytes >= 3_000_000


def test_only_directories_created_by_the_module_are_removed(tmp_path):
    foreign = tmp_path / "results"
    foreign.mkdir()
    (foreign / "a.json").write_text("{}")
    with pytest.raises(scratch.ScratchError):
        scratch.remove(foreign)
    assert (foreign / "a.json").exists()


def test_protected_evidence_and_oversized_trees_are_not_copied(tmp_path):
    evidence = tmp_path / "verification" / "evidence"
    evidence.mkdir(parents=True)
    with pytest.raises(scratch.ScratchError, match="protected"):
        scratch.bounded_copytree(evidence, tmp_path / "copy", GIB)
    small = tmp_path / "small"
    small.mkdir()
    (small / "f").write_bytes(b"x" * 2000)
    with pytest.raises(scratch.ScratchError, match="limit"):
        scratch.bounded_copytree(small, tmp_path / "copy2", 1000)
    scratch.bounded_copytree(small, tmp_path / "copy3", 10_000)
    assert (tmp_path / "copy3" / "f").exists()


def test_run_bounded_reports_the_pid_to_a_start_callback_before_the_command_ends(tmp_path):
    seen = []
    area = scratch.create(tmp_path, "pid")
    code = "import time; time.sleep(0.3)"
    out = scratch.run_bounded(
        [sys.executable, "-c", code], area, GIB, on_start=seen.append, poll_seconds=0.05
    )
    assert len(seen) == 1 and seen[0] == out.pid and out.pid > 0


def test_run_bounded_captures_output_runs_in_a_directory_and_extends_the_environment(tmp_path):
    area = scratch.create(tmp_path, "io")
    log = tmp_path / "out.log"
    errlog = tmp_path / "err.log"
    code = (
        "import os, sys; print(os.getcwd()); print(os.environ['X1_FLAG'], os.environ['TMPDIR']);"
        " print('boom', file=sys.stderr)"
    )
    with log.open("w") as out_handle, errlog.open("w") as err_handle:
        out = scratch.run_bounded(
            [sys.executable, "-c", code],
            area,
            GIB,
            poll_seconds=0.05,
            cwd=tmp_path,
            environment={"X1_FLAG": "set"},
            stdout=out_handle,
            stderr=err_handle,
        )
    lines = log.read_text().splitlines()
    assert Path(lines[0]).resolve() == tmp_path.resolve()
    assert lines[1] == f"set {area}"
    assert errlog.read_text().strip() == "boom"
    assert out.returncode == 0 and out.timed_out is False


def test_run_bounded_stops_a_command_that_exceeds_its_timeout_and_keeps_the_scratch(tmp_path):
    area = scratch.create(tmp_path, "slow")
    out = scratch.run_bounded(
        [sys.executable, "-c", "import time; time.sleep(30)"],
        area,
        GIB,
        poll_seconds=0.05,
        timeout_seconds=0.4,
    )
    assert out.timed_out is True and out.over_budget is False and out.returncode != 0
    assert out.kept is True and area.exists()


def test_run_bounded_without_a_timeout_never_reports_one(tmp_path):
    area = scratch.create(tmp_path, "fast")
    out = scratch.run_bounded([sys.executable, "-c", "pass"], area, GIB, poll_seconds=0.05)
    assert out.timed_out is False and out.returncode == 0


def _alive(pid: int) -> bool:
    import os

    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def test_a_descendant_that_ignores_sigterm_does_not_survive_a_timeout(tmp_path):
    area = scratch.create(tmp_path, "stubborn")
    pidfile = tmp_path / "child.pid"
    code = (
        "import os, signal, subprocess, sys, time\n"
        "child = subprocess.Popen([sys.executable, '-c', \"import signal, time; "
        'signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)"])\n'
        f"open({str(pidfile)!r}, 'w').write(str(child.pid))\n"
        "time.sleep(60)\n"
    )
    out = scratch.run_bounded(
        [sys.executable, "-c", code], area, GIB, poll_seconds=0.05, timeout_seconds=1.5
    )
    assert out.timed_out
    import time

    deadline = time.monotonic() + 5
    pid = int(pidfile.read_text())
    while _alive(pid) and time.monotonic() < deadline:
        time.sleep(0.1)
    assert not _alive(pid)


def test_an_interrupt_stops_the_command_when_asked_and_leaves_it_running_otherwise(
    tmp_path, monkeypatch
):
    import os
    import time

    def interrupted(_seconds):
        raise KeyboardInterrupt

    pids = {}
    for name, stop in (("stopped", True), ("left", False)):
        area = scratch.create(tmp_path, name)
        monkeypatch.setattr(scratch.time, "sleep", interrupted)
        with pytest.raises(KeyboardInterrupt):
            scratch.run_bounded(
                [sys.executable, "-c", "import time; time.sleep(30)"],
                area,
                GIB,
                on_start=lambda pid, name=name: pids.__setitem__(name, pid),
                stop_on_interrupt=stop,
            )
        monkeypatch.undo()
    time.sleep(0.5)
    assert not _alive(pids["stopped"])
    assert _alive(pids["left"])
    os.killpg(pids["left"], 9)


def test_a_failing_start_hook_does_not_leave_an_unrecorded_process(tmp_path):
    import time

    area = scratch.create(tmp_path, "hook")
    pids = []

    def hook(pid):
        pids.append(pid)
        raise RuntimeError("record failed")

    with pytest.raises(RuntimeError):
        scratch.run_bounded([sys.executable, "-c", "import time; time.sleep(30)"], area, GIB,
                            on_start=hook)  # fmt: skip
    time.sleep(0.5)
    assert not _alive(pids[0])
