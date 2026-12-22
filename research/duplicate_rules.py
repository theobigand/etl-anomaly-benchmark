"""Duplicate detection baselines: distance to the closest other record.

Two scopes, never to be compared as if they held the same information:

- ``batch`` (transductive): the closest other row of the scored batch. It reads the whole batch,
  so it sees both members of a pair and cannot tell the copy from the original.
- ``history`` (inductive): the closest training row. It can only find replays of past records.

The distance adds squared differences of numeric columns, in training standard deviations, to one
per differing other column; two missing cells are equal, one missing cell counts as a difference.
An exact duplicate has distance 0 and the highest score. No key, label or domain rule is used:
legitimate repeated records are flagged too.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist

SCOPES = ("batch", "history")
CHUNK = 500
MISSING = "\0missing"  # a missing cell of a non-numeric column, equal to itself


class DuplicateDistance:
    def __init__(self, scope: str) -> None:
        if scope not in SCOPES:
            raise ValueError(f"scope is one of {SCOPES}")
        self.scope = scope

    def fit(self, frame: pd.DataFrame) -> DuplicateDistance:
        self.numeric = [
            c
            for c in frame.columns
            if pd.api.types.is_numeric_dtype(frame[c]) and not pd.api.types.is_bool_dtype(frame[c])
        ]
        self.other = [c for c in frame.columns if c not in self.numeric]
        values = frame[self.numeric].astype("float64")
        self.mean = values.mean().fillna(0.0)
        self.std = values.std(ddof=0).replace(0.0, 1.0).fillna(1.0)
        self.history = frame
        return self

    def _encode(self, frame: pd.DataFrame, codes: dict[str, dict]) -> tuple[np.ndarray, ...]:
        values = frame[self.numeric].astype("float64")
        scaled = ((values - self.mean) / self.std).fillna(0.0).to_numpy()
        missing = values.isna().to_numpy()
        text = frame[self.other].astype("string").fillna(MISSING)
        coded = (
            np.column_stack([text[c].map(codes[c]).to_numpy("float64") for c in self.other])
            if self.other
            else np.zeros((len(frame), 0))
        )
        return np.hstack([scaled, missing]), coded

    def score(self, frame: pd.DataFrame) -> pd.Series:
        reference = frame if self.scope == "batch" else self.history
        codes = {}
        for column in self.other:
            seen = pd.concat([frame[column], reference[column]]).astype("string")
            codes[column] = {v: i for i, v in enumerate(seen.fillna(MISSING).unique())}
        left, left_text = self._encode(frame, codes)
        right, right_text = self._encode(reference, codes)
        closest = np.empty(len(frame))
        for start in range(0, len(frame), CHUNK):
            stop = min(start + CHUNK, len(frame))
            distance = cdist(left[start:stop], right, "sqeuclidean")
            if self.other:
                distance += cdist(left_text[start:stop], right_text, "hamming") * len(self.other)
            if self.scope == "batch":
                distance[np.arange(stop - start), np.arange(start, stop)] = np.inf
            closest[start:stop] = distance.min(axis=1)
        return pd.Series(-closest, index=[str(i) for i in frame.index])
