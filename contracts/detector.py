"""Detector and featurizer contracts (structural, runtime-checkable)."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class DetectorContract(Protocol):
    """An anomaly detector: fit on clean data, score higher-is-more-anomalous, flag rows."""

    name: str

    def fit(self, df: Any) -> Any: ...

    def predict(self, df: Any) -> Any: ...

    def score(self, df: Any) -> Any: ...

    def fit_predict(self, df: Any) -> Any: ...


@runtime_checkable
class FeaturizerContract(Protocol):
    """A featurizer fitted on training data only, then applied to any partition."""

    def fit(self, df: Any) -> Any: ...

    def transform(self, df: Any) -> Any: ...
