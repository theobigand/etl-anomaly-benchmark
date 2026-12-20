"""One registry of detectors: a detector is added by registering a spec, nothing else.

The applicability matrix (``detector_applicability``) and the unit executor read their detector
names, families, kinds, constraint-rule units and executor construction from here, so a registered
detector appears in both without editing either. Metadata only: no detector is imported or run.
"""

from __future__ import annotations

from dataclasses import dataclass

FAMILIES = ("rule", "classical", "neural")
PROTOCOLS = ("P-TAB", "P-TS", "P-SEQ", "P-REL", "P-NEST")


@dataclass(frozen=True)
class DetectorSpec:
    name: str
    family: str
    kind: str
    module: str
    cls: str
    #: name accepted by ``unit_executor`` (absent: the detector is not constructible there)
    executor_name: str | None = None
    #: a deterministic constraint rule defined for exactly one protocol
    unit_protocol: str | None = None


def _builtin() -> tuple[DetectorSpec, ...]:
    quality = "etl_benchmark.quality"
    rules, ml, deep = f"{quality}.rules", f"{quality}.ml", f"{quality}.deep"
    return (
        DetectorSpec("zscore", "rule", "statistical_rule", rules, "ZScoreDetector", "zscore"),
        DetectorSpec("iqr", "rule", "statistical_rule", rules, "IQRDetector", "iqr"),
        DetectorSpec(
            "great_expectations",
            "rule",
            "declarative_rule",
            f"{quality}.gx",
            "GreatExpectationsDetector",
        ),
        DetectorSpec(
            "isolation_forest", "classical", "learned", ml, "IsolationForestDetector", "iforest"
        ),
        DetectorSpec("lof", "classical", "learned", ml, "LOFDetector", "lof"),
        DetectorSpec("ocsvm", "classical", "learned", ml, "OneClassSVMDetector"),
        DetectorSpec("ecod", "classical", "learned", ml, "ECODDetector", "ecod"),
        DetectorSpec("copod", "classical", "learned", ml, "COPODDetector", "copod"),
        DetectorSpec("hbos", "classical", "learned", ml, "HBOSDetector", "hbos"),
        DetectorSpec("knn", "classical", "learned", ml, "KNNDetector", "knn"),
        DetectorSpec("pca", "classical", "learned", ml, "PCADetector", "pca"),
        DetectorSpec(
            "autoencoder",
            "neural",
            "learned",
            f"{quality}.autoencoder",
            "AutoencoderDetector",
            "autoencoder",
        ),
        DetectorSpec("vae", "neural", "learned", deep, "VAEDetector", "vae"),
        DetectorSpec("deep_svdd", "neural", "learned", deep, "DeepSVDDDetector", "deep_svdd"),
        DetectorSpec("dif", "neural", "learned", deep, "DIFDetector", "dif"),
        DetectorSpec("ae1svm", "neural", "learned", deep, "AE1SVMDetector", "ae1svm"),
        DetectorSpec("lunar", "neural", "learned", deep, "LUNARDetector", "lunar"),
        *(
            DetectorSpec(
                name, "rule", "constraint_rule_deterministic", "rule_baselines", cls, None, protocol
            )
            for name, cls, protocol in (
                ("sequence_constraints", "SequenceConstraints", "P-SEQ"),
                ("fk_integrity", "ForeignKeyIntegrity", "P-REL"),
                ("schema_path_rules", "SchemaPathRules", "P-NEST"),
            )
        ),
    )


#: specs added by ``register``; the built-in ones are rebuilt by ``_all`` on every call
_EXTRA: dict[str, DetectorSpec] = {}


def _all() -> dict[str, DetectorSpec]:
    return {**{s.name: s for s in _builtin()}, **_EXTRA}


def register(spec: DetectorSpec) -> None:
    if spec.name in _all():
        raise ValueError(f"detector {spec.name!r} is already registered")
    if spec.family not in FAMILIES:
        raise ValueError(f"family must be one of {FAMILIES}, got {spec.family!r}")
    if spec.unit_protocol is not None:
        if spec.family != "rule":
            raise ValueError("a constraint rule must be in the rule family")
        if spec.unit_protocol not in PROTOCOLS:
            raise ValueError(f"protocol must be one of {PROTOCOLS}, got {spec.unit_protocol!r}")
    if spec.executor_name is not None and spec.executor_name in executor_table():
        raise ValueError(f"executor name {spec.executor_name!r} is already registered")
    _EXTRA[spec.name] = spec


def unregister(name: str) -> None:
    del _EXTRA[name]


def spec(name: str) -> DetectorSpec:
    return _all()[name]


def names(family: str | None = None) -> tuple[str, ...]:
    """Names by family, then registration order; constraint rules only when no family is given."""
    if family is not None:
        return tuple(s.name for s in _all().values() if s.family == family and not s.unit_protocol)
    ordered = sorted(_all().values(), key=lambda s: FAMILIES.index(s.family))  # stable
    return tuple(s.name for s in ordered)


def constraint_rules() -> dict[str, str]:
    return {s.name: s.unit_protocol for s in _all().values() if s.unit_protocol}


#: Engine-tuned variants of four classical detectors (``engine_tuning``): the base name with the
#: budget class, constructible in the executor only. They are configurations of a detector, not
#: detectors, so they are not in the applicability matrix.
TUNED_BUDGETS = {"tuned": "", "extended": "Extended"}
TUNED_BASES = {"iforest": "Iforest", "lof": "Lof", "knn": "Knn", "hbos": "Hbos"}
#: and four neural detectors, tuned (8 configurations) or lean (4), under a selection time limit
NEURAL_TUNED_BUDGETS = {"tuned": "", "lean": "Lean"}
NEURAL_TUNED_BASES = {
    "autoencoder": "Autoencoder",
    "vae": "Vae",
    "deep_svdd": "DeepSvdd",
    "lunar": "Lunar",
}


def tuned_table() -> dict[str, tuple[str, str]]:
    classical = {
        f"{base}_{kind}": ("engine_tuning", f"Tuned{cls}{suffix}")
        for base, cls in TUNED_BASES.items()
        for kind, suffix in TUNED_BUDGETS.items()
    }
    neural = {
        f"{base}_{kind}": ("engine_tuning", f"Tuned{cls}{suffix}")
        for base, cls in NEURAL_TUNED_BASES.items()
        for kind, suffix in NEURAL_TUNED_BUDGETS.items()
    }
    return {**classical, **neural}


def executor_table() -> dict[str, tuple[str, str]]:
    table = {s.executor_name: (s.module, s.cls) for s in _all().values() if s.executor_name}
    return {**table, **tuned_table()}
