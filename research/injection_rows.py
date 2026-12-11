"""Row-level extraction faults on a numeric table: disguised missing values and misaligned fields.

Two operators of taxonomy v0.2 that rule baselines can and cannot see (D7, D10). Both follow the
``FaultInjector`` contract: ``(data, seed, count)`` to ``(changed data, truth row labels)``, the
input is never modified, only the named rows differ, the same seed gives the same result.

- ``disguised_missing``: one cell of each chosen row is replaced by a placeholder from
  ``SENTINELS`` that the column does not use anywhere else, so the cell is not missing in the
  table's own sense (no NaN) and a missing-value check does not see it.
- ``misaligned_fields``: two columns of each chosen row exchange their values (a shifted or swapped
  extraction); the row keeps its multiset of values. Rows whose swapped values are equal are not
  eligible, because nothing would change.

The operators are not wired into a protocol: using one needs a protocol decision and an exposure
decision (docs/research/etl_anomaly_taxonomy_external_mapping.md, requirement 1).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

SENTINELS: tuple[float, ...] = (-999.0, -99.0, -1.0, 0.0, 99.0, 999.0, 9999.0)


def _check(data: pd.DataFrame, count: int) -> None:
    if not 0 < count <= len(data):
        raise ValueError(f"count must be between 1 and the number of rows ({len(data)})")


def disguised_missing(data: pd.DataFrame, seed: int, count: int) -> tuple[pd.DataFrame, list]:
    """Replace one cell of ``count`` rows by a sentinel its column never otherwise holds."""
    _check(data, count)
    rng = np.random.default_rng(seed)
    free = {}
    for column in data.columns:
        used = set(data[column].dropna().to_numpy().tolist())
        sentinel = next((s for s in SENTINELS if s not in used), None)
        if sentinel is not None:
            free[column] = sentinel
    if not free:
        raise ValueError("no free sentinel in any column")
    columns = sorted(free)
    rows = [data.index[i] for i in rng.choice(len(data), size=count, replace=False)]
    out = data.copy()
    for row in rows:
        column = columns[int(rng.integers(len(columns)))]
        out.loc[row, column] = free[column]
    return out, rows


def misaligned_fields(data: pd.DataFrame, seed: int, count: int) -> tuple[pd.DataFrame, list]:
    """Exchange the values of two columns inside ``count`` rows."""
    _check(data, count)
    if data.shape[1] < 2:
        raise ValueError("misaligned fields need at least two columns")
    rng = np.random.default_rng(seed)
    values = data.to_numpy(copy=True)
    picks = []
    for position in rng.permutation(len(data)):
        pair = rng.choice(data.shape[1], size=2, replace=False)
        if values[position, pair[0]] != values[position, pair[1]]:
            picks.append((int(position), int(pair[0]), int(pair[1])))
        if len(picks) == count:
            break
    if len(picks) < count:
        raise ValueError("count exceeds the rows whose two chosen fields differ")
    out = data.copy()
    for position, first, second in picks:
        row = data.index[position]
        out.loc[row, data.columns[first]] = values[position, second]
        out.loc[row, data.columns[second]] = values[position, first]
    return out, [data.index[p] for p, _, _ in picks]
