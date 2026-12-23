"""The engine comparison (#332): equal results, the stop rule, resumable records and the summary."""

import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

pytest.importorskip("duckdb")

import engine_comparison as ec  # noqa: E402
import engine_workloads as ew  # noqa: E402


@pytest.fixture(autouse=True)
def plenty_of_disk(monkeypatch):
    # the stop rule reads the free space of the output volume; tests must not depend on it
    monkeypatch.setattr(ec.shutil, "disk_usage", lambda p: SimpleNamespace(free=1e12))


@pytest.mark.parametrize("family", [f for f in ew.FAMILIES if f != ew.SPLIT])
def test_pandas_and_duckdb_give_the_same_result_twice(tmp_path, family):
    data = ew.generate(tmp_path, family, 3000, 1)
    found = set()
    for name in ("pandas", "duckdb"):
        engine = ew.engine(name, data, None)
        for _ in range(2):
            engine.load(family)
            found.add(ew.digest(engine.process(family)))
        engine.close()
    assert len(found) == 1


def test_data_is_reproducible_and_a_seed_changes_it(tmp_path):
    def result(root, seed):
        engine = ew.engine("duckdb", ew.generate(root, "large_join", 2000, seed), None)
        engine.load("large_join")
        return ew.digest(engine.process("large_join"))

    assert result(tmp_path / "a", 1) == result(tmp_path / "b", 1) != result(tmp_path / "a", 2)


def test_a_result_must_be_integers_and_ignores_row_order():
    assert ew.digest([[2, "b"], [1, None]]) == ew.digest([[1.0, None], [2, "b"]])
    with pytest.raises(ValueError, match="not an integer"):
        ew.digest([[0.5]])


def test_a_server_engine_needs_a_dsn(tmp_path):
    with pytest.raises(ValueError, match="DSN"):
        ew.engine("postgres", tmp_path, None)


def test_a_child_reports_both_passes(tmp_path):
    record = ec.child("duckdb", "upsert", ew.generate(tmp_path, "upsert", 1000, 1), None)
    assert set(record) >= {"start_s", "cold", "warm", "digest"}
    assert record["warm"]["process_s"] > 0


def test_the_stop_rule():
    assert ec.next_tier_allowed([1.0], 2, 100) is None
    assert "two engines" in ec.next_tier_allowed([1.0], 1, 100)
    assert "budget" in ec.next_tier_allowed([ec.BUDGET_S / 10 + 1], 2, 100)
    assert "disk" in ec.next_tier_allowed([1.0], 2, ec.FREE_GB - 1)


def fake(results):
    def execute(name, family, data):
        status, digest, wall = results(name, int(data.name.split("_")[-2]))
        phases = {"load_s": 1.0, "process_s": wall}
        return {"status": status, "digest": digest, "wall_s": wall, "start_s": 1.0,
                "cold": phases, "warm": phases, "warm_peak_bytes": 2e6}  # fmt: skip

    return execute


def test_a_failing_engine_leaves_and_the_records_are_not_repeated(tmp_path):
    calls = []

    def results(name, rows):
        calls.append((name, rows))
        failed = name == "spark" and rows == 200
        return ("out_of_memory" if failed else "ok"), "d", 2.0

    reason = ec.run_family("window", tmp_path, 1, (100, 200, 400), 2, fake(results))
    assert reason == "every listed tier ran"
    assert ("spark", 400) not in calls and ("duckdb", 400) in calls
    assert calls.count(("spark", 200)) == 1 and calls.count(("duckdb", 100)) == 3
    before = len(calls)
    ec.run_family("window", tmp_path, 1, (100, 200, 400), 2, fake(results))
    assert len(calls) == before
    rows = ec.summarise((tmp_path / "runs.jsonl").read_text().splitlines())
    spark = next(r for r in rows if r["engine"] == "spark" and r["rows"] == 200)
    assert spark == {"family": "window", "rows": 200, "seed": 1, "engine": "spark", "repeats": 0,
                     "failures": ["out_of_memory"]}  # fmt: skip
    duck = next(r for r in rows if r["engine"] == "duckdb" and r["rows"] == 100)
    assert (duck["repeats"], duck["warm_s"], duck["cold_s"], duck["peak_mb"]) == (2, 3.0, 4.0, 2.0)
    first = json.loads((tmp_path / "runs.jsonl").read_text().splitlines()[0])
    assert first["repeat"] == 0 and {"load_average", "ac_power", "free_gb"} <= set(first["machine"])


def test_engines_that_disagree_are_never_timed(tmp_path):
    seen = []

    def results(name, rows):
        seen.append(name)
        return "ok", name, 1.0

    with pytest.raises(ValueError, match="disagree"):
        ec.run_family("window", tmp_path, 1, (100,), 5, fake(results))
    assert len(seen) == len(ew.ENGINES)


class Docker:
    """Records docker commands and answers them from a script of (prefix, returncode, stdout)."""

    def __init__(self, monkeypatch, answers=()):
        self.calls, self.answers = [], list(answers)
        monkeypatch.setattr(ec, "_docker", self)

    def __call__(self, *args, timeout=None):
        self.calls.append((args, timeout))
        for index, (prefix, code, out) in enumerate(self.answers):
            if args[: len(prefix)] == prefix:
                if isinstance(code, BaseException):
                    del self.answers[index]
                    raise code
                del self.answers[index]
                return subprocess.CompletedProcess(args, code, out, "")
        return subprocess.CompletedProcess(args, 0, "", "")


def client(name, data, network, extra=()):
    return (
        "run", "--name", "etl-engines-client", "--network", network,
        "--cpus", "4", "--memory", "4g", "--memory-swap", "4g", "--hostname", "localhost",
        "-e", "SPARK_LOCAL_IP=127.0.0.1", "--tmpfs", "/tmp:size=1g,exec",
        "-v", f"{ec.ROOT}:/repo:ro", "-v", f"{data.resolve()}:/data:ro",
        "etl-engines:latest", "python", "/repo/research/engine_comparison.py", "child", name,
        "window", "/data", *extra,
    )  # fmt: skip


def test_an_in_process_engine_runs_in_one_isolated_container(monkeypatch, tmp_path):
    docker = Docker(monkeypatch, [(("run",), 0, 'noise\n{"digest": "d"}\n')])
    monkeypatch.setattr(ec.time, "perf_counter", iter([10.0, 12.5]).__next__)
    record = ec.attempt("duckdb", "window", tmp_path)
    assert record == {"status": "ok", "digest": "d", "wall_s": 2.5}
    remove = ("rm", "-f", "etl-engines-client")
    assert docker.calls == [
        (remove, None),
        (client("duckdb", tmp_path, "none"), 300),
        (remove, None),
    ]


def test_a_server_engine_gets_a_server_and_its_peak_and_leaves_no_volume(monkeypatch, tmp_path):
    docker = Docker(
        monkeypatch,
        [
            (("exec", "etl-engines-pg", "pg_isready"), 1, ""),
            (("run", "--name"), 0, '{"digest": "d"}'),
            (("exec", "etl-engines-pg", "cat"), 0, "123\n"),
        ],
    )
    naps = []
    monkeypatch.setattr(ec.time, "sleep", naps.append)
    record = ec.attempt("elt", "window", tmp_path)
    assert (record["server_peak_bytes"], record["status"], naps) == (123, "ok", [0.5])
    drop = ("rm", "-f", "-v", "etl-engines-pg")
    ready = ("exec", "etl-engines-pg", "pg_isready", "-h", "127.0.0.1", "-U", "postgres")
    server = (
        "run", "-d", "--name", "etl-engines-pg", "--network", "etl-engines", "--cpus", "4",
        "--memory", "4g", "--memory-swap", "4g", "--shm-size", "1g",
        "-e", "POSTGRES_PASSWORD=throwaway", "postgres:18.7", "-c", "shared_buffers=1GB",
    )  # fmt: skip
    remove = ("rm", "-f", "etl-engines-client")
    dsn = "postgresql://postgres:throwaway@etl-engines-pg:5432/postgres"
    assert [c for c, _ in docker.calls] == [
        drop,
        server,
        ready,
        ready,
        remove,
        client("elt", tmp_path, "etl-engines", ("--dsn", dsn)),
        ("exec", "etl-engines-pg", "cat", "/sys/fs/cgroup/memory.peak"),
        remove,
        drop,
    ]


def test_a_server_that_does_not_start_is_an_error(monkeypatch):
    Docker(monkeypatch, [(("run",), 1, "")])
    with pytest.raises(RuntimeError, match="^$"):
        ec.server_up()
    Docker(monkeypatch, [(("exec",), 1, "")] * 120)
    monkeypatch.setattr(ec.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError, match="^the PostgreSQL server did not start$"):
        ec.server_up()


@pytest.mark.parametrize(
    ("answers", "status", "error"),
    [
        ([(("run",), 137, "")], "out_of_memory", "exit 137"),
        ([(("run",), 1, "a\nboom\n"), (("inspect",), 0, "true\n")], "out_of_memory", "boom"),
        ([(("run",), 1, "a\nboom\n"), (("inspect",), 0, "false\n")], "failed", "boom"),
        ([(("run",), 2, "x" * 400)], "failed", "x" * 300),
        ([(("run",), subprocess.TimeoutExpired("d", 1), "")], "timeout", "over 300 s"),
    ],
)
def test_a_failed_container_is_a_record(monkeypatch, tmp_path, answers, status, error):
    docker = Docker(monkeypatch, answers)
    record = ec.attempt("duckdb", "window", tmp_path)
    assert (record["status"], record["error"]) == (status, error)
    assert docker.calls[-1][0] == ("rm", "-f", "etl-engines-client")


def test_the_image_pins_the_engines_to_the_installed_versions(monkeypatch):
    docker = Docker(monkeypatch)
    monkeypatch.setattr(ec, "_version", lambda name: f"{name}-v")
    ec.build_image()
    packages = (
        "duckdb==2.0.1 pyspark==4.3.0 psycopg[binary]==3.3.9 "
        "pandas==pandas-v pyarrow==pyarrow-v numpy==numpy-v"
    )
    assert docker.calls == [
        (
            ("build", "-t", "etl-engines:latest", "-f", str(ec.ROOT / "platform/tools.Dockerfile"),
             "--build-arg", f"PACKAGES={packages}", "--build-arg", "JAVA=yes",
             str(ec.ROOT / "platform")),
            None,
        )
    ]  # fmt: skip
    Docker(monkeypatch, [(("build",), 1, "")])
    with pytest.raises(RuntimeError):
        ec.build_image()


def test_installed_versions_and_the_docker_call_are_passed_through(monkeypatch):
    import duckdb

    assert ec._version("duckdb") == duckdb.__version__
    seen = []
    monkeypatch.setattr(ec.subprocess, "run", lambda *a, **k: seen.append((a, k)) or "r")
    assert ec._docker("ps", "-a", timeout=3) == "r"
    assert seen == [
        ((["docker", "ps", "-a"],), {"capture_output": True, "text": True, "timeout": 3})
    ]


def test_the_machine_state_reports_load_power_and_disk(monkeypatch, tmp_path):
    seen = []

    def run(command, **kwargs):
        seen.append((command, kwargs))
        return SimpleNamespace(stdout="Now drawing from 'AC Power'")

    monkeypatch.setattr(ec.subprocess, "run", run)
    monkeypatch.setattr(ec.shutil, "which", lambda name: name if name == "pmset" else None)
    monkeypatch.setattr(ec.os, "getloadavg", lambda: (1.234, 2.0, 3.0))
    monkeypatch.setattr(ec.shutil, "disk_usage", lambda p: SimpleNamespace(free=21_250_000_000))
    monkeypatch.setattr(ec.time, "strftime", lambda text: text)
    assert ec.machine_state(tmp_path) == {
        "time": "%Y-%m-%dT%H:%M:%S%z",
        "load_average": [1.23, 2.0, 3.0],
        "ac_power": True,
        "free_gb": 21.2,
    }
    assert seen == [(["pmset", "-g", "batt"], {"capture_output": True, "text": True})]
    monkeypatch.setattr(ec.shutil, "which", lambda name: None)
    assert ec.machine_state(tmp_path)["ac_power"] is None and len(seen) == 1


def test_the_peak_is_read_from_the_container_when_there_is_one(monkeypatch, tmp_path):
    monkeypatch.setattr(ec, "PEAK", tmp_path / "memory.peak")
    assert ec.peak_bytes() is None
    (tmp_path / "memory.peak").write_text("42\n")
    assert ec.peak_bytes() == 42


def test_a_child_times_each_phase_of_both_passes(monkeypatch, tmp_path):
    steps = []

    class Fake:
        rows = [[[1]], [[1]]]

        def load(self, family):
            steps.append(("load", family))

        def process(self, family):
            steps.append(("process", family))
            return self.rows.pop(0)

        def close(self):
            steps.append(("close",))

    monkeypatch.setattr(ec.ew, "engine", lambda *a: steps.append(a) or Fake())
    ticks = iter([1.0, 3.0, 10.0, 11.0, 14.0, 20.0, 22.0, 27.0])
    monkeypatch.setattr(ec.time, "perf_counter", ticks.__next__)
    monkeypatch.setattr(ec, "peak_bytes", iter([5, 9]).__next__)
    assert ec.child("e", "f", tmp_path, "dsn") == {
        "start_s": 2.0,
        "cold": {"load_s": 1.0, "process_s": 3.0},
        "cold_peak_bytes": 5,
        "warm": {"load_s": 2.0, "process_s": 5.0},
        "warm_peak_bytes": 9,
        "digest": ew.digest([[1]]),
    }
    assert steps == [("e", tmp_path, "dsn"), *[("load", "f"), ("process", "f")] * 2, ("close",)]
    Fake.rows = [[[1]], [[2]]]
    monkeypatch.setattr(ec.time, "perf_counter", lambda: 0.0)
    monkeypatch.setattr(ec, "peak_bytes", lambda: 0)
    with pytest.raises(ValueError, match="^the two passes gave different results$"):
        ec.child("e", "f", tmp_path, None)


def test_the_summary_takes_medians_ranges_and_the_server_peak():
    def line(repeat, load, peak, server=None, status="ok"):
        record = {"family": "f", "rows": 1, "seed": 1, "engine": "e", "repeat": repeat,
                  "status": status, "start_s": 1.0, "warm_peak_bytes": peak,
                  "cold": {"load_s": load, "process_s": 1.0},
                  "warm": {"load_s": load, "process_s": 0.5}}  # fmt: skip
        if server:
            record["server_peak_bytes"] = server
        return json.dumps(record)

    rows = ec.summarise(
        [line(0, 100.0, 9e9), line(1, 1.0, 3e6), line(2, 2.0, 1e6), line(3, 6.0, 2e6, 7e6),
         line(4, 0, None, status="timeout")]
    )  # fmt: skip
    assert rows == [
        {"family": "f", "rows": 1, "seed": 1, "engine": "e", "repeats": 3, "failures": ["timeout"],
         "warm_s": 2.5, "warm_s_range": [1.5, 6.5], "warm_process_s": 0.5,
         "warm_process_s_range": [0.5, 0.5], "cold_s": 4.0, "cold_s_range": [3.0, 8.0],
         "peak_mb": 3.0, "peak_mb_range": [1.0, 7.0]}
    ]  # fmt: skip
    assert ec.summarise([line(1, 1.0, None)])[0]["peak_mb"] == 0


def test_the_command_runs_each_family_and_records_why_it_stopped(monkeypatch, tmp_path, capsys):
    docker = Docker(monkeypatch)
    calls, built = [], []
    monkeypatch.setattr(ec, "build_image", lambda: built.append(1))
    monkeypatch.setattr(ec, "run_family", lambda *a: calls.append(a) or f"why {a[0]}")
    out = tmp_path / "a" / "b"
    given = ["run", "--out", str(out), "--seed", "2", "--families", "window", "nested",
             "--tiers", "5", "6", "--repeats", "3"]  # fmt: skip
    assert ec.main(given) == 0
    assert calls == [(f, out, 2, [5, 6], 3, ec.attempt) for f in ("window", "nested")]
    assert capsys.readouterr().out == "window why window\nnested why nested\n"
    assert (out / "stops.jsonl").read_text().splitlines()[0] == json.dumps(
        {"family": "window", "seed": 2, "stop": "why window"}
    )
    assert [c for c, _ in docker.calls] == [
        ("network", "create", "etl-engines"),
        ("network", "rm", "etl-engines"),
    ]
    calls.clear()
    assert ec.main(["run", "--out", str(out)]) == 0
    assert [c[0] for c in calls] == list(ew.FAMILIES)
    assert calls[0][2:5] == (1, list(ec.TIERS), 5)
    assert len((out / "stops.jsonl").read_text().splitlines()) == 2 + len(ew.FAMILIES)
    capsys.readouterr()
    (out / "runs.jsonl").write_text("")
    assert ec.main(["summary", str(out)]) == 0
    assert capsys.readouterr().out == "[]\n"
    assert built == [1, 1]


def test_the_child_command_and_the_required_arguments(monkeypatch, tmp_path, capsys):
    seen = []
    monkeypatch.setattr(ec, "child", lambda *a: seen.append(a) or {"d": 1})
    assert ec.main(["child", "duckdb", "window", str(tmp_path), "--dsn", "x"]) == 0
    assert ec.main(["child", "duckdb", "window", str(tmp_path)]) == 0
    assert seen == [("duckdb", "window", tmp_path, "x"), ("duckdb", "window", tmp_path, None)]
    assert capsys.readouterr().out == '{"d": 1}\n{"d": 1}\n'
    for missing in ([], ["run"], ["run", "--out", "o", "--families", "nope"]):
        with pytest.raises(SystemExit):
            ec.main(missing)
    monkeypatch.setenv("COLUMNS", "200")
    capsys.readouterr()
    with pytest.raises(SystemExit):
        ec.main(["--help"])
    assert "Run the engine comparison of" in capsys.readouterr().out


def test_the_disk_guard_and_digest_checks_of_a_family(monkeypatch, tmp_path):
    monkeypatch.setattr(ec.shutil, "disk_usage", lambda p: SimpleNamespace(free=1e9))
    monkeypatch.setattr(ec, "machine_state", lambda p: {})
    ok = fake(lambda name, rows: ("ok", "d", 1.0))
    assert ec.run_family("window", tmp_path, 1, (100, 200), 1, ok) == (
        "at 100 rows: free disk under the guard"
    )
    assert not list((tmp_path / "data").iterdir())
    monkeypatch.setattr(ec.shutil, "disk_usage", lambda p: SimpleNamespace(free=1e12))
    seen = []

    def later(name, rows):
        digest = "e" if name in seen else "d"
        seen.append(name)
        return "ok", digest, 1.0

    (tmp_path / "x").mkdir()
    with pytest.raises(ValueError, match="the result changed between runs"):
        ec.run_family("window", tmp_path / "x", 1, (100,), 1, fake(later))


def test_the_disk_guard_is_checked_before_every_attempt(tmp_path, monkeypatch):
    free = iter([1e12, 1e12, 1e9])
    monkeypatch.setattr(ec.shutil, "disk_usage", lambda p: SimpleNamespace(free=next(free, 1e9)))
    monkeypatch.setattr(ec, "machine_state", lambda p: {})
    calls = []

    def execute(name, family, data):
        calls.append(name)
        return {"status": "ok", "digest": "d", "wall_s": 1.0}

    reason = ec.run_family("window", tmp_path, 1, (100,), 3, execute)
    assert reason == "at 100 rows: free disk under the guard"
    assert len(calls) == 2 and not list((tmp_path / "data").iterdir())
