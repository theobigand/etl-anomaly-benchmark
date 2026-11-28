"""PostgreSQL relational experiment: rules that need no server (#145); live tests are apart."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import obs_failures  # noqa: E402
import pg_relational as pg  # noqa: E402


@pytest.mark.parametrize("name", ["etl_src_ab12", "etl_copy_ab12", "etl_x", "etl_" + "a" * 40])
def test_a_disposable_name_is_accepted(name):
    assert pg.check_name(name) == name


@pytest.mark.parametrize(
    "name",
    [
        "postgres",
        "etl",
        "etl_",
        "ETL_x",
        "etl_x;drop",
        'etl_x"',
        "etl_" + "a" * 41,
        "my_etl_x",
        "etl_x y",
    ],
)
def test_any_other_name_is_refused(name):
    with pytest.raises(pg.IsolationError, match="is not a disposable database name"):
        pg.check_name(name)


def test_a_fault_runs_only_on_an_isolated_copy_never_on_the_source():
    with pytest.raises(pg.IsolationError, match="runs only on an isolated copy"):
        pg.inject(object(), "etl_src_ab12", "etl_src_ab12", 1, 1)  # a source name
    with pytest.raises(pg.IsolationError, match="runs only on an isolated copy"):
        pg.inject(object(), "etl_copy_ab12", "etl_copy_ab12", 1, 1)  # the copy cannot be the source
    with pytest.raises(pg.IsolationError, match="not a disposable database name"):
        pg.inject(object(), "production", "etl_src_ab12", 1, 1)


def test_creating_or_dropping_a_database_checks_the_name_first():
    class Admin:
        def execute(self, *args):
            raise AssertionError("no statement may run for an undisposable name")

    for call in (
        lambda: pg.create_database(Admin(), "postgres"),
        lambda: pg.drop_database(Admin(), "postgres"),
    ):
        with pytest.raises(pg.IsolationError):
            call()
    with pytest.raises(pg.IsolationError):
        pg.create_database(Admin(), "etl_ok", template="postgres")


def test_without_psycopg_the_failure_is_a_permanent_infrastructure_one(monkeypatch):
    monkeypatch.setitem(sys.modules, "psycopg", None)
    with pytest.raises(pg.PgUnavailable) as error:
        pg.connect("postgresql://x")
    assert str(error.value) == (
        "psycopg is not installed; install the optional group: pip install --group postgres"
    )
    assert obs_failures.classify(error.value) == ("infrastructure", False)


def test_the_fixture_has_two_natural_orphans_and_is_deterministic():
    parents, children = pg.fixture(3)
    assert parents == list(range(1, 21)) and len(children) == 60
    assert children[:2] == [900, 901] and all(1 <= c <= 20 for c in children[2:])
    assert pg.fixture(3) == (parents, children) and pg.fixture(4)[1] != children


def test_the_command_line_needs_a_connection_string(monkeypatch):
    monkeypatch.delenv("PG_DSN", raising=False)
    with pytest.raises(SystemExit) as error:
        pg.main([])
    assert str(error.value) == "set PG_DSN to a connection string for an administrative database"


def test_the_command_line_runs_the_experiment_and_prints_the_sorted_report(monkeypatch, capsys):
    seen = []

    def experiment(dsn, seed, faults):
        seen.append((dsn, seed, faults))
        return {"b": 1, "a": {"z": 2}}

    monkeypatch.setattr(pg, "experiment", experiment)
    monkeypatch.setenv("PG_DSN", "postgresql://example/admin")
    assert pg.main([]) == 0
    assert capsys.readouterr().out == '{\n "a": {\n  "z": 2\n },\n "b": 1\n}\n'
    assert pg.main(["--seed", "3", "--faults", "7"]) == 0
    assert seen == [("postgresql://example/admin", 0, 5), ("postgresql://example/admin", 3, 7)]
    with pytest.raises(SystemExit):
        pg.main(["--seed", "x"])


def test_a_failure_of_the_experiment_becomes_the_exit_code_of_its_class(monkeypatch, caplog):
    def experiment(dsn, seed, faults):
        raise pg.PgUnavailable("cannot connect to PostgreSQL: OperationalError")

    monkeypatch.setattr(pg, "experiment", experiment)
    monkeypatch.setenv("PG_DSN", "postgresql://example/admin")
    caplog.set_level("INFO", logger="etl.pg_relational")
    assert pg.main([]) == obs_failures.CLASSES["infrastructure"]["exit_code"]
    failed = [r for r in caplog.records if r.name == "etl.pg_relational"]
    assert [(r.getMessage(), r.stage) for r in failed] == [("run.failed", "pg_relational")]
