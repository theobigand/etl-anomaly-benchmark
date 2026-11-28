"""Operational metrics: registry, bounded attributes and failure-proof recording (#164)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import obs_metrics as om  # noqa: E402


class Counter:
    def __init__(self, name, unit, description):
        self.name, self.unit, self.description, self.points = name, unit, description, []

    def add(self, value, attributes):
        self.points.append((value, attributes))


class Histogram:
    def __init__(self, name, unit, description):
        self.name, self.unit, self.description, self.points = name, unit, description, []

    def record(self, value, attributes):
        self.points.append((value, attributes))


class Meter:
    def __init__(self):
        self.made = {}

    def create_counter(self, name, unit, description):
        return self.made.setdefault(name, Counter(name, unit, description))

    def create_histogram(self, name, unit, description):
        return self.made.setdefault(name, Histogram(name, unit, description))


@pytest.fixture
def meter(monkeypatch):
    meter = Meter()
    scopes = []

    class Api:
        @staticmethod
        def get_meter(scope):
            scopes.append(scope)
            return meter

    monkeypatch.setattr(om, "metrics", Api)
    monkeypatch.setattr(om, "_instruments", {})
    monkeypatch.setattr(om, "_warned", set())
    meter.scopes = scopes
    return meter


def test_a_counter_adds_with_its_attributes_and_a_histogram_records(meter):
    om.count("etl.pipeline.runs", outcome="success")
    om.count("etl.stage.retries", 2, stage="dbt")
    om.observe("etl.stage.duration", 1.5, stage="elt")
    assert meter.made["etl.pipeline.runs"].points == [(1, {"outcome": "success"})]
    assert meter.made["etl.stage.retries"].points == [(2, {"stage": "dbt"})]
    assert meter.made["etl.stage.duration"].points == [(1.5, {"stage": "elt"})]
    assert meter.scopes == ["etl.platform"] * 3


def test_an_instrument_is_created_once_with_its_unit_and_meaning(meter):
    om.count("etl.rows.processed", 5, stage="elt")
    om.count("etl.rows.processed", 7, stage="elt")
    instrument = meter.made["etl.rows.processed"]
    assert (instrument.unit, instrument.description) == ("{row}", "rows a stage processed")
    assert [value for value, _ in instrument.points] == [5, 7]
    assert meter.scopes == ["etl.platform"]


def test_every_registered_metric_has_a_kind_unit_meaning_and_bounded_attributes():
    for name, (kind, unit, meaning, attributes) in om.METRICS.items():
        assert name.startswith("etl.") and kind in ("counter", "histogram")
        assert unit and meaning and isinstance(attributes, tuple)
        assert not {"run_id", "trace_id", "pipeline_run_id", "dataset", "message"} & set(attributes)


def test_an_unregistered_metric_a_wrong_kind_or_an_extra_attribute_is_refused(meter):
    with pytest.raises(ValueError, match="'etl.unknown' is not a registered counter"):
        om.count("etl.unknown")
    with pytest.raises(ValueError, match="'etl.stage.duration' is not a registered counter"):
        om.count("etl.stage.duration", stage="elt")
    with pytest.raises(ValueError, match="'etl.pipeline.runs' is not a registered histogram"):
        om.observe("etl.pipeline.runs", 1.0)
    with pytest.raises(
        ValueError, match="^etl.pipeline.runs: attribute not allowed: pipeline_run_id$"
    ):
        om.count("etl.pipeline.runs", outcome="success", pipeline_run_id="p-1")
    assert meter.made == {}


def test_an_attribute_value_must_be_a_clean_word(meter):
    with pytest.raises(
        ValueError, match="^etl.stage.failures: attribute 'stage' is not a clean word$"
    ):
        om.count("etl.stage.failures", stage="postgres://bob:s3cret@db/x", failure_class="x")
    with pytest.raises(ValueError, match="attribute 'stage' is not a clean word"):
        om.count("etl.stage.retries", stage=3)


def test_a_counter_never_decreases_but_may_add_zero_or_a_fraction(meter):
    with pytest.raises(ValueError, match="^a counter only increases$"):
        om.count("etl.stage.retries", -1, stage="elt")
    om.count("etl.stage.retries", 0, stage="elt")
    om.count("etl.stage.retries", 0.5, stage="elt")
    assert [v for v, _ in meter.made["etl.stage.retries"].points] == [0, 0.5]


def test_without_the_api_a_valid_call_is_a_no_op_and_an_invalid_one_is_still_refused(monkeypatch):
    monkeypatch.setattr(om, "metrics", None)
    assert om.enabled() is False
    om.count("etl.pipeline.runs", outcome="success")
    with pytest.raises(ValueError):
        om.count("etl.nope")


def test_a_failing_backend_is_reported_once_and_never_raised(meter, monkeypatch, caplog):
    def broken(*args, **kwargs):
        raise RuntimeError("exporter down postgres://bob:s3cret@db/x")

    monkeypatch.setattr(meter, "create_counter", broken)
    om.count("etl.pipeline.runs", outcome="failure", failure_class="processing")
    om.count("etl.pipeline.runs", outcome="failure", failure_class="processing")
    warnings = [r for r in caplog.records if r.name == "etl.metrics"]
    assert len(warnings) == 1
    assert (
        "s3cret" not in warnings[0].getMessage() and "etl.pipeline.runs" in warnings[0].getMessage()
    )


def test_enabled_reports_the_api(meter):
    assert om.enabled() is True
