"""Second mechanisms for four non-tabular faults (#339), beside the historical operators.

Each changes what a detector can see, not only an intensity: missing values arrive as one block, a
column freezes on one value, a column spreads around an unchanged mean, a series level ramps up.
The historical operators are untouched. Validators recompute the property without the injector.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

#: name -> (historical operator it complements, severity at the three levels)
MECHANISMS = {
    "null_block": ("null_spike", (0.1, 0.3, 1.0)),  # share of one column, consecutive rows
    "stuck_value": ("silent_corruption", (0.2, 0.5, 1.0)),  # share of rows holding one value
    "spread_change": ("distribution_shift", (1.5, 2.0, 3.0)),  # factor around the batch mean
}


class Ineffective(ValueError):
    """The batch cannot show the requested fault."""


def apply(
    batch: pd.DataFrame, mechanism: str, level: int, rng: np.random.Generator, time: str
) -> pd.DataFrame:
    """A faulty copy of one load; one numeric column changes, the time column never."""
    if mechanism not in MECHANISMS:
        raise ValueError(f"unknown mechanism {mechanism}")
    value = MECHANISMS[mechanism][1][level]
    columns = [c for c in batch.columns if c != time and batch[c].nunique() > 1]
    if not columns:
        raise Ineffective("every column is constant")
    column = columns[int(rng.integers(len(columns)))]
    out = batch.copy()
    values = out[column].to_numpy(dtype=float, copy=True)
    n = len(values)
    hit = max(2, int(round(n * value))) if mechanism != "spread_change" else n
    start = int(rng.integers(n - min(hit, n) + 1))
    block = slice(start, start + hit)
    if mechanism == "null_block":
        values[block] = np.nan
    elif mechanism == "stuck_value":
        values[block] = values[start]
    else:
        mean = np.nanmean(values)
        values = mean + value * (values - mean)
    out[column] = values
    if out[column].equals(batch[column].astype(float)):
        raise Ineffective(f"{mechanism} left column {column} unchanged")
    return out


def validate(
    before: pd.DataFrame, after: pd.DataFrame, mechanism: str, level: int, time: str
) -> list[str]:
    """Checks that failed; empty is valid."""
    value = MECHANISMS[mechanism][1][level]
    n = len(before)
    if before.shape != after.shape or list(before.columns) != list(after.columns):
        return ["shape_kept"]
    a, b = before.reset_index(drop=True), after.reset_index(drop=True)
    changed = [c for c in a.columns if not a[c].astype(object).equals(b[c].astype(object))]
    if len(changed) != 1 or changed[0] == time:
        return ["exactly_one_value_column_changed"]
    old = a[changed[0]].to_numpy(dtype=float)
    new = b[changed[0]].to_numpy(dtype=float)
    moved = np.flatnonzero(~((old == new) | (np.isnan(old) & np.isnan(new))))
    hit = max(2, int(round(n * value))) if mechanism != "spread_change" else n
    checks = {}
    if mechanism == "null_block":
        missing = np.flatnonzero(np.isnan(new) & ~np.isnan(old))
        checks["only_missing_values_added"] = len(missing) == len(moved)
        checks["one_block_of_the_requested_size"] = moved[-1] - moved[0] < hit <= np.isnan(new).sum()
    elif mechanism == "stuck_value":
        checks["changed_rows_hold_one_value"] = len(np.unique(new[moved])) == 1
        checks["within_one_block_of_the_requested_size"] = moved[-1] - moved[0] < hit
    else:
        checks["mean_kept"] = bool(np.isclose(np.nanmean(new), np.nanmean(old)))
        checks["spread_scaled"] = bool(np.isclose(np.nanstd(new), value * np.nanstd(old)))
    return [name for name, passed in checks.items() if not passed]


def ramp(
    series: np.ndarray, start: int, length: int, peak: float
) -> tuple[np.ndarray, tuple[int, int]]:
    """A level that rises linearly to ``peak`` over the window; the truth is that window."""
    if start < 0 or length < 2 or start + length > len(series) or peak == 0:
        raise Ineffective("a ramp needs a window of two or more rows inside the series and a peak")
    out = np.array(series, dtype=float)
    out[start : start + length] += peak * np.arange(1, length + 1) / length
    return out, (start, start + length)
