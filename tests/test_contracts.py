"""Typed contracts (contracts/): versioned interfaces the current implementations satisfy."""

from __future__ import annotations

import ast
from pathlib import Path

import pandas as pd

import contracts
from contracts.detector import DetectorContract
from etl_benchmark import registry

ROOT = Path(__file__).resolve().parents[1]


def test_the_contract_version_is_a_semantic_version():
    parts = contracts.CONTRACT_VERSION.split(".")
    assert len(parts) == 3 and all(p.isdigit() for p in parts)


def test_every_registered_detector_satisfies_the_detector_contract():
    detectors = registry.all_detectors(names=[*registry.ALL_NAMES, *registry.DEEP_NAMES])
    assert len(detectors) == 18
    for detector in detectors:
        assert isinstance(detector, DetectorContract), detector.name


def test_an_object_without_a_score_method_does_not_satisfy_the_detector_contract():
    class Partial:
        name = "partial"

        def fit(self, df: pd.DataFrame):
            return self

        def predict(self, df: pd.DataFrame) -> pd.Series:
            return pd.Series(dtype=bool)

    assert not isinstance(Partial(), DetectorContract)


def test_contracts_import_nothing_from_the_project():
    for path in (ROOT / "contracts").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            names = (
                [a.name for a in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
                if isinstance(node, ast.ImportFrom)
                else []
            )
            for name in names:
                assert name.split(".")[0] not in {
                    "etl_benchmark",
                    "research",
                    "verification",
                    "experiments",
                }
