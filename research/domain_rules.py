"""Constraint rules from domain knowledge: the domain oracle of the rules-versus-models comparison.

The oracle states what a practitioner who knows the domain would state, and takes it from the
complete clean table (every row, before any partition or fault). That is more information than a
learned detector or a train-derived rule has, so a comparison against it is an upper bound on what
domain knowledge buys, never an equal-information comparison. It says nothing about what obtaining
that knowledge costs (see ``docs/roadmap/HUMAN_RULE_COST_PROTOCOL_2026-12-21.md``).

Seven constraint classes, each producing a per-row violation count:
``schema`` (a numeric column holds numbers, a text column holds text), ``allowed_values`` (a
text column with at most ``MAX_DOMAIN`` levels holds one of them), ``format`` (the character-class
pattern of a text value occurs in the domain), ``range`` (a numeric value lies within the domain
minimum and maximum), ``nullability`` (a column without missing values in the domain has none),
``uniqueness`` (a text or whole-number column whose values are all distinct in the domain has no
repeated value among the scored rows; such a column is also a key), ``consistency`` (numeric
pairs ordered ``a <= b`` in every domain row stay ordered).
"""

from __future__ import annotations

from itertools import combinations

import numpy as np
import pandas as pd
import representations as rep

MAX_DOMAIN = 50
MAX_PAIRS = 30
CLASSES = (
    "schema",
    "allowed_values",
    "format",
    "range",
    "nullability",
    "uniqueness",
    "consistency",
)


def _integer_valued(series: pd.Series) -> bool:
    """A key candidate is a text or whole-number column; distinct measurements are not keys."""
    return bool((series % 1 == 0).all())


class DomainOracleRules:
    def __init__(self, domain: pd.DataFrame) -> None:
        self.domain = domain
        self.numeric: list[str] = []
        self.text: list[str] = []
        self.allowed: dict[str, set[str]] = {}
        self.patterns: dict[str, set[str]] = {}
        self.ranges: dict[str, tuple[float, float]] = {}
        self.not_null: set[str] = set()
        self.unique: set[str] = set()
        self.ordered: list[tuple[str, str]] = []
        self.fitted = False

    def fit(self, _train: pd.DataFrame | None = None) -> DomainOracleRules:
        """Read the constraints from the domain table; the training rows play no part."""
        d = self.domain
        self.numeric = rep._numeric_columns(d)
        self.text = [c for c in d.columns if c not in self.numeric]
        for col in self.text:
            values = d[col].dropna().astype(str)
            if values.nunique() <= MAX_DOMAIN:
                self.allowed[col] = set(values)
            self.patterns[col] = set(values.map(rep.pattern))
        for col in self.numeric:
            lo, hi = d[col].min(), d[col].max()
            if pd.notna(lo) and pd.notna(hi):
                self.ranges[col] = (float(lo), float(hi))
        self.not_null = {c for c in d.columns if not d[c].isna().any()}
        self.unique = {
            c
            for c in d.columns
            if d[c].notna().all()
            and d[c].nunique() == len(d)
            and len(d) > 1
            and (c in self.text or _integer_valued(d[c]))
        }
        pairs = []
        for a, b in combinations(self.numeric, 2):
            both = d[[a, b]].dropna()
            if len(both) and (both[a] <= both[b]).all() and (both[a] < both[b]).any():
                pairs.append((a, b))
            elif len(both) and (both[b] <= both[a]).all() and (both[b] < both[a]).any():
                pairs.append((b, a))
            if len(pairs) >= MAX_PAIRS:
                break
        self.ordered = pairs
        self.fitted = True
        return self

    def counts(self) -> dict[str, int]:
        """How many constraints each class holds on this table."""
        return {
            "schema": len(self.numeric) + len(self.text),
            "allowed_values": len(self.allowed),
            "format": len(self.patterns),
            "range": len(self.ranges),
            "nullability": len(self.not_null),
            "uniqueness": len(self.unique),
            "consistency": len(self.ordered),
        }

    def violations(self, df: pd.DataFrame) -> dict[str, np.ndarray]:
        """Per class, the number of violated constraints of each row of ``df``."""
        if not self.fitted:
            raise RuntimeError("DomainOracleRules must be fitted before scoring")
        n = len(df)
        out = {name: np.zeros(n) for name in CLASSES}
        for col in self.numeric:
            if col in df:
                numbers = pd.to_numeric(df[col], errors="coerce")
                out["schema"] += (numbers.isna() & df[col].notna()).to_numpy(dtype=float)
        for col in self.text:
            if col in df:
                out["schema"] += (
                    df[col]
                    .map(lambda v: not pd.isna(v) and not isinstance(v, str))
                    .to_numpy(dtype=float)
                )
                present = df[col].dropna().astype(str)
                idx = df[col].notna().to_numpy()
                if col in self.allowed:
                    bad = ~present.isin(self.allowed[col]).to_numpy()
                    out["allowed_values"][idx] += bad
                bad = ~present.map(rep.pattern).isin(self.patterns[col]).to_numpy()
                out["format"][idx] += bad
        for col, (lo, hi) in self.ranges.items():
            if col in df:
                x = pd.to_numeric(df[col], errors="coerce")
                out["range"] += ((x < lo) | (x > hi)).to_numpy(dtype=float)
        for col in self.not_null:
            if col in df:
                out["nullability"] += df[col].isna().to_numpy(dtype=float)
        for col in self.unique:
            if col in df:
                repeated = df[col].notna() & df[col].duplicated(keep=False)
                out["uniqueness"] += repeated.to_numpy(dtype=float)
        for a, b in self.ordered:
            if a in df and b in df:
                x, y = pd.to_numeric(df[a], errors="coerce"), pd.to_numeric(df[b], errors="coerce")
                out["consistency"] += (x > y).to_numpy(dtype=float)
        return out

    def score(self, df: pd.DataFrame) -> pd.Series:
        total = sum(self.violations(df).values())
        return pd.Series(np.asarray(total, dtype=float), index=[str(i) for i in df.index])
