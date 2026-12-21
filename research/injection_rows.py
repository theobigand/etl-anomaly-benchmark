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


def text_columns(data: pd.DataFrame) -> list[str]:
    """Columns that hold text or categories and at least two distinct values."""
    return [
        c
        for c in data.columns
        if not pd.api.types.is_numeric_dtype(data[c])
        and not pd.api.types.is_bool_dtype(data[c])
        and data[c].dropna().nunique() >= 2
    ]


def _text_picks(
    data: pd.DataFrame, seed: int, count: int
) -> tuple[np.random.Generator, list, list]:
    _check(data, count)
    columns = text_columns(data)
    if not columns:
        raise ValueError("no text or categorical column with two distinct values")
    rng = np.random.default_rng(seed)
    rows = [data.index[i] for i in rng.choice(len(data), size=count, replace=False)]
    return rng, columns, rows


def invalid_category(data: pd.DataFrame, seed: int, count: int) -> tuple[pd.DataFrame, list]:
    """Replace one text cell of ``count`` rows by a code the column has never held."""
    rng, columns, rows = _text_picks(data, seed, count)
    out = data.copy()
    for number, row in enumerate(rows):
        column = columns[int(rng.integers(len(columns)))]
        used = set(data[column].dropna().astype(str))
        code = f"ERR_{number}"
        while code in used:
            code += "_"
        out.loc[row, column] = code
    return out, rows


def malformed_format(data: pd.DataFrame, seed: int, count: int) -> tuple[pd.DataFrame, list]:
    """Break the format of one text cell per row: its middle character becomes ``#``.

    The value keeps its length and most of its shape, so it differs from every domain value only in
    the character classes of its pattern. A row whose chosen cell is empty, one character long or
    already of that shape is skipped for the next row."""
    rng, columns, rows = _text_picks(data, seed, min(len(data), count * 4))
    out = data.copy()
    done: list = []
    for row in rows:
        column = columns[int(rng.integers(len(columns)))]
        value = data.loc[row, column]
        if pd.isna(value) or len(str(value)) < 2:
            continue
        text = str(value)
        middle = len(text) // 2
        broken = text[:middle] + "#" + text[middle + 1 :]
        if broken == text:
            continue
        out.loc[row, column] = broken
        done.append(row)
        if len(done) == count:
            return out, done
    raise ValueError("count exceeds the rows with a text cell of two or more characters")
