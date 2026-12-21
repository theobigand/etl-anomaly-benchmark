"""One registry of detectors: a detector is added by registration, nothing else."""

from __future__ import annotations

import detector_applicability as da
import detector_registry as dr
import pytest
import unit_executor as ue

BUILTIN = (
    (
        "zscore",
        "rule",
        "statistical_rule",
        "etl_benchmark.quality.rules",
        "ZScoreDetector",
        "zscore",
        None,
    ),
    ("iqr", "rule", "statistical_rule", "etl_benchmark.quality.rules", "IQRDetector", "iqr", None),
    (
        "great_expectations",
        "rule",
        "declarative_rule",
        "etl_benchmark.quality.gx",
        "GreatExpectationsDetector",
        None,
        None,
    ),
    (
        "sequence_constraints",
        "rule",
        "constraint_rule_deterministic",
        "rule_baselines",
        "SequenceConstraints",
        None,
        "P-SEQ",
    ),
    (
        "fk_integrity",
        "rule",
        "constraint_rule_deterministic",
        "rule_baselines",
        "ForeignKeyIntegrity",
        None,
        "P-REL",
    ),
    (
        "schema_path_rules",
        "rule",
        "constraint_rule_deterministic",
        "rule_baselines",
        "SchemaPathRules",
        None,
        "P-NEST",
    ),
    (
        "isolation_forest",
        "classical",
        "learned",
        "etl_benchmark.quality.ml",
        "IsolationForestDetector",
        "iforest",
        None,
    ),
    ("lof", "classical", "learned", "etl_benchmark.quality.ml", "LOFDetector", "lof", None),
    (
        "ocsvm",
        "classical",
        "learned",
        "etl_benchmark.quality.ml",
        "OneClassSVMDetector",
        None,
        None,
    ),
    ("ecod", "classical", "learned", "etl_benchmark.quality.ml", "ECODDetector", "ecod", None),
    ("copod", "classical", "learned", "etl_benchmark.quality.ml", "COPODDetector", "copod", None),
    ("hbos", "classical", "learned", "etl_benchmark.quality.ml", "HBOSDetector", "hbos", None),
    ("knn", "classical", "learned", "etl_benchmark.quality.ml", "KNNDetector", "knn", None),
    ("pca", "classical", "learned", "etl_benchmark.quality.ml", "PCADetector", "pca", None),
    (
        "autoencoder",
        "neural",
        "learned",
        "etl_benchmark.quality.autoencoder",
        "AutoencoderDetector",
        "autoencoder",
        None,
    ),
    ("vae", "neural", "learned", "etl_benchmark.quality.deep", "VAEDetector", "vae", None),
    (
        "deep_svdd",
        "neural",
        "learned",
        "etl_benchmark.quality.deep",
        "DeepSVDDDetector",
        "deep_svdd",
        None,
    ),
    ("dif", "neural", "learned", "etl_benchmark.quality.deep", "DIFDetector", "dif", None),
    ("ae1svm", "neural", "learned", "etl_benchmark.quality.deep", "AE1SVMDetector", "ae1svm", None),
    ("lunar", "neural", "learned", "etl_benchmark.quality.deep", "LUNARDetector", "lunar", None),
)


@pytest.fixture
def toy():
    spec = dr.DetectorSpec(
        name="toy_zscore",
        family="classical",
        kind="learned",
        module="etl_benchmark.quality.rules",
        cls="ZScoreDetector",
        executor_name="toy",
    )
    dr.register(spec)
    yield spec
    dr.unregister("toy_zscore")


def test_the_builtin_registry_matches_the_committed_tables():
    assert dr.names("rule") == ("zscore", "iqr", "great_expectations")
    assert len(dr.names()) == 20 and len(dr.names("classical")) == 8
    assert dr.names("neural") == ("autoencoder", "vae", "deep_svdd", "dif", "ae1svm", "lunar")
    assert dr.constraint_rules() == {
        "sequence_constraints": "P-SEQ",
        "fk_integrity": "P-REL",
        "schema_path_rules": "P-NEST",
    }
    assert set(dr.executor_table()) - set(dr.tuned_table()) == {
        "zscore", "iqr", "iforest", "hbos", "ecod", "copod", "pca", "knn", "lof",
        "autoencoder", "vae", "deep_svdd", "dif", "ae1svm", "lunar",
    }  # fmt: skip
    assert not set(dr.tuned_table()) & {dr.spec(n).executor_name for n in dr.names()}


def test_registering_a_detector_adds_it_to_the_applicability_matrix_and_the_executor(toy):
    cells = [c for c in da.matrix() if c["detector"] == "toy_zscore"]
    assert {c["protocol"] for c in cells} == {"P-TAB", "P-TS", "P-SEQ", "P-REL", "P-NEST"}
    assert {(c["family"], c["kind"]) for c in cells} == {("classical", "learned")}
    assert {c["status"] for c in cells if c["protocol"] == "P-TAB"} == {
        "supported_existing_adapter"
    }
    assert ue.make_detector("toy").__name__ == "ZScoreDetector"
    assert dr.spec("toy_zscore") is toy


def test_unregistering_removes_every_trace(toy):
    dr.unregister("toy_zscore")
    assert all(c["detector"] != "toy_zscore" for c in da.matrix())
    assert "toy" not in dr.executor_table()
    dr.register(toy)  # the fixture unregisters again


def test_duplicate_names_and_unknown_families_are_refused(toy):
    with pytest.raises(ValueError, match="^detector 'toy_zscore' is already registered$"):
        dr.register(toy)
    with pytest.raises(
        ValueError, match=r"^family must be one of \('rule', 'classical', 'neural'\), got 'magic'$"
    ):
        dr.register(dr.DetectorSpec("x", "magic", "learned", "m", "C"))
    clash = dr.DetectorSpec("y", "classical", "learned", "m", "C", executor_name="toy")
    with pytest.raises(ValueError, match="^executor name .toy. is already registered$"):
        dr.register(clash)
    with pytest.raises(KeyError):
        dr.spec("nope")
    with pytest.raises(KeyError):
        dr.unregister("nope")


def test_a_constraint_rule_needs_a_rule_family_and_a_known_protocol():
    with pytest.raises(ValueError, match="^a constraint rule must be in the rule family$"):
        dr.register(dr.DetectorSpec("z", "classical", "learned", "m", "C", unit_protocol="P-SEQ"))
    with pytest.raises(
        ValueError,
        match=r"^protocol must be one of \('P-TAB', 'P-TS', 'P-SEQ', 'P-REL', 'P-NEST'\), "
        r"got 'P-XX'$",
    ):
        dr.register(
            dr.DetectorSpec(
                "z", "rule", "constraint_rule_deterministic", "m", "C", unit_protocol="P-XX"
            )
        )


def test_every_builtin_spec_is_pinned_field_by_field():
    got = tuple(
        (s.name, s.family, s.kind, s.module, s.cls, s.executor_name, s.unit_protocol)
        for s in map(dr.spec, dr.names())
    )
    assert got == BUILTIN


def test_the_executor_table_is_exactly_the_registered_executor_names():
    assert dr.executor_table() == {
        "zscore": ("etl_benchmark.quality.rules", "ZScoreDetector"),
        "iqr": ("etl_benchmark.quality.rules", "IQRDetector"),
        "iforest": ("etl_benchmark.quality.ml", "IsolationForestDetector"),
        "hbos": ("etl_benchmark.quality.ml", "HBOSDetector"),
        "ecod": ("etl_benchmark.quality.ml", "ECODDetector"),
        "copod": ("etl_benchmark.quality.ml", "COPODDetector"),
        "pca": ("etl_benchmark.quality.ml", "PCADetector"),
        "knn": ("etl_benchmark.quality.ml", "KNNDetector"),
        "lof": ("etl_benchmark.quality.ml", "LOFDetector"),
        "iforest_tuned": ("engine_tuning", "TunedIforest"),
        "iforest_extended": ("engine_tuning", "TunedIforestExtended"),
        "lof_tuned": ("engine_tuning", "TunedLof"),
        "lof_extended": ("engine_tuning", "TunedLofExtended"),
        "knn_tuned": ("engine_tuning", "TunedKnn"),
        "knn_extended": ("engine_tuning", "TunedKnnExtended"),
        "hbos_tuned": ("engine_tuning", "TunedHbos"),
        "hbos_extended": ("engine_tuning", "TunedHbosExtended"),
        "autoencoder_tuned": ("engine_tuning", "TunedAutoencoder"),
        "autoencoder_lean": ("engine_tuning", "TunedAutoencoderLean"),
        "vae_tuned": ("engine_tuning", "TunedVae"),
        "vae_lean": ("engine_tuning", "TunedVaeLean"),
        "deep_svdd_tuned": ("engine_tuning", "TunedDeepSvdd"),
        "deep_svdd_lean": ("engine_tuning", "TunedDeepSvddLean"),
        "lunar_tuned": ("engine_tuning", "TunedLunar"),
        "lunar_lean": ("engine_tuning", "TunedLunarLean"),
        "autoencoder": ("etl_benchmark.quality.autoencoder", "AutoencoderDetector"),
        "vae": ("etl_benchmark.quality.deep", "VAEDetector"),
        "deep_svdd": ("etl_benchmark.quality.deep", "DeepSVDDDetector"),
        "dif": ("etl_benchmark.quality.deep", "DIFDetector"),
        "ae1svm": ("etl_benchmark.quality.deep", "AE1SVMDetector"),
        "lunar": ("etl_benchmark.quality.deep", "LUNARDetector"),
    }
