"""Operational metrics of the platform tooling with OpenTelemetry, optional and safe (#164).

``count`` and ``observe`` record one measurement of a metric of ``METRICS``. The OpenTelemetry
metrics API is imported when it is installed (optional dependency group ``observability``,
ADR-0009); without it, and whenever a call into it fails, the measurement is dropped and the failure
is reported once as a warning, so no code path depends on it and an outcome never changes. The SDK,
the exporter and its flush at process exit are configured by the process (the distro command
in the end-to-end check), exactly as for traces; a short-lived task needs the shutdown
flush.

Every metric is registered here with its kind, unit, meaning and the attribute names it may carry; a
call with another metric or attribute name is refused (``ValueError``), so labels stay bounded. The
values of the attributes are short words of the platform's own vocabulary (stage, outcome, failure
class, node status): never a run, trace or dataset identifier, an exception text or a record value,
and every value passes the ground-truth and secret audit of ``obs_redaction``. Scientific scores are
not operational metrics and have no entry.
"""

from __future__ import annotations

import logging
from typing import Any

import obs_redaction

try:
    from opentelemetry import metrics
except ImportError:  # the optional group is absent: metrics are a no-op
    metrics = None  # type: ignore[assignment]

LOG = logging.getLogger("etl.metrics")
SCOPE = "etl.platform"
#: name -> (kind, unit, meaning, allowed attributes)
METRICS = {
    "etl.pipeline.runs": (
        "counter",
        "{run}",
        "pipeline runs that ended",
        ("outcome", "failure_class"),
    ),
    "etl.stage.failures": (
        "counter",
        "{failure}",
        "stage attempts that failed",
        ("stage", "failure_class"),
    ),
    "etl.stage.retries": (
        "counter",
        "{retry}",
        "stage attempts repeated after a failure",
        ("stage",),
    ),
    "etl.stage.duration": ("histogram", "s", "wall time of a stage that completed", ("stage",)),
    "etl.rows.processed": ("counter", "{row}", "rows a stage processed", ("stage",)),
    "etl.data.rows": ("histogram", "{row}", "rows of a stage", ()),
    "etl.data.null_rate": (
        "histogram",
        "1",
        "missing values over rows, per declared column",
        ("column",),
    ),
    "etl.data.duplicate_key_rate": (
        "histogram",
        "1",
        "rows repeating an earlier key over rows",
        (),
    ),
    "etl.data.freshness": ("histogram", "s", "now minus the newest timestamp of a stage", ()),
    "etl.data.volume_change": ("histogram", "1", "rows over the rows of the previous run", ()),
    "etl.data.schema_drift": ("histogram", "{column}", "missing, extra or retyped columns", ()),
    "etl.dq.expectations": (
        "counter",
        "{expectation}",
        "data quality expectations checked, by type and outcome",
        ("expectation", "outcome"),
    ),
    "etl.pg.rows": ("counter", "{row}", "rows of the relational load by outcome", ("outcome",)),
    "etl.pg.integrity": ("counter", "{run}", "integrity experiments by outcome", ("outcome",)),
    "etl.spark.runs": ("counter", "{run}", "Spark mart runs by outcome", ("outcome",)),
    "etl.dbt.nodes": ("counter", "{node}", "dbt nodes by final status", ("status",)),
    "etl.dbt.node.duration": (
        "histogram",
        "s",
        "execution time of a dbt node, from run_results.json",
        ("resource_type", "status"),
    ),
}
_instruments: dict[str, Any] = {}
_warned: set[str] = set()


def enabled() -> bool:
    """Whether the OpenTelemetry metrics API is importable."""
    return metrics is not None


def _warn(what: str, error: BaseException) -> None:
    if what not in _warned:
        _warned.add(what)
        LOG.warning(
            "metrics %s failed and is ignored: %s", what, obs_redaction.scrub(str(error))[:300]
        )


def _checked(name: str, kind: str, attributes: dict[str, str]) -> None:
    if name not in METRICS or METRICS[name][0] != kind:
        raise ValueError(f"{name!r} is not a registered {kind}")
    extra = set(attributes) - set(METRICS[name][3])
    if extra:
        raise ValueError(f"{name}: attribute not allowed: {', '.join(sorted(extra))}")
    for key, value in attributes.items():
        if not isinstance(value, str) or obs_redaction.audit({key: value}):
            raise ValueError(f"{name}: attribute {key!r} is not a clean word")


def _instrument(name: str) -> Any:
    if name not in _instruments:
        kind, unit, meaning, _ = METRICS[name]
        meter = metrics.get_meter(SCOPE)
        make = meter.create_counter if kind == "counter" else meter.create_histogram
        _instruments[name] = make(name, unit=unit, description=meaning)
    return _instruments[name]


def _record(name: str, kind: str, value: float, attributes: dict[str, str]) -> None:
    _checked(name, kind, attributes)
    if metrics is None:
        return
    try:
        instrument = _instrument(name)
        (instrument.add if kind == "counter" else instrument.record)(value, attributes)
    except Exception as error:
        _warn(name, error)


def count(name: str, value: float = 1, **attributes: str) -> None:
    """Add ``value`` (never negative) to a registered counter."""
    if value < 0:
        raise ValueError("a counter only increases")
    _record(name, "counter", value, attributes)


def observe(name: str, value: float, **attributes: str) -> None:
    """Record one observation of a registered histogram."""
    _record(name, "histogram", value, attributes)
