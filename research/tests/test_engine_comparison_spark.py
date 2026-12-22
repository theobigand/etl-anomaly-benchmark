"""Spark against DuckDB in every family (#332). The hosted platform job has no
Spark, as for the other Spark tests; this file runs where pyspark is installed."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

pytest.importorskip("duckdb")
pytest.importorskip("pyspark")

import engine_workloads as ew  # noqa: E402


def result(name, family, data):
    engine = ew.engine(name, data, None)
    engine.load(family)
    found = ew.digest(engine.process(family))
    engine.close()
    return found


def test_spark_gives_the_same_result_as_duckdb_in_every_family(tmp_path):
    for family in (f for f in ew.FAMILIES if f != ew.SPLIT):
        data = ew.generate(tmp_path, family, 500, 1)
        assert result("spark", family, data) == result("duckdb", family, data), family
