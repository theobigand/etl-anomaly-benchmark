"""The engine comparison (#332): equal results, the stop rule, resumable records and the summary."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

pytest.importorskip("duckdb")

import engine_comparison as ec  # noqa: E402
import engine_workloads as ew  # noqa: E402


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
