"""Import the research scripts under their package names.

The scripts import each other, and these tests import them, by flat name
(``import multi_schema``). Mutation testing identifies a function by its
module path, so a flat import hides the test from ``research.multi_schema``.
This finder serves every flat name from the package module so that one module
object exists per script and a mutant is attributed to the tests that run it.
"""

from __future__ import annotations

import importlib
import importlib.abc
import importlib.util
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NAMES = frozenset(path.stem for path in (ROOT / "research").glob("*.py"))

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class _PackageModule(importlib.abc.Loader):
    def create_module(self, spec):
        return importlib.import_module(f"research.{spec.name}")

    def exec_module(self, module):
        return None


class _FlatNames(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if path is None and fullname in NAMES:
            return importlib.util.spec_from_loader(fullname, _PackageModule())
        return None


if not any(isinstance(finder, _FlatNames) for finder in sys.meta_path):
    sys.meta_path.insert(0, _FlatNames())

# These modules need PyTorch at import time; jobs that install without it skip them.
collect_ignore = (
    []
    if importlib.util.find_spec("torch") is not None
    else ["test_deep_typed.py", "test_lstm_detector.py", "test_lstm_pilot.py"]
)


# Tests that need an optional platform dependency (not in the scientific lock) are not
# collected where it is missing, so the FAST gate never counts a skip. `make verify-platform`
# sets PLATFORM_REQUIRE=1 in a job that installs the dependency: there a missing package is an
# error, never a silent skip.
PLATFORM_TESTS = {
    "test_elt_duckdb.py": ("duckdb",),
    "test_telemetry_jobs.py": ("duckdb",),
    "test_connectors.py": ("duckdb", "pyarrow"),
    "test_event_stream.py": ("duckdb",),
    "test_event_stream_live.py": ("duckdb", "kafka"),
    "test_engine_comparison.py": ("duckdb", "pyarrow"),
    "test_engine_comparison_live.py": ("duckdb", "pyarrow", "psycopg"),
    "test_engine_comparison_spark.py": ("duckdb", "pyarrow", "pyspark"),
    "test_connector_postgres_live.py": ("duckdb", "pyarrow", "psycopg"),
    "test_elt_warehouse_metrics.py": ("duckdb",),
    "test_elt_warehouse.py": ("duckdb", "pyarrow"),
    "test_dbt_warehouse.py": ("duckdb", "DBT_BIN"),
    "test_dbt_integration.py": ("duckdb", "DBT_BIN"),  # a package, or an environment variable
    "test_operational_models.py": ("duckdb",),
    "test_pg_relational_live.py": ("psycopg", "PG_DSN"),
    "test_scenario.py": ("duckdb", "pyarrow"),
    "test_scenario_failures.py": ("duckdb", "pyarrow"),
    "test_scenario_records.py": ("duckdb", "pyarrow", "psycopg"),
    "test_scenario_pg_live.py": ("psycopg", "PG_DSN"),
}


def _missing(requirement: str) -> bool:
    if requirement.isupper():
        return not os.environ.get(requirement)
    return importlib.util.find_spec(requirement) is None


collect_ignore += [
    name
    for name, requirements in PLATFORM_TESTS.items()
    if os.environ.get("PLATFORM_REQUIRE") != "1" and any(_missing(r) for r in requirements)
]
