"""Wall time, peak memory, hardware and telemetry state of the backend runs (#151)."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import backend_benchmark as bb  # noqa: E402

PY = sys.executable


def _spec(code, rows=10, backend="x", telemetry="off", env=None, container=False):
    return bb.Spec(backend, rows, (PY, "-c", code), telemetry, env or {}, container)


def test_a_run_reports_wall_time_peak_memory_and_the_exit_code():
    result = bb.measure((PY, "-c", "x = bytearray(40_000_000); import time; time.sleep(0.2)"))
    assert result["exit_code"] == 0 and result["wall_s"] >= 0.2
    assert result["peak_rss_bytes"] > 40_000_000


def test_a_failing_command_is_recorded_with_its_exit_code_not_hidden():
    assert bb.measure((PY, "-c", "raise SystemExit(7)"))["exit_code"] == 7


def test_the_memory_of_one_run_does_not_include_a_bigger_earlier_run():
    big = bb.measure((PY, "-c", "x = bytearray(300_000_000)"))["peak_rss_bytes"]
    small = bb.measure((PY, "-c", "pass"))["peak_rss_bytes"]
    assert small < big / 2


def test_the_environment_of_a_spec_reaches_the_child():
    code = "import os, sys; sys.exit(0 if os.environ.get('BENCH_FLAG') == 'on' else 3)"
    assert bb.measure((PY, "-c", code), {"BENCH_FLAG": "on"})["exit_code"] == 0
    assert bb.measure((PY, "-c", code))["exit_code"] == 3


def test_a_container_client_has_no_peak_memory_figure():
    assert bb.measure((PY, "-c", "pass"), container=True)["peak_rss_bytes"] is None


def test_every_run_is_kept_with_backend_rows_repeat_and_telemetry_state():
    record = bb.run([_spec("pass", 5, "a", "on"), _spec("pass", 7, "b", "off")], repeats=2)
    assert record["repeats"] == 2
    keys = [(r["backend"], r["rows"], r["repeat"], r["telemetry"]) for r in record["runs"]]
    assert keys == [("a", 5, 1, "on"), ("a", 5, 2, "on"), ("b", 7, 1, "off"), ("b", 7, 2, "off")]
    assert all({"wall_s", "peak_rss_bytes", "exit_code"} <= set(r) for r in record["runs"])


def test_the_hardware_and_the_named_versions_are_recorded_once():
    record = bb.run([_spec("pass")], repeats=1, versions={"duckdb": "2.0.1"})
    machine = record["hardware"]
    assert machine["versions"] == {"duckdb": "2.0.1"}
    assert machine["cpu_count"] >= 1 and machine["memory_bytes"] > 0
    assert machine["python"].count(".") == 2 and machine["platform"] and machine["machine"]


def test_unusable_requests_are_refused():
    with pytest.raises(ValueError, match="^telemetry must be one of on, off; got 'maybe'$"):
        bb.Spec("x", 1, ("true",), "maybe")
    with pytest.raises(ValueError, match="^rows must be positive$"):
        bb.Spec("x", 0, ("true",))
    with pytest.raises(ValueError, match="^repeats must be at least 1$"):
        bb.run([], repeats=0)


def test_the_summary_takes_the_median_per_group_and_leaves_failed_runs_out():
    record = {
        "runs": [
            {
                "backend": "a",
                "rows": 1,
                "telemetry": "off",
                "wall_s": 1.0,
                "peak_rss_bytes": 10,
                "exit_code": 0,
            },
            {
                "backend": "a",
                "rows": 1,
                "telemetry": "off",
                "wall_s": 3.0,
                "peak_rss_bytes": 30,
                "exit_code": 0,
            },
            {
                "backend": "a",
                "rows": 1,
                "telemetry": "off",
                "wall_s": 99.0,
                "peak_rss_bytes": 999,
                "exit_code": 1,
            },
            {
                "backend": "a",
                "rows": 1,
                "telemetry": "on",
                "wall_s": 2.0,
                "peak_rss_bytes": 20,
                "exit_code": 0,
            },
            {
                "backend": "b",
                "rows": 1,
                "telemetry": "off",
                "wall_s": 5.0,
                "peak_rss_bytes": None,
                "exit_code": 0,
            },
            {
                "backend": "c",
                "rows": 1,
                "telemetry": "off",
                "wall_s": 1.0,
                "peak_rss_bytes": 1,
                "exit_code": 2,
            },
        ]
    }
    rows = bb.summary(record)
    assert rows == [
        {
            "backend": "a",
            "rows": 1,
            "telemetry": "off",
            "runs": 3,
            "failed": 1,
            "median_wall_s": 2.0,
            "median_peak_rss_bytes": 20.0,
        },
        {
            "backend": "a",
            "rows": 1,
            "telemetry": "on",
            "runs": 1,
            "failed": 0,
            "median_wall_s": 2.0,
            "median_peak_rss_bytes": 20,
        },
        {
            "backend": "b",
            "rows": 1,
            "telemetry": "off",
            "runs": 1,
            "failed": 0,
            "median_wall_s": 5.0,
            "median_peak_rss_bytes": None,
        },
        {
            "backend": "c",
            "rows": 1,
            "telemetry": "off",
            "runs": 1,
            "failed": 1,
            "median_wall_s": None,
            "median_peak_rss_bytes": None,
        },
    ]


def test_the_command_line_writes_the_record_and_fails_when_a_run_fails(tmp_path, monkeypatch):
    out = tmp_path / "bench.json"
    monkeypatch.setattr(
        bb,
        "measure",
        lambda command, env=None, container=False: {
            "wall_s": 1.0,
            "peak_rss_bytes": 5,
            "exit_code": 0,
        },
    )
    assert bb.main(["--output", str(out), "--repeats", "2", "--rows", "10", "20"]) == 0
    record = json.loads(out.read_text())
    assert record["repeats"] == 2 and len(record["runs"]) == 4
    assert [r["rows"] for r in record["runs"]] == [10, 10, 20, 20]
    assert {s["telemetry"] for s in record["summary"]} == {"off"}
    assert out.read_text() == json.dumps(record, indent=1, sort_keys=True) + "\n"
    monkeypatch.setattr(
        bb,
        "measure",
        lambda command, env=None, container=False: {
            "wall_s": 1.0,
            "peak_rss_bytes": 5,
            "exit_code": 1,
        },
    )
    assert bb.main(["--output", str(out), "--rows", "10", "--telemetry", "on"]) == 1
    assert {r["telemetry"] for r in json.loads(out.read_text())["runs"]} == {"on"}


def test_the_unit_of_the_peak_memory_follows_the_platform(monkeypatch):
    monkeypatch.setattr(bb.sys, "platform", "darwin")
    assert bb._to_bytes(2048) == 2048
    monkeypatch.setattr(bb.sys, "platform", "linux")
    assert bb._to_bytes(2048) == 2048 * 1024


def test_a_single_row_is_a_valid_size_and_total_memory_is_pages_times_page_size(monkeypatch):
    assert bb.Spec("x", 1, ("true",)).rows == 1
    sizes = {"SC_PAGE_SIZE": 4096, "SC_PHYS_PAGES": 1000}
    monkeypatch.setattr(bb.os, "sysconf", lambda name: sizes[name])
    assert bb._total_memory() == 4096 * 1000
    monkeypatch.setattr(bb.os, "sysconf", lambda name: (_ for _ in ()).throw(ValueError()))
    assert bb._total_memory() is None


def test_run_hands_the_environment_and_the_container_flag_of_each_spec_to_measure(monkeypatch):
    seen = []

    def measure(command, env=None, container=False):
        seen.append((command, env, container))
        return {"wall_s": 0.0, "peak_rss_bytes": None, "exit_code": 0}

    monkeypatch.setattr(bb, "measure", measure)
    bb.run([bb.Spec("s", 3, ("cmd", "a"), "on", {"K": "v"}, True)], repeats=1)
    assert seen == [(("cmd", "a"), {"K": "v"}, True)]


def test_the_spark_specs_prepare_the_raw_stage_and_run_the_container_with_a_memory_limit(
    tmp_path, monkeypatch
):
    calls = []

    class Done:
        returncode = 0

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        Path(command[command.index("--out") + 1]).mkdir(parents=True)  # what elt_duckdb writes
        return Done()

    monkeypatch.setattr(bb.subprocess, "run", fake_run)
    here = Path("/repo/research")
    specs = bb._spark_specs(here, tmp_path, [100, 200], "py", "on")
    assert [(s.backend, s.rows, s.telemetry, s.container) for s in specs] == [
        ("spark", 100, "on", True),
        ("spark", 200, "on", True),
    ]
    prepare = calls[0][0]
    assert prepare == [
        "py",
        "/repo/research/elt_duckdb.py",
        "--out",
        str(tmp_path / "spark-100" / "elt"),
        "--rows",
        "100",
    ]
    assert calls[0][1] == {"capture_output": True, "check": False}
    command = specs[0].command
    assert command[:5] == ("docker", "run", "--rm", "--memory", "2g")
    assert f"{tmp_path / 'spark-100'}:/data" in command and "/repo:/repo:ro" in "".join(command)
    assert (
        command[-1]
        == "cd /repo/research && python spark_elt.py --elt-out /data/elt --out /data/out-100"
    )


def test_a_failed_preparation_of_the_raw_stage_stops_the_spark_runs(tmp_path, monkeypatch):
    class Done:
        returncode = 1

    monkeypatch.setattr(bb.subprocess, "run", lambda command, **kwargs: Done())
    with pytest.raises(RuntimeError, match="^cannot prepare the raw stage for 100 rows$"):
        bb._spark_specs(Path("/repo/research"), tmp_path, [100], "py", "off")


def test_the_command_line_adds_the_spark_runs_only_when_asked(tmp_path, monkeypatch):
    monkeypatch.setattr(
        bb,
        "measure",
        lambda command, env=None, container=False: {
            "wall_s": 1.0,
            "peak_rss_bytes": None if container else 5,
            "exit_code": 0,
        },
    )
    monkeypatch.setattr(
        bb,
        "_spark_specs",
        lambda here, work, rows, python, telemetry: [
            bb.Spec("spark", rows[0], ("docker",), telemetry, container=True)
        ],
    )
    out = tmp_path / "b.json"
    assert bb.main(["--output", str(out), "--rows", "10"]) == 0
    assert {r["backend"] for r in json.loads(out.read_text())["runs"]} == {"duckdb"}
    assert bb.main(["--output", str(out), "--rows", "10", "--spark"]) == 0
    assert {r["backend"] for r in json.loads(out.read_text())["runs"]} == {"duckdb", "spark"}


def test_the_wall_time_covers_the_command_and_is_rounded_to_four_decimals():
    result = bb.measure((PY, "-c", "import time; time.sleep(0.3)"))
    assert 0.3 <= result["wall_s"] < 5 and result["wall_s"] == round(result["wall_s"], 4)


def test_a_large_parent_does_not_inflate_the_figure_of_a_small_command():
    parent = bytearray(400_000_000)  # the measuring process is big while the command is small
    parent[::4096] = b"x" * len(parent[::4096])  # touch the pages so they are resident
    small = bb.measure((PY, "-c", "pass"))["peak_rss_bytes"]
    assert small < 200_000_000


def test_the_command_and_the_environment_reach_the_child_through_the_launcher(monkeypatch):
    seen = {}
    real = bb.subprocess.run

    def run(command, **kwargs):
        seen["command"] = command
        return real(command, **kwargs)

    monkeypatch.setattr(bb.subprocess, "run", run)
    bb.measure((PY, "-c", "pass"), {"BENCH_X": "1"})
    assert seen["command"][:3] == [PY, "-c", bb.LAUNCHER]
    assert json.loads(seen["command"][3]) == [PY, "-c", "pass"]
    assert json.loads(seen["command"][4])["BENCH_X"] == "1" and "PATH" in json.loads(
        seen["command"][4]
    )


def _capture_specs(monkeypatch, argv, tmp_path):
    captured = {}

    def run(specs, repeats, versions=None):
        captured.update(specs=specs, repeats=repeats)
        return {"hardware": {}, "repeats": repeats, "runs": []}

    monkeypatch.setattr(bb, "run", run)
    assert bb.main(["--output", str(tmp_path / "o.json"), *argv]) == 0
    return captured


def test_the_defaults_are_three_repeats_three_sizes_off_and_the_current_python(
    tmp_path, monkeypatch
):
    captured = _capture_specs(monkeypatch, [], tmp_path)
    assert captured["repeats"] == 3
    assert [s.rows for s in captured["specs"]] == [1000, 10000, 100000]
    assert {s.telemetry for s in captured["specs"]} == {"off"}
    assert {s.command[0] for s in captured["specs"]} == {sys.executable}


def test_the_duckdb_command_writes_each_size_to_a_work_directory_next_to_the_output(
    tmp_path, monkeypatch
):
    captured = _capture_specs(
        monkeypatch, ["--rows", "7", "--duckdb-python", "py", "--telemetry", "on"], tmp_path
    )
    (spec,) = captured["specs"]
    here = Path(bb.__file__).resolve().parent
    assert spec.command == (
        "py",
        str(here / "elt_duckdb.py"),
        "--out",
        str(tmp_path / "o.work" / "duckdb-7"),
        "--rows",
        "7",
    )
    assert (spec.backend, spec.rows, spec.telemetry) == ("duckdb", 7, "on")


def test_the_output_path_is_required(monkeypatch):
    with pytest.raises(SystemExit):
        bb.main([])


def test_the_spark_command_is_exactly_the_documented_container_run(tmp_path, monkeypatch):
    class Done:
        returncode = 0

    def fake_run(command, **kwargs):
        Path(command[command.index("--out") + 1]).mkdir(parents=True)
        return Done()

    monkeypatch.setattr(bb.subprocess, "run", fake_run)
    (spec,) = bb._spark_specs(Path("/r/research"), tmp_path, [100], "py", "off")
    assert spec.command == (
        "docker",
        "run",
        "--rm",
        "--memory",
        "2g",
        "-v",
        "/r:/repo:ro",
        "-v",
        f"{tmp_path / 'spark-100'}:/data",
        "etl-platform-etl:latest",
        "sh",
        "-c",
        "cd /repo/research && python spark_elt.py --elt-out /data/elt --out /data/out-100",
    )
    assert (tmp_path / "spark-100").stat().st_mode & 0o777 == 0o777
