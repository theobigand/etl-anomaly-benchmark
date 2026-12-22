"""The PostgreSQL engine and the arrangements against a real server (#332); needs PG_DSN."""

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

pytest.importorskip("duckdb")
pytest.importorskip("psycopg")
pytest.importorskip("pyspark")

import engine_workloads as ew  # noqa: E402

DSN = os.environ.get("PG_DSN")
if not DSN:
    pytest.skip("PG_DSN is not set", allow_module_level=True)


def result(name, family, data):
    engine = ew.engine(name, data, DSN)
    found = set()
    for _ in range(2):
        engine.load(family)
        found.add(ew.digest(engine.process(family)))
    engine.close()
    (digest,) = found
    return digest


@pytest.mark.parametrize("family", [f for f in ew.FAMILIES if f != ew.SPLIT])
def test_postgres_gives_the_same_result_as_duckdb(tmp_path, family):
    data = ew.generate(tmp_path, family, 3000, 1)
    assert result("postgres", family, data) == result("duckdb", family, data)


def test_the_three_arrangements_give_one_result(tmp_path):
    data = ew.generate(tmp_path, ew.SPLIT, 5000, 1)
    assert len({result(name, ew.SPLIT, data) for name in ew.ARRANGEMENTS}) == 1


def test_spark_gives_the_same_result_as_duckdb_in_every_family(tmp_path):
    for family in (f for f in ew.FAMILIES if f != ew.SPLIT):
        data = ew.generate(tmp_path, family, 500, 1)
        assert result("spark", family, data) == result("duckdb", family, data), family
