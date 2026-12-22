"""Unit-level execution lifecycle for P-TAB, P-TS, P-SEQ, P-REL and P-NEST.

One entry point, ``execute``, runs the lifecycle that ``protocol_engine`` only gated until now:
configuration validation, authorization binding, source resolution and digest verification,
protocol-native partitioning, train-only featurization, post-split fault injection, detector
fitting and scoring, alert-budget metrics, runtime measurement and atomic artifact persistence.

* ``synthetic`` mode uses seeded fixtures and never reads a registered view. It needs no
  authorization and its output is software validation, never a scientific result.
* ``real`` mode is fail-closed. The freeze, the unit approval and an authorization record bound to
  the study, purpose, protocol, unit, groups, detectors and the exact configuration digest are
  all checked BEFORE any registered view is opened. A request from a frontend is not approval.

A completed run is resumable: a finished run directory with the same configuration digest is
returned as is. A failed run writes ``failure.json`` and re-raises; nothing is reported as success.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib
import json
import logging
import os
import resource
import sys
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import detector_registry as dr
import obs_events
import obs_failures as of
import obs_logging
import obs_tracing
import pandas as pd
import protocol_engine as pe
import unit_runner as ur

PURPOSES = ("pilot", "confirmatory", "exploratory", "descriptive", "sensitivity", "batch")
MODES = ("synthetic", "real")
MAX_REAL_ROWS = 200_000  # bounds memory on the 16 GB target machine
REAL_BUDGET = 0.01  # D-12: unit-level 1 percent alert budget
RULE_BASELINE = "rule_baseline"
RULE_PROTOCOLS = frozenset({"P-TAB", "P-SEQ", "P-REL", "P-NEST"})
PREPROCESSING = {"P-TS": "series_scaled", "P-NEST": "path_scoped"}  # non-default, per protocol

DEFAULT_OUTPUT = Path("experiments/results/engine_runs")
LOG = logging.getLogger("etl.executor")
#: result fields that may differ between two runs of one configuration, with or without events; all
#: others must be equal. A tuned detector also records each trial's cost and the front built on it.
_SELECTION = "detector_audit.settings.selection."
VARIABLE_FIELDS = (
    "runtime",
    _SELECTION + "trials.seconds",
    _SELECTION + "trials.peak_bytes",
    _SELECTION + "pareto",
)


FACTOR_DEFAULTS = (("prevalence", 0.0), ("contamination", 0.0), ("label_definition", "intended"))


@dataclass(frozen=True)
class ExecutionConfig:
    """Everything that defines a run; its digest identifies the run and binds authorization."""

    protocol: str
    detector: str
    mode: str = "synthetic"
    purpose: str = "descriptive"
    study: str = "synthetic-validation"
    seed: int = 0
    faults: int = 2
    budget: float = 0.15
    variant: str = "default"
    groups: tuple[str, ...] = ()
    category: str = ""
    operator: str = "registered"
    severity: float = 0.0
    preprocessing: str = "pooled"
    profile: str = "registered"
    #: fit the detector on at most this many training rows (0: all of them; P-TAB only)
    fit_cap: int = 0
    #: P-TAB feature representation of the learned detectors: typed, numeric_only or encoded
    representation: str = "typed"
    #: P-TAB rule baseline: train_constraints, ge_generic or domain_oracle
    rule_set: str = "train_constraints"
    #: P-TAB robustness factors: share of injected test rows (0: the registered count), share of
    #: injected training rows, and which labels count (intended or effective)
    prevalence: float = 0.0
    contamination: float = 0.0
    label_definition: str = "intended"

    def digest(self) -> str:
        record = asdict(self)
        for key, default in (
            ("operator", "registered"),
            ("severity", 0.0),
            ("preprocessing", "pooled"),
            ("profile", "registered"),
            ("fit_cap", 0),
            ("representation", "typed"),
            ("rule_set", "train_constraints"),
            *FACTOR_DEFAULTS,
        ):
            if record[key] == default:
                del record[key]  # keeps the digests of runs made before these fields existed
        blob = json.dumps(record, sort_keys=True).encode()
        return hashlib.sha256(blob).hexdigest()


@dataclass
class RunPaths:
    root: Path
    result: Path = field(init=False)
    failure: Path = field(init=False)

    def __post_init__(self) -> None:
        self.result = self.root / "result.json"
        self.failure = self.root / "failure.json"


def validate_config(config: ExecutionConfig) -> None:
    """Reject an invalid or inapplicable request before anything is read."""
    if config.protocol not in pe.PROTOCOLS:
        raise of.InapplicableFailure(f"unsupported protocol {config.protocol!r}")
    if config.mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    if config.purpose not in PURPOSES:
        raise ValueError(f"purpose must be one of {PURPOSES}")
    if config.faults < (0 if config.mode == "real" else 1):
        raise of.DataQualityFailure("faults must be at least 1")
    if not 0 < config.budget <= 1:
        raise ValueError("budget must lie in (0, 1]")
    if config.detector == RULE_BASELINE:
        if config.protocol not in RULE_PROTOCOLS:
            raise of.InapplicableFailure(f"no rule baseline for {config.protocol}")
    elif config.detector not in dr.executor_table():
        raise of.InapplicableFailure(f"unknown detector {config.detector!r}")
    if config.mode == "real" and not config.groups:
        raise ValueError("a real run names the groups it evaluates")
    allowed = pe.OPERATORS.get(config.protocol, ("registered",))
    if config.operator not in allowed:
        raise of.InapplicableFailure(
            f"operator {config.operator!r} not defined for {config.protocol}"
        )
    if (config.operator in pe.SEVERITYLESS) != (config.severity == 0.0) or config.severity < 0:
        raise ValueError(
            "an operator without a severity has severity 0 (registered, disguised_missing, "
            "misaligned_fields); any other needs a positive severity"
        )
    if (
        config.preprocessing != "pooled"
        and PREPROCESSING.get(config.protocol) != config.preprocessing
    ):
        raise of.InapplicableFailure(
            f"preprocessing {config.preprocessing!r} for {config.protocol}"
        )
    if config.fit_cap < 0 or (config.fit_cap and config.fit_cap < 100):
        raise ValueError("fit_cap is 0 (no cap) or at least 100 rows")
    if config.fit_cap and config.protocol != "P-TAB":
        raise of.InapplicableFailure("a fit cap applies to P-TAB only")
    if config.representation not in pe.rep.REPRESENTATIONS:
        raise ValueError(f"representation must be one of {pe.rep.REPRESENTATIONS}")
    if not (0 <= config.prevalence < 1 and 0 <= config.contamination < 1):
        raise ValueError("prevalence and contamination lie in [0, 1)")
    if config.label_definition not in pe.gt.LABEL_DEFINITIONS:
        raise ValueError(f"label_definition must be one of {pe.gt.LABEL_DEFINITIONS}")
    if config.protocol != "P-TAB" and any(
        getattr(config, key) != default for key, default in FACTOR_DEFAULTS
    ):
        raise of.InapplicableFailure("prevalence, contamination and labels apply to P-TAB only")
    if config.prevalence and config.faults and config.mode == "real":
        raise ValueError("give a prevalence or a fault count, not both")
    if config.rule_set not in pe.RULE_SETS:
        raise ValueError(f"rule_set must be one of {pe.RULE_SETS}")
    if config.protocol != "P-TAB" and (
        config.representation != "typed" or config.rule_set != "train_constraints"
    ):
        raise of.InapplicableFailure("a representation or rule set applies to P-TAB only")
    if config.rule_set != "train_constraints" and config.detector != RULE_BASELINE:
        raise of.InapplicableFailure("a rule set applies to the rule baseline only")
    if config.detector == RULE_BASELINE and config.representation != "typed":
        raise of.InapplicableFailure("a rule baseline has no representation")
    rule = pe.get_profile(config.profile)  # raises ValueError for an unknown profile
    budget = REAL_BUDGET if config.profile == "registered" else rule.budget
    if config.mode == "real" and (config.faults != 0 or config.budget != budget):
        suffix = "" if config.profile == "registered" else f" of its profile {config.profile!r}"
        raise ValueError(
            f"a real run uses the registered positive rule (faults=0) and budget {budget}{suffix}"
        )


def make_detector(name: str, seed: int | None = None) -> Any:
    """The detector class, or a constructor with the run seed for a detector that selects by it."""
    module, cls = dr.executor_table()[name]
    found = getattr(importlib.import_module(module), cls)
    if seed is not None and getattr(found, "takes_run_seed", False):
        return lambda: found(seed=seed)
    return found


def validate_authorization(
    path: Path | None,
    config: ExecutionConfig,
    *,
    freeze_active: bool | None = None,
    approved_units: frozenset[str] | None = None,
) -> dict[str, Any]:
    """Bind a real run to its study, purpose, unit, groups, detector and configuration digest."""
    kwargs: dict[str, Any] = {"purpose": config.purpose}
    if freeze_active is not None:
        kwargs["freeze_active"] = freeze_active
    if approved_units is not None:
        kwargs["approved_units"] = approved_units
    pe.check_unit_authorization(path, config.protocol, list(config.groups), **kwargs)
    assert path is not None  # check_unit_authorization refuses a missing file
    record = json.loads(path.read_text())
    expected = {
        "study": config.study,
        "purpose": config.purpose,
        "config_sha256": config.digest(),
    }
    for key, value in expected.items():
        if record.get(key) != value:
            raise PermissionError(f"authorization {key} does not match this run")
    if config.detector not in record.get("detectors", []):
        raise PermissionError(f"detector {config.detector!r} is not covered by the authorization")
    return record


def _peak_memory_mb() -> float:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss  # bytes on macOS, KiB on Linux
    return round(peak / (1048576 if sys.platform == "darwin" else 1024), 2)


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def _dump(obj: Any) -> str:
    return json.dumps(obj, indent=1, sort_keys=True, default=str) + "\n"


# ---- real-source loading -------------------------------------------------------------------


def load_real(
    protocol: str, group: str, category: str, evidence: Path, views: Path
) -> tuple[Any, dict[str, Any]]:
    """Resolve a group's registered view, verify its digests and shape it for the protocol."""
    import unit_dry_run as ud
    import utilization_ledger as ul

    facts = json.loads((evidence / "readiness_facts.json").read_text())["facts"]
    registry = json.loads((evidence / "readiness.json").read_text())
    stratum = {d["id"]: d["stratum"] for d in registry["datasets"]}
    manifest = json.loads((evidence / "experimental_views.json").read_text())
    if group not in ul.registry_participations(evidence):
        raise of.InapplicableFailure(f"group {group!r} is not a registered group")
    members = [
        (fid, f)
        for fid, f in sorted(facts.items())
        if f.get("independent_group") == group and stratum.get(fid) == category
    ]
    if not members:
        raise of.InapplicableFailure(f"no registered view for {group!r} in {category!r}")
    fact_id, fact = members[0]
    view = fact["view"]
    shared = sum(1 for f in facts.values() if f["view"] == view) > 1
    flat = not (views / view).is_dir()
    root = views / "flat" if flat else views / view
    if flat and not (views / "flat" / f"{view}.csv").is_file():
        raise of.DataQualityFailure(f"view {view} is not built locally")
    paths = ud.select_paths(protocol, fact_id, view, root, shared, flat)
    try:
        ud.check_files(paths, manifest.get(view, {}), root)
    except ud.Failure as failure:
        raise of.DataQualityFailure(failure.reason) from failure
    loader = _LOADERS[protocol]
    data, meta = loader(paths, manifest.get(view, {}), fact, views)
    meta.update({"view": view, "fact": fact_id, "files": [p.name for p in paths]})
    return data, meta


def _read_allowed(path: Path) -> pd.DataFrame:
    import unit_dry_run as ud

    return pd.read_csv(path, usecols=ud.allowed_columns(path), nrows=MAX_REAL_ROWS)


def _load_tab(paths: list[Path], entry: Any, fact: Any, views: Path) -> tuple[Any, dict[str, Any]]:
    frame = _read_allowed(next(p for p in paths if p.suffix == ".csv"))
    return frame, {"rows": len(frame)}


def _load_ts(paths: list[Path], entry: Any, fact: Any, views: Path) -> tuple[Any, dict[str, Any]]:
    import batch_panel as bp

    frame = _read_allowed(next(p for p in paths if p.suffix == ".csv"))
    axis = bp.time_column(frame)
    if axis is not None:
        order = bp.parse_time(frame[axis])
        frame = frame.assign(_t=order).sort_values("_t").drop(columns="_t")
    numeric = frame.select_dtypes("number").drop(columns=[axis], errors="ignore")
    if numeric.empty:
        raise of.DataQualityFailure("no numeric series")
    wide = numeric.reset_index(drop=True)
    return wide, {"rows": len(wide), "series": list(wide.columns), "time_column": axis}


def _load_seq(paths: list[Path], entry: Any, fact: Any, views: Path) -> tuple[Any, dict[str, Any]]:
    import batch_panel as bp

    frame = _read_allowed(next(p for p in paths if p.suffix == ".csv"))
    order = bp.time_column(frame)
    discrete = [
        c
        for c in frame.columns
        if c != order and not pd.api.types.is_float_dtype(frame[c]) and frame[c].nunique() >= 2
    ]
    cases = [c for c in discrete if frame[c].nunique() <= len(frame) // 2]
    if len(cases) < 2:
        raise of.DataQualityFailure("no case and event-type column pair")
    case = max(cases, key=lambda c: frame[c].nunique())
    event = min((c for c in cases if c != case), key=lambda c: frame[c].nunique())
    if order is not None:
        frame = frame.assign(_t=bp.parse_time(frame[order]), _i=range(len(frame)))
        frame = frame.sort_values(["_t", "_i"]).drop(columns=["_t", "_i"])
    traces = {
        str(k): [str(e) for e in grp[event]]
        for k, grp in frame.groupby(case, sort=True)
        if len(grp) >= 2
    }
    if len(traces) < 10:
        raise of.DataQualityFailure("fewer than 10 traces with two events")
    return traces, {"case_column": case, "event_column": event, "cases": len(traces)}


def _load_rel(paths: list[Path], entry: Any, fact: Any, views: Path) -> tuple[Any, dict[str, Any]]:
    import relational_units as rel

    keys = rel.declared_keys({fact["view"]: entry}).get(fact["view"], [])
    by_name = {p.stem: p for p in paths if p.suffix == ".csv"}
    for fk, _count in keys:
        if len(fk.columns) != 1 or fk.child not in by_name or fk.parent not in by_name:
            continue
        child = _read_allowed(by_name[fk.child])
        parent = _read_allowed(by_name[fk.parent])
        if fk.columns[0] not in child or fk.parent_columns[0] not in parent:
            continue
        parent = parent.rename(columns={fk.parent_columns[0]: "parent_id"})
        child = child.rename(columns={fk.columns[0]: "parent_id"})
        truncated = len(parent) >= MAX_REAL_ROWS
        dropped = 0
        if truncated:  # a cut parent table makes orphans that are artefacts of the cut, not data
            kept = child[child["parent_id"].isin(parent["parent_id"])]
            dropped, child = len(child) - len(kept), kept
        tables = {"parent": parent, "child": child}
        meta = {"child": fk.child, "parent": fk.parent, "child_rows": len(child)}
        return tables, {**meta, "parent_truncated": truncated, "orphans_dropped": dropped}
    raise of.DataQualityFailure("no single-column declared foreign key with both tables")


def _load_nest(paths: list[Path], entry: Any, fact: Any, views: Path) -> tuple[Any, dict[str, Any]]:
    import unit_dry_run as ud

    document = next(p for p in paths if p.suffix == ".jsonl")
    records: list[dict[str, Any]] = []
    with document.open() as handle:
        for line in handle:
            if len(records) >= MAX_REAL_ROWS:
                break
            try:
                value = json.loads(line)
            except ValueError:
                continue
            if isinstance(value, dict):
                records.append(value)
    counts = Counter(
        p for record in records for p in ud.paths_of(record) if "." in p and "[]" not in p
    )
    if not counts:
        raise of.DataQualityFailure("no nested object path")
    path = max(sorted(counts), key=lambda p: (counts[p], p.count(".")))
    return records, {"path": path, "records": len(records)}


_LOADERS = {
    "P-TAB": _load_tab,
    "P-TS": _load_ts,
    "P-SEQ": _load_seq,
    "P-REL": _load_rel,
    "P-NEST": _load_nest,
}


# ---- lifecycle -----------------------------------------------------------------------------


def _evaluate(config: ExecutionConfig, raw: Any, path: str) -> dict[str, Any]:
    rule = config.detector == RULE_BASELINE
    return pe.evaluate_data(
        config.protocol,
        raw,
        None if rule else make_detector(config.detector, config.seed),
        seed=config.seed,
        faults=config.faults,
        budget=config.budget,
        use_rule_baseline=rule,
        path=path,
        operator=config.operator,
        severity=config.severity,
        preprocessing=config.preprocessing,
        profile=config.profile,
        fit_cap=config.fit_cap,
        representation=config.representation,
        rule_set=config.rule_set,
        prevalence=config.prevalence,
        contamination=config.contamination,
        label_definition=config.label_definition,
    )


def _config_record(config: ExecutionConfig) -> dict[str, Any]:
    """The config as persisted; the default profile is omitted so old artifacts stay identical."""
    record = asdict(config)
    if record["profile"] == "registered":
        del record["profile"]
    if record["fit_cap"] == 0:
        del record["fit_cap"]
    for key, default in (
        ("representation", "typed"),
        ("rule_set", "train_constraints"),
        *FACTOR_DEFAULTS,
    ):
        if record[key] == default:
            del record[key]
    return record


def _persist(
    paths: RunPaths, config: ExecutionConfig, outcome: dict[str, Any], extra: dict[str, Any]
) -> dict[str, Any]:
    detail = outcome.pop("detail")
    root = paths.root
    scores = detail["scores"].rename("score").rename_axis("unit")
    _atomic_write(root / "scores.csv", scores.to_csv())
    _atomic_write(
        root / "ground_truth.json",
        _dump({"truth": detail["truth"], "alerts": detail["alerts"]}),
    )
    scientific = config.mode == "real"
    result = {
        **outcome,
        "status": "completed",
        "scientific": scientific,
        "evidence_class": config.purpose if scientific else "synthetic_software_validation",
        "config": _config_record(config),
        "config_sha256": config.digest(),
        **extra,
    }
    _atomic_write(root / "config.json", _dump(_config_record(config)))
    _atomic_write(
        root / "ledger_event.json",
        _dump(
            {
                "groups": list(config.groups),
                "category": config.category,
                "protocol": config.protocol,
                "purpose": config.purpose,
                "scientific": scientific,
                "config_sha256": config.digest(),
            }
        ),
    )
    _atomic_write(paths.result, _dump(result))  # written last: its presence marks completion
    return result


def execute(
    config: ExecutionConfig,
    *,
    output: Path = DEFAULT_OUTPUT,
    authorization: Path | None = None,
    evidence: Path | None = None,
    views: Path | None = None,
    freeze_active: bool | None = None,
    approved_units: frozenset[str] | None = None,
    report: Callable[..., None] | None = None,
) -> dict[str, Any]:
    """Run one configuration to completion and persist its artifacts, or raise.

    ``report`` is off by default. It is told the run and stage lifecycle, never a score, a label or
    a decision, and an error in it changes nothing.
    """
    validate_config(config)
    auth = (
        validate_authorization(
            authorization, config, freeze_active=freeze_active, approved_units=approved_units
        )
        if (config.mode == "real")
        else None
    )
    paths = RunPaths(output / config.digest()[:16])
    if paths.result.is_file():
        return {**json.loads(paths.result.read_text()), "resumed": True}
    started = time.perf_counter()

    def note(event: str, timed: bool = True, **fields: Any) -> None:
        if report is None:
            return
        if timed:
            fields["duration_s"] = round(time.perf_counter() - started, 3)
        try:
            report(event, run_dir=str(paths.root), **fields)
        except Exception as error:  # telemetry must not change an outcome
            print(f"run event {event} dropped: {type(error).__name__}", file=sys.stderr)

    run_of = {"protocol": config.protocol, "detector": config.detector, "mode": config.mode}
    note("run.started", timed=False, **run_of)
    stage = "load"
    try:
        extra: dict[str, Any] = {}
        path = ur.PATH
        if config.mode == "synthetic":
            raw = pe.synthetic_fixture(config.protocol, config.seed, variant=config.variant)
            extra["source"] = {"kind": "synthetic", "variant": config.variant}
        else:
            if evidence is None or views is None:
                raise ValueError("a real run needs the evidence and views directories")
            raw_parts = [
                load_real(config.protocol, g, config.category, evidence, views)
                for g in config.groups
            ]
            if len(raw_parts) != 1:
                raise ValueError("one group per run; schedule groups sequentially")
            raw, meta = raw_parts[0]
            path = meta.get("path", path)
            extra["source"] = {"kind": "registered_view", **meta}
            extra["authorization_sha256"] = hashlib.sha256(
                json.dumps(auth, sort_keys=True).encode()
            ).hexdigest()
        note("stage.completed", stage=stage)
        stage = "evaluate"
        outcome = _evaluate(config, raw, path)
        extra["runtime"] = {
            "seconds": round(time.perf_counter() - started, 3),
            "peak_rss_mb": _peak_memory_mb(),
        }
        note("stage.completed", stage=stage)
        stage = "persist"
        result = _persist(paths, config, outcome, extra)
        note("run.completed", peak_rss_mb=extra["runtime"]["peak_rss_mb"])
        return result
    except Exception as error:
        failure = {"failure_class": of.classify(error)[0], "error_type": type(error).__name__}
        note("stage.failed", timed=False, stage=stage, **failure)
        note("run.failed", **failure)
        _atomic_write(
            paths.failure,
            _dump({"status": "failed", "error": f"{type(error).__name__}: {error}"[:500]}),
        )
        raise


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--protocol", choices=pe.PROTOCOLS, required=True)
    parser.add_argument("--detector", default=RULE_BASELINE)
    parser.add_argument("--mode", choices=MODES, default="synthetic")
    parser.add_argument("--purpose", choices=PURPOSES, default="descriptive")
    parser.add_argument("--study", default="synthetic-validation")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--faults", type=int, default=2)
    parser.add_argument("--budget", type=float, default=0.15)
    parser.add_argument("--variant", default="default")
    parser.add_argument("--groups", nargs="*", default=[])
    parser.add_argument("--category", default="")
    parser.add_argument("--operator", default="registered")
    parser.add_argument("--severity", type=float, default=0.0)
    parser.add_argument("--preprocessing", default="pooled")
    parser.add_argument("--profile", default="registered")
    parser.add_argument("--fit-cap", type=int, default=0)
    parser.add_argument("--representation", default="typed")
    parser.add_argument("--rule-set", default="train_constraints")
    parser.add_argument("--prevalence", type=float, default=0.0)
    parser.add_argument("--contamination", type=float, default=0.0)
    parser.add_argument("--label-definition", default="intended")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--authorization", type=Path)
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--views", type=Path)
    parser.add_argument(
        "--events",
        type=Path,
        default=os.environ.get("ETLB_EVENTS") or None,
        help="append run events to this file (off by default)",
    )
    return parser


def event_reporter(path: Path, run_id: str) -> Callable[..., None]:
    """Events of the platform schema, one JSON line each, under ``run_id``.

    Under ``tools.jobs`` the run identifier is the job runner's and each record also names the
    sealed attempt directory, so the records of both join exactly.
    """
    obs_logging.configure(
        {"ETL_LOG_DEST": "file", "ETL_LOG_FILE": str(path), "ETL_LOG_FORMAT": "json"}
    )
    obs_events.attach()

    attempt = os.environ.get("ETLB_RUN_DIR")

    def report(event: str, **fields: Any) -> None:
        if attempt:
            fields["attempt_dir"] = attempt
        with obs_events.bind(pipeline_run_id=run_id):
            obs_events.emit(LOG, event, **fields)

    return report


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config = ExecutionConfig(
        protocol=args.protocol,
        detector=args.detector,
        mode=args.mode,
        purpose=args.purpose,
        study=args.study,
        seed=args.seed,
        faults=args.faults,
        budget=args.budget,
        variant=args.variant,
        groups=tuple(args.groups),
        category=args.category,
        operator=args.operator,
        severity=args.severity,
        preprocessing=args.preprocessing,
        profile=args.profile,
        fit_cap=args.fit_cap,
        representation=args.representation,
        rule_set=args.rule_set,
        prevalence=args.prevalence,
        contamination=args.contamination,
        label_definition=args.label_definition,
    )
    observed: dict[str, Any] = {}
    span: Any = contextlib.nullcontext()
    if args.events:
        run_id = os.environ.get("ETL_CORR_PIPELINE_RUN_ID") or config.digest()[:16]
        observed["report"] = event_reporter(args.events, run_id)
        span = obs_tracing.span(
            "unit_executor.run",
            parent=os.environ,
            protocol=config.protocol,
            detector=config.detector,
            mode=config.mode,
        )
    try:
        with span:
            result = execute(
                config,
                output=args.output,
                authorization=args.authorization,
                evidence=args.evidence,
                views=args.views,
                **observed,
            )
    except (PermissionError, of.Failure, ValueError) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    print(_dump({k: v for k, v in result.items() if k != "config"}), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
