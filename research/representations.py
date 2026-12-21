"""Tabular representations for the learned detectors: numeric only, and numeric plus encoded text.

Both fit on the training rows only and transform any frame with the fitted statistics, so a category
or a format first seen at scoring time is represented, not dropped. ``NumericOnly`` is the original
preprocessing of the numeric detectors (numeric columns, training medians for missing values).
``Encoded`` adds, per column, what a numeric view discards: a missingness indicator, the training
frequency and an unseen flag of text values, one-hot indicators for text columns with few levels,
the character-class pattern of each text value (a format-validity indicator and its training
frequency) and two text-error signals (share of non-alphanumeric characters, length deviation).
Missing counts and duplicate multiplicity are shared with the default featurizer of the engine.
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter

import numpy as np
import pandas as pd

ONE_HOT_LEVELS = 8
REPRESENTATIONS = ("typed", "numeric_only", "encoded")


def _numeric_columns(df: pd.DataFrame) -> list[str]:
    return [
        c
        for c in df.columns
        if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c])
    ]


def pattern(value: object) -> str:
    """Character-class pattern of a value: runs of letters, digits and each other character."""
    text = str(value)
    text = re.sub(r"[A-Z]+", "A", text)
    text = re.sub(r"[a-z]+", "a", text)
    return re.sub(r"[0-9]+", "9", text)


def _duplicates(df: pd.DataFrame) -> np.ndarray:
    keys = [
        hashlib.sha256("|".join("" if pd.isna(v) else str(v) for v in row).encode()).hexdigest()
        for row in df.itertuples(index=False, name=None)
    ]
    counts = Counter(keys)
    return np.array([float(counts[k] - 1) for k in keys], dtype=float)


class NumericOnly:
    """Numeric columns with training medians for missing values; nothing else."""

    def __init__(self) -> None:
        self.numeric_cols: list[str] = []
        self.medians: dict[str, float] = {}

    def fit(self, df: pd.DataFrame) -> NumericOnly:
        self.numeric_cols = _numeric_columns(df)
        if not self.numeric_cols:
            raise ValueError("numeric-only representation needs a numeric column")
        self.medians = {
            c: float(df[c].median()) if df[c].notna().any() else 0.0 for c in self.numeric_cols
        }
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        cols = {
            f"num__{c}": pd.to_numeric(df[c], errors="coerce")
            .fillna(self.medians[c])
            .to_numpy(dtype=float)
            for c in self.numeric_cols
        }
        return pd.DataFrame(cols, index=[str(i) for i in df.index])


class Encoded:
    """Numeric columns plus indicators and encodings of missingness, text values and formats."""

    def __init__(self, one_hot_levels: int = ONE_HOT_LEVELS) -> None:
        self.one_hot_levels = one_hot_levels
        self.numeric_cols: list[str] = []
        self.text_cols: list[str] = []
        self.medians: dict[str, float] = {}
        self.freq: dict[str, dict[str, float]] = {}
        self.pattern_freq: dict[str, dict[str, float]] = {}
        self.levels: dict[str, list[str]] = {}
        self.length: dict[str, tuple[float, float]] = {}

    def fit(self, df: pd.DataFrame) -> Encoded:
        if df.empty or len(df.columns) == 0:
            raise ValueError("representation needs at least one row and column")
        self.numeric_cols = _numeric_columns(df)
        self.text_cols = [c for c in df.columns if c not in self.numeric_cols]
        self.medians = {
            c: float(df[c].median()) if df[c].notna().any() else 0.0 for c in self.numeric_cols
        }
        for col in self.text_cols:
            values = df[col].dropna().astype(str)
            total = float(max(len(values), 1))
            counts = values.value_counts()
            self.freq[col] = {str(k): float(v) / total for k, v in counts.items()}
            patterns = values.map(pattern).value_counts()
            self.pattern_freq[col] = {str(k): float(v) / total for k, v in patterns.items()}
            self.levels[col] = sorted(counts.index.astype(str))[: self.one_hot_levels]
            if len(counts) > self.one_hot_levels:
                self.levels[col] = []
            lengths = values.str.len().to_numpy(dtype=float)
            self.length[col] = (
                float(lengths.mean()) if len(lengths) else 0.0,
                float(max(lengths.std(), 1.0)) if len(lengths) else 1.0,
            )
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        cols: dict[str, np.ndarray] = {}
        for col in self.numeric_cols:
            series = pd.to_numeric(df[col], errors="coerce")
            cols[f"num__{col}"] = series.fillna(self.medians[col]).to_numpy(dtype=float)
            cols[f"missing__{col}"] = series.isna().to_numpy(dtype=float)
        for col in self.text_cols:
            raw = df[col]
            missing = raw.isna().to_numpy()
            text = raw.astype(str).to_numpy()
            freq, seen_patterns = self.freq[col], self.pattern_freq[col]
            cols[f"missing__{col}"] = missing.astype(float)
            cols[f"cat_freq__{col}"] = np.array(
                [0.0 if m else freq.get(t, 0.0) for t, m in zip(text, missing, strict=True)]
            )
            cols[f"cat_unseen__{col}"] = np.array(
                [0.0 if m else float(t not in freq) for t, m in zip(text, missing, strict=True)]
            )
            shapes = [pattern(t) for t in text]
            cols[f"fmt_unseen__{col}"] = np.array(
                [
                    0.0 if m else float(p not in seen_patterns)
                    for p, m in zip(shapes, missing, strict=True)
                ]
            )
            cols[f"fmt_freq__{col}"] = np.array(
                [
                    0.0 if m else seen_patterns.get(p, 0.0)
                    for p, m in zip(shapes, missing, strict=True)
                ]
            )
            nonalnum = [
                0.0 if m else sum(not ch.isalnum() for ch in t) / max(len(t), 1)
                for t, m in zip(text, missing, strict=True)
            ]
            mean, std = self.length[col]
            lengths = [
                0.0 if m else abs(len(t) - mean) / std for t, m in zip(text, missing, strict=True)
            ]
            cols[f"nonalnum_share__{col}"] = np.array(nonalnum)
            cols[f"length_dev__{col}"] = np.array(lengths)
            for level in self.levels[col]:
                cols[f"is__{col}__{level}"] = np.array(
                    [float(not m and t == level) for t, m in zip(text, missing, strict=True)]
                )
        cols["meta__missing_count"] = df.isna().sum(axis=1).to_numpy(dtype=float)
        cols["meta__duplicate_multiplicity"] = _duplicates(df)
        return pd.DataFrame(cols, index=[str(i) for i in df.index])


def make(name: str):
    """The representation named ``numeric_only`` or ``encoded``."""
    if name == "numeric_only":
        return NumericOnly()
    if name == "encoded":
        return Encoded()
    raise ValueError(f"unknown representation {name!r}")
