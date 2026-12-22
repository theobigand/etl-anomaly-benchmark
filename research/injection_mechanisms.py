"""Additional and independent injection mechanisms for the tabular unit (P-TAB).

Every operator follows the ``FaultInjector`` contract of ``injection_rows``: ``(data, seed, count)``
(plus ``severity`` where a magnitude exists) to ``(changed data, truth row labels)``; the input is
never modified, only the named rows differ, the same seed gives the same result, and a table that
cannot carry the fault raises ``ValueError`` (the engine turns it into an inapplicable run, not a
zero).

Each mechanism has an explicit identity and version in ``MECHANISMS``. Mechanisms of one ``pair``
differ in exactly one stated property so that a difference in detector behaviour can be attributed
to it: the same column, the same magnitude and the same detection unit, with a different generation
process.

- ``shift`` (``injection``/engine, existing): additive, one column, rows drawn at random.
- ``shift_correlated``: additive on several columns along the correlation structure of the data, so
  the row moves jointly; the Euclidean displacement in standard deviations equals the severity.
- ``collective_shift``: the same additive shift of the same column as ``shift``, but on a group of
  rows that are neighbours of each other in the standardised numeric space (a local, collective
  anomaly), not on rows drawn at random.
- ``missing_random`` and ``missing_conditional``: a cell becomes missing in a row drawn at random,
  or in a row whose conditioning column lies in its upper quartile (missingness that depends on
  the data); the other columns are the targets in both.
- ``duplicate_row`` and ``near_duplicate_row``: a row takes the values of another row of the
  partition exactly, or with one numeric cell perturbed by a small fraction of its spread.
- ``order_violation``: for a numeric pair that is ordered in the whole partition, the two values of
  a row are exchanged so the invariant fails (a cross-field rule violation).
- ``representation_variant`` and ``text_typo``: a text value keeps its meaning but changes form
  (case or a trailing space), or two adjacent characters of it are exchanged.

Applicability: columns are the numeric ones with at least two distinct values
(``usable_numeric``) or
the text ones with at least two distinct values (``injection_rows.text_columns``); tables that lack
them refuse the operator.
"""

from __future__ import annotations

from dataclasses import dataclass

import injection_rows as ir
import numpy as np
import pandas as pd

QUARTILE = 0.75
NEAR_DUPLICATE_SEVERITY = 0.05
SHIFT_COLUMNS = 3


@dataclass(frozen=True)
class Mechanism:
    name: str
    identity: str
    version: str
    family: str
    leaf: str
    pair: str
    severity: float | None
    needs: str
    description: str


MECHANISMS: dict[str, Mechanism] = {
    m.name: m
    for m in (
        Mechanism(
            "shift_correlated",
            "M-TAB-SHIFT-JOINT",
            "1.0",
            "displacement",
            "D2",
            "shift",
            4.0,
            "two numeric columns",
            "joint additive shift along the correlation signs, Euclidean displacement = severity",
        ),
        Mechanism(
            "collective_shift",
            "M-TAB-SHIFT-GROUP",
            "1.0",
            "displacement",
            "D12",
            "shift",
            4.0,
            "one numeric column",
            "the shift of the first numeric column on a group of mutual neighbours",
        ),
        Mechanism(
            "missing_random",
            "M-TAB-MISSING-RANDOM",
            "1.0",
            "missingness",
            "D4",
            "missing_conditional",
            None,
            "two columns, one numeric",
            "a cell of a randomly drawn row becomes missing",
        ),
        Mechanism(
            "missing_conditional",
            "M-TAB-MISSING-COND",
            "1.0",
            "missingness",
            "D4",
            "missing_random",
            None,
            "two columns, one numeric",
            "a cell becomes missing in rows whose conditioning column is in its upper quartile",
        ),
        Mechanism(
            "duplicate_row",
            "M-TAB-DUP-EXACT",
            "1.0",
            "duplication",
            "D3",
            "near_duplicate_row",
            None,
            "two rows that differ",
            "a row takes the exact values of another row",
        ),
        Mechanism(
            "near_duplicate_row",
            "M-TAB-DUP-NEAR",
            "1.0",
            "duplication",
            "D11",
            "duplicate_row",
            NEAR_DUPLICATE_SEVERITY,
            "one numeric column",
            "a row takes the values of another row with one numeric cell perturbed slightly",
        ),
        Mechanism(
            "order_violation",
            "M-TAB-ORDER",
            "1.0",
            "invariant",
            "M1",
            "misaligned_fields",
            None,
            "a numeric pair ordered in the partition",
            "the two ordered values of a row are exchanged",
        ),
        Mechanism(
            "representation_variant",
            "M-TAB-REPR-VARIANT",
            "1.0",
            "text",
            "D9",
            "malformed_format",
            None,
            "a text column",
            "a text value changes case, or gains a trailing space when it has no letter",
        ),
        Mechanism(
            "text_typo",
            "M-TAB-TYPO",
            "1.0",
            "text",
            "D8",
            "malformed_format",
            None,
            "a text column",
            "two adjacent different characters of a text value are exchanged",
        ),
        Mechanism(
            "misaligned_fields_v2",
            "M-TAB-SWAP-EFFECTIVE",
            "2.0",
            "consistency",
            "D10",
            "misaligned_fields",
            None,
            "two numeric columns",
            "exact exchange of two present, different numeric values: every labelled row changes",
        ),
        Mechanism(
            "embedded_value",
            "M-TAB-EMBEDDED",
            "1.0",
            "consistency",
            "D14",
            "misaligned_fields",
            None,
            "a text column and another column",
            "a text cell also carries the value of another column of the same row",
        ),
    )
}


def usable_numeric(data: pd.DataFrame) -> list[str]:
    """Numeric, non-boolean columns with at least two distinct values, in table order."""
    return [
        c
        for c in data.columns
        if pd.api.types.is_numeric_dtype(data[c])
        and not pd.api.types.is_bool_dtype(data[c])
        and data[c].nunique() > 1
    ]


def _check(count: int, available: int) -> None:
    if count < 1:
        raise ValueError("count must be at least 1")
    if count > available:
        raise ValueError(f"count {count} exceeds the {available} eligible rows")


def _floats(out: pd.DataFrame, columns: list[str]) -> None:
    for c in columns:
        out[c] = out[c].astype("float64")


def shift_correlated(data, seed: int, count: int, severity: float = 4.0):
    """Shift up to three numeric columns of each chosen row together, along their correlations."""
    numeric = usable_numeric(data)
    if len(numeric) < 2:
        raise ValueError("a joint shift needs two numeric columns")
    columns = numeric[:SHIFT_COLUMNS]
    complete = data.index[data[columns].notna().all(axis=1).to_numpy()]
    _check(count, len(complete))
    rng = np.random.default_rng(seed)
    rows = [complete[i] for i in rng.permutation(len(complete))[:count]]
    corr = np.nan_to_num(data[columns].corr().iloc[0].to_numpy())
    signs = np.where(corr < 0, -1.0, 1.0)
    out = data.copy()
    _floats(out, columns)
    for i, column in enumerate(columns):
        step = severity / np.sqrt(len(columns)) * float(data[column].std())
        out.loc[rows, column] = out.loc[rows, column] + signs[i] * step
    return out, rows


def collective_shift(data, seed: int, count: int, severity: float = 4.0):
    """Shift the first numeric column of a group of mutual neighbours by the severity in spreads."""
    numeric = usable_numeric(data)
    if not numeric:
        raise ValueError("a collective shift needs a numeric column")
    column = numeric[0]
    present = np.flatnonzero(data[column].notna().to_numpy())
    _check(count, len(present))
    space = data[numeric].astype("float64")
    space = ((space - space.mean()) / space.std()).fillna(0.0).to_numpy()
    anchor = int(present[int(np.random.default_rng(seed).integers(len(present)))])
    distance = ((space[present] - space[anchor]) ** 2).sum(axis=1)
    rows = [data.index[present[i]] for i in np.lexsort((np.arange(len(present)), distance))[:count]]
    out = data.copy()
    _floats(out, [column])
    out.loc[rows, column] = out.loc[rows, column] + severity * float(data[column].std())
    return out, rows


def _missing(data, seed: int, count: int, conditional: bool):
    numeric = usable_numeric(data)
    if not numeric or data.shape[1] < 2:
        raise ValueError("missingness needs two columns, one of them numeric")
    condition = numeric[0]
    targets = [c for c in data.columns if c != condition]
    eligible = data.index[data[condition].notna().to_numpy()]
    if conditional:
        cut = float(data[condition].quantile(QUARTILE))
        eligible = data.index[(data[condition] >= cut).to_numpy()]
    rng = np.random.default_rng(seed)
    _check(count, len(eligible))
    rows = [eligible[i] for i in rng.permutation(len(eligible))[:count]]
    out = data.copy()
    chosen = {}
    for row in rows:
        present = [c for c in targets if not pd.isna(data.loc[row, c])]
        if not present:
            raise ValueError("a chosen row has no non-missing target cell")
        chosen[row] = present[int(rng.integers(len(present)))]
    for column in set(chosen.values()):
        if pd.api.types.is_numeric_dtype(out[column]):
            out[column] = out[column].astype("float64")
    for row, column in chosen.items():
        out.loc[row, column] = np.nan
    return out, rows


def missing_random(data, seed: int, count: int):
    """Set one cell of each randomly drawn row to missing."""
    return _missing(data, seed, count, False)


def missing_conditional(data, seed: int, count: int):
    """Set one cell of each row of the upper quartile of the conditioning column to missing."""
    return _missing(data, seed, count, True)


def _differs(data: pd.DataFrame, a, b) -> bool:
    x, y = data.loc[a], data.loc[b]
    return bool((x.ne(y) & ~(x.isna() & y.isna())).any())


def _copy_rows(data, seed: int, count: int, perturb: float | None):
    if len(data) < 2 * count:
        raise ValueError(f"count {count} needs at least {2 * count} rows")
    numeric = usable_numeric(data)
    if perturb is not None and not numeric:
        raise ValueError("a near duplicate needs a numeric column")
    rng = np.random.default_rng(seed)
    order = [data.index[i] for i in rng.permutation(len(data))]
    targets, sources = order[:count], order[count:]
    out = data.copy()
    if perturb is not None:
        _floats(out, numeric)
    done = []
    for target in targets:
        source = next((s for s in sources if _differs(data, target, s)), None)
        if source is None:
            continue
        sources.remove(source)
        out.loc[target] = data.loc[source].to_numpy()
        if perturb is not None:
            present = [c for c in numeric if not pd.isna(out.loc[target, c])]
            if not present:
                out.loc[target] = data.loc[target].to_numpy()
                continue
            column = present[int(rng.integers(len(present)))]
            sign = float(rng.choice([1.0, -1.0]))
            out.loc[target, column] = float(out.loc[target, column]) + sign * perturb * float(
                data[column].std()
            )
        done.append(target)
    if len(done) < count:
        raise ValueError("too few rows differ from a possible source row")
    return out, done


def duplicate_row(data, seed: int, count: int):
    """Make each chosen row an exact copy of another row of the partition."""
    return _copy_rows(data, seed, count, None)


def near_duplicate_row(data, seed: int, count: int, severity: float = NEAR_DUPLICATE_SEVERITY):
    """Copy another row into each chosen row, one numeric cell moved by ``severity`` spreads."""
    return _copy_rows(data, seed, count, severity)


def ordered_pair(data: pd.DataFrame) -> tuple[str, str] | None:
    """The numeric pair ``(low, high)`` ordered on every complete row, with the most strict rows."""
    best, best_n = None, 0
    numeric = [
        c
        for c in data.columns
        if pd.api.types.is_numeric_dtype(data[c]) and not pd.api.types.is_bool_dtype(data[c])
    ]
    for i, a in enumerate(numeric):
        for b in numeric[i + 1 :]:
            both = data[[a, b]].dropna()
            for low, high in ((a, b), (b, a)):
                strict = int((both[low] < both[high]).sum())
                if len(both) and (both[low] <= both[high]).all() and strict > best_n:
                    best, best_n = (low, high), strict
    return best


def order_violation(data, seed: int, count: int):
    """Exchange the two values of an ordered numeric pair in each chosen row."""
    pair = ordered_pair(data)
    if pair is None:
        raise ValueError("no numeric pair is ordered on every complete row")
    low, high = pair
    eligible = data.index[(data[low] < data[high]).to_numpy()]
    _check(count, len(eligible))
    rng = np.random.default_rng(seed)
    rows = [eligible[i] for i in rng.permutation(len(eligible))[:count]]
    out = data.copy()
    _floats(out, [low, high])
    first, second = (
        data.loc[rows, low].to_numpy("float64"),
        data.loc[rows, high].to_numpy("float64"),
    )
    out.loc[rows, low], out.loc[rows, high] = second, first
    return out, rows


def misaligned_fields_v2(data, seed: int, count: int):
    """Version 2 of the column exchange: only pairs of present, different values are chosen."""
    columns = usable_numeric(data)
    if len(columns) < 2:
        raise ValueError("two numeric columns are needed")
    values = data[columns].to_numpy("float64")
    rng = np.random.default_rng(seed)
    out = data.copy()
    _floats(out, columns)
    done = []
    for i in rng.permutation(len(data)):
        first, second = rng.permutation(len(columns))[:2]
        a, b = values[i, first], values[i, second]
        if np.isnan(a) or np.isnan(b) or a == b:
            continue
        row = data.index[i]
        out.loc[row, columns[first]], out.loc[row, columns[second]] = b, a
        done.append(row)
        if len(done) == count:
            return out, done
    raise ValueError("count exceeds the rows whose two chosen fields differ")


def embedded_value(data, seed: int, count: int):
    """Append the value of another column of the same row to one text cell."""
    columns = ir.text_columns(data)
    if not columns or data.shape[1] < 2:
        raise ValueError("a text column and another column are needed")
    rng = np.random.default_rng(seed)
    out = data.copy()
    for column in columns:
        if isinstance(out[column].dtype, pd.CategoricalDtype):
            out[column] = out[column].astype(object)  # a new code is not a category
    done = []
    for i in rng.permutation(len(data)):
        row = data.index[i]
        column = columns[int(rng.integers(len(columns)))]
        others = [c for c in data.columns if c != column and not pd.isna(data.loc[row, c])]
        if pd.isna(data.loc[row, column]) or not others:
            continue
        source = others[int(rng.integers(len(others)))]
        out.loc[row, column] = f"{data.loc[row, column]} {data.loc[row, source]}"
        done.append(row)
        if len(done) == count:
            return out, done
    raise ValueError("count exceeds the rows with a text cell and another value")


def _text_rows(data, seed: int, count: int, fits):
    columns = ir.text_columns(data)
    if not columns:
        raise ValueError("no text or categorical column with two distinct values")
    rng = np.random.default_rng(seed)
    out = data.copy()
    for column in columns:
        if isinstance(out[column].dtype, pd.CategoricalDtype):
            out[column] = out[column].astype(object)  # a new code is not a category
    done = []
    for i in rng.permutation(len(data)):
        row = data.index[i]
        column = columns[int(rng.integers(len(columns)))]
        value = data.loc[row, column]
        if pd.isna(value):
            continue
        new = fits(str(value))
        if new is None or new == str(value):
            continue
        out.loc[row, column] = new
        done.append(row)
        if len(done) == count:
            return out, done
    raise ValueError("count exceeds the rows with a text cell this operator can change")


def _variant(text: str) -> str | None:
    swapped = text.swapcase()
    return swapped if swapped != text else text + " "


def _typo(text: str) -> str | None:
    spots = [i for i in range(len(text) - 1) if text[i] != text[i + 1]]
    if not spots:
        return None
    i = spots[len(text) % len(spots)]
    return text[:i] + text[i + 1] + text[i] + text[i + 2 :]


def representation_variant(data, seed: int, count: int):
    """Change the case of one text value per chosen row (a trailing space when it has no letter)."""
    return _text_rows(data, seed, count, _variant)


def text_typo(data, seed: int, count: int):
    """Exchange two adjacent different characters of one text value per chosen row."""
    return _text_rows(data, seed, count, _typo)
