"""The Spark mart and the cross-engine equivalence report, with a stand-in session (#144, #150)."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import obs_failures  # noqa: E402
import spark_elt as se  # noqa: E402

REF = [
    {"tier": "basic", "orders": 3, "units": 10, "amount": 100.5},
    {"tier": "plus", "orders": 2, "units": 4, "amount": 50.0},
    {"tier": None, "orders": 1, "units": 2, "amount": 7.25},
]
TYPES = {"tier": "string", "orders": "bigint", "units": "bigint", "amount": "double"}


CALLS: list = []


@pytest.fixture(autouse=True)
def reset_calls():
    CALLS.clear()


class Row(dict):
    def asDict(self):
        return dict(self)


class Frame:
    def __init__(self, rows, dtypes=TYPES):
        self.rows, self.dtypes = rows, list(dtypes.items())
        self.written = None

    def collect(self):
        return [Row(r) for r in self.rows]

    def coalesce(self, n):
        CALLS.append(("coalesce", n))
        return self

    @property
    def write(self):
        return self

    def mode(self, how):
        CALLS.append(("mode", how))
        return self

    def parquet(self, path):
        Path(path).mkdir(parents=True)
        (Path(path) / "part-0.parquet").write_text(json.dumps(self.rows))
        self.written = path

    def createOrReplaceTempView(self, name):
        CALLS.append(("view", name))


class Context:
    applicationId = "local-123"
    master = "local[1]"


class Spark:
    version = "9.9.9"
    sparkContext = Context()

    def __init__(self, mart=None, reference=REF, fail=None):
        self.mart = REF if mart is None else mart
        self.reference, self.fail, self.stopped, self.queries = reference, fail, False, []
        self.mart_frame = None

    @property
    def read(self):
        return self

    def parquet(self, path):
        CALLS.append(("read", path))
        if path.endswith("orders.parquet") and "/raw/" in path:
            return Frame([])
        if path.endswith("orders_by_tier.parquet"):
            return Frame(self.reference)
        return Frame(json.loads((Path(path) / "part-0.parquet").read_text()))

    def sql(self, query):
        self.queries.append(query)
        if self.fail:
            raise self.fail
        frame = Frame(self.mart)
        self.mart_frame = frame
        return frame

    def stop(self):
        self.stopped = True


@pytest.fixture
def logging_setup(monkeypatch):
    """The command line configures the process's logging; record that and keep tests isolated."""
    calls = []
    monkeypatch.setattr(se.obs_logging, "configure", lambda *a, **k: calls.append("configure"))
    monkeypatch.setattr(se.obs_events, "attach", lambda: calls.append("events"))
    monkeypatch.setattr(se.obs_redaction, "attach", lambda: calls.append("redaction"))
    monkeypatch.setattr(se.obs_events, "adopt", lambda: calls.append("adopt"))
    return calls


@pytest.fixture
def elt_out(tmp_path):
    out = tmp_path / "elt"
    (out / "raw").mkdir(parents=True)
    (out / "raw" / "orders.parquet").write_text("x")
    (out / "marts").mkdir()
    (out / "marts" / "orders_by_tier.parquet").write_text("x")
    return out


def test_a_run_writes_the_mart_a_manifest_and_the_equivalence_report(elt_out, tmp_path):
    spark = Spark()
    manifest = se.run_spark(elt_out, tmp_path / "spark", lambda: spark)
    assert manifest["engine"] == {"spark": "9.9.9", "master": "local[1]"}
    assert manifest["application_id"] == "local-123"
    assert manifest["rows"] == 3 and manifest["equivalent"] is True
    assert manifest["result"] == REF and spark.stopped and spark.queries == [se.SQL]
    on_disk = json.loads((tmp_path / "spark" / "spark_manifest.json").read_text())
    assert on_disk == {k: v for k, v in manifest.items() if k != "result"}
    assert len(on_disk["output"]["sha256"]) == 1 and len(on_disk["output"]["sha256"][0]) == 64
    assert on_disk["sql_sha256"] == __import__("hashlib").sha256(se.SQL.encode()).hexdigest()
    report = json.loads((tmp_path / "spark" / "equivalence.json").read_text())
    assert report["equivalent"] is True and report["differences"] == []


def test_a_run_without_a_reference_mart_has_no_equivalence_verdict(elt_out, tmp_path):
    (elt_out / "marts" / "orders_by_tier.parquet").unlink()
    manifest = se.run_spark(elt_out, tmp_path / "spark", lambda: Spark())
    assert manifest["equivalent"] is None
    assert not (tmp_path / "spark" / "equivalence.json").exists()


def test_a_wrong_amount_makes_the_run_report_not_equivalent(elt_out, tmp_path):
    wrong = [{**REF[0], "amount": 101.0}, *REF[1:]]
    manifest = se.run_spark(elt_out, tmp_path / "spark", lambda: Spark(mart=wrong))
    assert manifest["equivalent"] is False


def test_a_failure_leaves_the_application_id_the_error_class_and_a_scrubbed_message(
    elt_out, tmp_path
):
    spark = Spark(fail=RuntimeError("cannot read postgres://bob:s3cret@db/x\nsecond line"))
    with pytest.raises(se.SparkError, match="^Spark stage failed: RuntimeError$"):
        se.run_spark(elt_out, tmp_path / "spark", lambda: spark)
    failure = json.loads((tmp_path / "spark" / "spark_failure.json").read_text())
    assert failure["application_id"] == "local-123" and failure["error_class"] == "RuntimeError"
    assert "s3cret" not in failure["message"] and "second line" not in failure["message"]
    assert spark.stopped
    assert not (tmp_path / "spark.partial").exists() and not (tmp_path / "spark" / "mart").exists()


def test_a_failure_message_is_bounded(elt_out, tmp_path):
    with pytest.raises(se.SparkError):
        se.run_spark(elt_out, tmp_path / "s", lambda: Spark(fail=RuntimeError("x" * 1000)))
    assert len(json.loads((tmp_path / "s" / "spark_failure.json").read_text())["message"]) == 300


def test_an_empty_error_message_is_recorded_as_empty(elt_out, tmp_path):
    with pytest.raises(se.SparkError):
        se.run_spark(elt_out, tmp_path / "s", lambda: Spark(fail=RuntimeError()))
    assert json.loads((tmp_path / "s" / "spark_failure.json").read_text())["message"] == ""


def test_a_missing_raw_stage_and_an_archived_output_are_refused(tmp_path):
    with pytest.raises(se.SparkError, match="holds no raw stage; run elt_duckdb first"):
        se.run_spark(tmp_path, tmp_path / "out", lambda: Spark())
    with pytest.raises(se.elt_duckdb.ArchivedPathError):
        se.run_spark(
            tmp_path, se.elt_duckdb.ROOT / "verification" / "evidence" / "s", lambda: Spark()
        )


def test_a_second_run_replaces_the_first(elt_out, tmp_path):
    se.run_spark(elt_out, tmp_path / "spark", lambda: Spark())
    (tmp_path / "spark" / "stale.txt").write_text("x")
    se.run_spark(elt_out, tmp_path / "spark", lambda: Spark())
    assert not (tmp_path / "spark" / "stale.txt").exists()


def test_the_same_marts_are_equivalent_without_any_difference():
    report = se.compare(REF, REF, TYPES, TYPES)
    assert report == {
        "equivalent": True,
        "tolerances": {"amount_relative": 1e-09, "orders": "exact", "units": "exact"},
        "differences": [],
    }


def test_a_different_null_group_position_is_recorded_and_accepted():
    moved = [REF[2], REF[0], REF[1]]
    report = se.compare(REF, moved, TYPES, TYPES)
    assert report["equivalent"] is True
    (difference,) = report["differences"]
    assert difference == {
        "kind": "ordering",
        "accepted": True,
        "reference": ["basic", "plus", None],
        "candidate": [None, "basic", "plus"],
        "reason": se.ACCEPTED["ordering"],
    }


def test_a_sum_that_differs_in_the_last_bits_is_accepted_and_one_that_differs_more_is_not():
    near = [{**REF[0], "amount": 100.5 * (1 + 1e-12)}, *REF[1:]]
    report = se.compare(REF, near, TYPES, TYPES)
    assert report["equivalent"] is True
    assert report["differences"] == [
        {
            "kind": "float_summation",
            "accepted": True,
            "tier": "basic",
            "reference": 100.5,
            "candidate": 100.5 * (1 + 1e-12),
            "reason": se.ACCEPTED["float_summation"],
        }
    ]
    far = [{**REF[0], "amount": 100.6}, *REF[1:]]
    report = se.compare(REF, far, TYPES, TYPES)
    assert report["equivalent"] is False
    assert (
        report["differences"][0]["kind"] == "amount"
        and report["differences"][0]["accepted"] is False
    )
    assert "reason" not in report["differences"][0]


def test_counts_and_unit_sums_must_be_exact():
    for column in ("orders", "units"):
        other = [{**REF[1], column: REF[1][column] + 1}, REF[0], REF[2]]
        report = se.compare(REF, other, TYPES, TYPES)
        assert report["equivalent"] is False
        (diff,) = [d for d in report["differences"] if d["kind"] == column]
        assert diff == {
            "kind": column,
            "accepted": False,
            "tier": "plus",
            "reference": REF[1][column],
            "candidate": REF[1][column] + 1,
        }


def test_a_missing_or_extra_tier_is_not_accepted_and_names_where_it_is():
    report = se.compare(REF, REF[:2], TYPES, TYPES)
    assert report["equivalent"] is False
    assert report["differences"] == [
        {"kind": "row", "accepted": False, "tier": None, "in": "reference"}
    ]
    report = se.compare(REF[:2], REF, TYPES, TYPES)
    assert report["differences"] == [
        {"kind": "row", "accepted": False, "tier": None, "in": "candidate"}
    ]


def test_a_null_amount_on_one_side_only_is_a_difference():
    nulled = [{**REF[0], "amount": None}, *REF[1:]]
    report = se.compare(REF, nulled, TYPES, TYPES)
    assert report["equivalent"] is False
    assert report["differences"][0] == {
        "kind": "amount",
        "accepted": False,
        "tier": "basic",
        "reference": 100.5,
        "candidate": None,
    }
    assert se.compare(nulled, nulled, TYPES, TYPES)["equivalent"] is True


def test_a_different_schema_is_a_difference_that_is_not_accepted():
    changed = {**TYPES, "orders": "int"}
    report = se.compare(REF, REF, TYPES, changed)
    assert report["equivalent"] is False
    assert report["differences"] == [
        {"kind": "schema", "accepted": False, "reference": TYPES, "candidate": changed}
    ]


def test_the_tolerance_is_a_parameter_and_is_reported():
    near = [{**REF[0], "amount": 100.5 * 1.001}, *REF[1:]]
    assert se.compare(REF, near, TYPES, TYPES)["equivalent"] is False
    loose = se.compare(REF, near, TYPES, TYPES, tolerance=0.01)
    assert loose["equivalent"] is True and loose["tolerances"]["amount_relative"] == 0.01


def test_without_pyspark_the_failure_is_a_permanent_infrastructure_one(monkeypatch):
    monkeypatch.setitem(sys.modules, "pyspark", None)
    monkeypatch.setitem(sys.modules, "pyspark.sql", None)
    with pytest.raises(se.SparkUnavailable) as error:
        se.session()
    assert str(error.value) == (
        "pyspark is not installed; install the optional group: pip install --group spark"
    )
    assert obs_failures.classify(error.value) == ("infrastructure", False)
    assert obs_failures.classify(se.SparkError("x")) == ("processing", False)


def test_the_command_line_exit_code_follows_the_equivalence_and_the_failure_class(
    monkeypatch, capsys, tmp_path, logging_setup
):
    result = {"result": [{"tier": "a"}], "equivalent": True, "rows": 1}
    monkeypatch.setattr(se, "run_spark", lambda elt, out: dict(result))
    argv = ["--elt-out", str(tmp_path), "--out", str(tmp_path / "o")]
    assert se.main(argv) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed == {"equivalent": True, "rows": 1}
    monkeypatch.setattr(se, "run_spark", lambda elt, out: {**result, "equivalent": False})
    assert se.main(argv) == 1
    monkeypatch.setattr(se, "run_spark", lambda elt, out: {**result, "equivalent": None})
    assert se.main(argv) == 0

    def failing(elt, out):
        raise se.SparkUnavailable("no")

    monkeypatch.setattr(se, "run_spark", failing)
    assert se.main(argv) == obs_failures.CLASSES["infrastructure"]["exit_code"]
    with pytest.raises(SystemExit):
        se.main([])


def test_the_stages_read_the_raw_orders_write_one_overwritten_partition_and_read_the_reference(
    elt_out, tmp_path
):
    out = tmp_path / "deep" / "spark"  # the parent does not exist yet
    se.run_spark(elt_out, out, lambda: Spark())
    assert (
        ("view", "orders") in CALLS and ("coalesce", 1) in CALLS and ("mode", "overwrite") in CALLS
    )
    reads = [path for kind, path in CALLS if kind == "read"]
    assert reads[0] == str(elt_out / "raw" / "orders.parquet")
    assert str(elt_out / "marts" / "orders_by_tier.parquet") in reads
    assert (out / "mart").is_dir()


def test_the_manifest_and_the_report_are_sorted_json_with_one_space_indent(elt_out, tmp_path):
    se.run_spark(elt_out, tmp_path / "spark", lambda: Spark())
    for name in ("spark_manifest.json", "equivalence.json"):
        text = (tmp_path / "spark" / name).read_text()
        assert text == json.dumps(json.loads(text), indent=1, sort_keys=True) + "\n"
    manifest = json.loads((tmp_path / "spark" / "spark_manifest.json").read_text())
    assert manifest["output"]["path"] == "mart"


def test_the_failure_record_is_sorted_json_and_the_partial_directory_name_is_the_sibling(
    elt_out, tmp_path, monkeypatch
):
    stale = tmp_path / "spark.partial"
    stale.mkdir()
    removed = []
    real = se.shutil.rmtree

    def spy(path, **kwargs):
        removed.append((Path(path), kwargs))
        return real(path, **kwargs)

    monkeypatch.setattr(se.shutil, "rmtree", spy)
    with pytest.raises(se.SparkError):
        se.run_spark(elt_out, tmp_path / "spark", lambda: Spark(fail=RuntimeError("boom")))
    assert removed[0] == (stale, {"ignore_errors": True})
    text = (tmp_path / "spark" / "spark_failure.json").read_text()
    assert text == json.dumps(json.loads(text), indent=1, sort_keys=True) + "\n"


def test_the_session_is_a_local_one_partition_session_without_a_web_interface(monkeypatch):
    calls = []

    class Builder:
        def master(self, value):
            calls.append(("master", value))
            return self

        def appName(self, value):
            calls.append(("appName", value))
            return self

        def config(self, key, value):
            calls.append(("config", key, value))
            return self

        def getOrCreate(self):
            calls.append(("getOrCreate",))
            return "session"

    class SparkSession:
        builder = Builder()

    import types

    sql = types.ModuleType("pyspark.sql")
    sql.SparkSession = SparkSession
    monkeypatch.setitem(sys.modules, "pyspark", types.ModuleType("pyspark"))
    monkeypatch.setitem(sys.modules, "pyspark.sql", sql)
    assert se.session() == "session"
    assert calls == [
        ("master", "local[1]"),
        ("appName", "etl-spark-elt"),
        ("config", "spark.sql.shuffle.partitions", "1"),
        ("config", "spark.ui.enabled", "false"),
        ("getOrCreate",),
    ]
    calls.clear()
    se.session("local[2]")
    assert calls[0] == ("master", "local[2]")


def test_a_run_is_a_span_with_one_success_count_and_its_rows(elt_out, tmp_path, monkeypatch):
    import contextlib

    counts, spans = [], []
    monkeypatch.setattr(
        se.obs_metrics, "count", lambda name, value=1, **a: counts.append((name, value, a))
    )

    @contextlib.contextmanager
    def span(name, **attributes):
        spans.append(name)
        yield None

    monkeypatch.setattr(se.obs_tracing, "span", span)
    se.run_spark(elt_out, tmp_path / "spark", lambda: Spark())
    assert spans == ["spark_elt.run"]
    assert counts == [
        ("etl.spark.runs", 1, {"outcome": "success"}),
        ("etl.rows.processed", 3, {"stage": "spark"}),
    ]


def test_a_failed_run_is_counted_once_as_a_failure_and_never_as_a_success(
    elt_out, tmp_path, monkeypatch
):
    counts = []
    monkeypatch.setattr(
        se.obs_metrics, "count", lambda name, value=1, **a: counts.append((name, value, a))
    )
    with pytest.raises(se.SparkError):
        se.run_spark(elt_out, tmp_path / "s", lambda: Spark(fail=RuntimeError("boom")))
    assert counts == [("etl.spark.runs", 1, {"outcome": "failure"})]


def test_the_command_line_configures_logging_and_adopts_the_identifiers(
    monkeypatch, tmp_path, logging_setup
):
    monkeypatch.setattr(se, "run_spark", lambda elt, out: {"result": [], "equivalent": None})
    assert se.main(["--elt-out", str(tmp_path), "--out", str(tmp_path / "o")]) == 0
    assert logging_setup == ["configure", "events", "redaction", "adopt"]


def test_a_run_emits_a_started_and_a_completed_event_with_the_rows(elt_out, tmp_path, caplog):
    caplog.set_level("INFO", logger="etl.spark_elt")
    se.run_spark(elt_out, tmp_path / "spark", lambda: Spark())
    records = [r for r in caplog.records if r.name == "etl.spark_elt"]
    assert [(r.getMessage(), r.stage) for r in records] == [
        ("stage.started", "spark_mart"),
        ("stage.completed", "spark_mart"),
    ]
    assert records[1].rows == 3


def test_a_failed_run_emits_a_started_event_and_no_completed_event(elt_out, tmp_path, caplog):
    caplog.set_level("INFO", logger="etl.spark_elt")
    with pytest.raises(se.SparkError):
        se.run_spark(elt_out, tmp_path / "s", lambda: Spark(fail=RuntimeError("boom")))
    assert [r.getMessage() for r in caplog.records if r.name == "etl.spark_elt"] == [
        "stage.started"
    ]
