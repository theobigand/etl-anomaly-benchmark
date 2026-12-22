"""Ground-truth validators for the tabular fault operators, written from the definitions.

A validator reads only the table before the injection, the table after it, the truth labels and the
requested count and severity; it never calls an operator and shares no helper with one. It checks
that the intended anomaly occurred and nothing else did:

- general checks of every operator: the shape, columns and index are unchanged, every labelled row
  exists and differs, no unlabelled row differs, the labels are unique, and the number of labels is
  the requested count;
- one definition check per operator, computed from the two tables (for example, that the changed
  cell of a ``scale`` row equals the factor times the original, that a ``duplicate_row`` row now
  equals
  another row of the table, or that the labelled rows of a ``collective_shift`` are closer to each
  other than random groups of the same size).

``validate`` returns a ``Validation`` with each check by name; ``passed`` is true only if all pass.
Operators without a validator are refused by name, so a new operator cannot enter the engine without
one (``VALIDATED`` is compared with the operator list in the tests).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from operator import ne

import numpy as np
import pandas as pd

CLOSE = 1e-9
LOCALITY_DRAWS = 200
LOCALITY_QUANTILE = 0.05
RANDOM_LOCAL_SEED = 12345


@dataclass
class Validation:
    operator: str
    checks: dict[str, bool] = field(default_factory=dict)
    notes: dict[str, object] = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return bool(self.checks) and all(self.checks.values())

    @property
    def failed(self) -> list[str]:
        return [name for name, ok in self.checks.items() if not ok]


def _same(a, b) -> bool:
    if pd.isna(a) and pd.isna(b):
        return True
    try:
        return bool(a == b)
    except (TypeError, ValueError):
        return False


def _diff(before: pd.DataFrame, after: pd.DataFrame) -> pd.DataFrame:
    """Boolean table, True where a cell differs (two missing cells are equal)."""
    after = after.set_axis(before.index)
    return before.astype(object).ne(after.astype(object)) & ~(before.isna() & after.isna())


def _usable(before: pd.DataFrame) -> list[str]:
    return [
        c
        for c in before.columns
        if pd.api.types.is_numeric_dtype(before[c])
        and not pd.api.types.is_bool_dtype(before[c])
        and before[c].nunique(dropna=True) > 1
    ]


def _general(v: Validation, before, after, truth: list[str], requested: int | None) -> dict:
    index = {str(i): i for i in before.index}
    v.checks["shape_and_columns_unchanged"] = (
        before.shape == after.shape
        and list(before.columns) == list(after.columns)
        and list(map(str, before.index)) == list(map(str, after.index))
    )
    v.checks["labels_unique_and_in_table"] = (
        len(set(truth)) == len(truth)
        and set(truth) <= set(index)
        and len(index) == len(before.index)
    )
    if not (v.checks["shape_and_columns_unchanged"] and v.checks["labels_unique_and_in_table"]):
        return {}
    diff = _diff(before, after)
    rows = [index[t] for t in truth]
    labelled = diff.index.isin(rows)
    v.checks["every_labelled_row_changed"] = (
        bool(diff.loc[rows].any(axis=1).all()) if rows else False
    )
    v.checks["no_unlabelled_row_changed"] = not bool(diff.loc[~labelled].to_numpy().any())
    if requested is not None:
        v.checks["requested_count_reached"] = len(truth) == requested
    return {r: [c for c, hit in diff.loc[r].items() if hit] for r in rows}


def _std(before: pd.DataFrame, column: str) -> float:
    return float(before[column].std())


def _close(a, b) -> bool:
    """Equal within CLOSE, absolute and relative to the second argument."""
    a, b = np.asarray(a, dtype="float64"), np.asarray(b, dtype="float64")
    return bool(np.all(np.abs(a - b) <= CLOSE * (1.0 + np.abs(b))))


def _single(changes: dict, columns: int = 1) -> bool:
    return all(len(c) == columns for c in changes.values())


def _check_shift(v, before, after, changes, severity):
    columns = {c[0] for c in changes.values() if c}
    v.checks["one_numeric_column_changed"] = _single(changes) and len(columns) == 1
    if v.checks["one_numeric_column_changed"]:
        column = next(iter(columns))
        delta = [after.at[r, column] - before.at[r, column] for r in changes]
        v.checks["shift_equals_severity_in_spreads"] = _close(
            delta, severity * _std(before, column)
        )


def _check_scale(v, before, after, changes, severity):
    columns = {c[0] for c in changes.values() if c}
    v.checks["one_numeric_column_changed"] = _single(changes) and len(columns) == 1
    if v.checks["one_numeric_column_changed"]:
        column = next(iter(columns))
        factor = severity or 10.0
        v.checks["value_equals_factor_times_original"] = all(
            _close(after.at[r, column], before.at[r, column] * factor) for r in changes
        )
        v.checks["original_was_not_zero"] = all(before.at[r, column] != 0 for r in changes)


def _check_shift_correlated(v, before, after, changes, severity):
    v.checks["at_least_two_columns_changed"] = all(len(c) >= 2 for c in changes.values())
    same = len({tuple(c) for c in changes.values()}) == 1
    v.checks["same_columns_in_every_row"] = same
    if v.checks["at_least_two_columns_changed"] and same:
        columns = next(iter(changes.values()))
        steps = np.array(
            [
                [(after.at[r, c] - before.at[r, c]) / _std(before, c) for c in columns]
                for r in changes
            ]
        )
        v.checks["displacement_norm_equals_severity"] = _close(
            np.sqrt((steps**2).sum(axis=1)), severity
        )
        v.checks["identical_displacement_in_every_row"] = _close(steps, steps[0])


def _locality(before, rows, columns) -> bool:
    space = before[columns].astype("float64")
    space = np.nan_to_num(((space - space.mean()) / space.std()).to_numpy())
    position = {r: i for i, r in enumerate(before.index)}
    chosen = space[[position[r] for r in rows]]

    def spread(points) -> float:
        d = points[:, None, :] - points[None, :, :]
        return float(np.sqrt((d**2).sum(axis=2)).mean())

    rng = np.random.default_rng(RANDOM_LOCAL_SEED)
    draws = [spread(space[rng.permutation(len(space))[: len(rows)]]) for _ in range(LOCALITY_DRAWS)]
    return spread(chosen) <= float(np.quantile(draws, LOCALITY_QUANTILE))


def _check_collective_shift(v, before, after, changes, severity):
    columns = {c[0] for c in changes.values() if c}
    v.checks["one_numeric_column_changed"] = _single(changes) and len(columns) == 1
    if v.checks["one_numeric_column_changed"]:
        column = next(iter(columns))
        delta = [after.at[r, column] - before.at[r, column] for r in changes]
        v.checks["identical_shift_in_every_row"] = _close(delta, delta[0])
        v.checks["shift_equals_severity_in_spreads"] = _close(
            delta, severity * _std(before, column)
        )
        if len(changes) >= 3:
            v.checks["rows_are_closer_than_random_groups"] = _locality(
                before, list(changes), _usable(before)
            )


def _check_missing(v, before, after, changes, conditional: bool):
    v.checks["exactly_one_cell_per_row"] = _single(changes)
    v.checks["cell_became_missing"] = all(
        len(c) == 1 and pd.isna(after.at[r, c[0]]) and not pd.isna(before.at[r, c[0]])
        for r, c in changes.items()
    )
    usable = _usable(before)
    if usable:
        condition = usable[0]
        v.checks["conditioning_column_untouched"] = all(
            condition not in c for c in changes.values()
        )
        if conditional:
            cut = float(before[condition].quantile(0.75))
            v.checks["rows_in_upper_quartile_of_condition"] = all(
                before.at[r, condition] >= cut for r in changes
            )


def _keys(frame: pd.DataFrame) -> list[tuple]:
    return [tuple(None if pd.isna(v) else v for v in row) for row in frame.to_numpy(dtype=object)]


def _check_duplicate(v, before, after, changes, tolerance: float | None):
    labelled = after.index.isin(list(changes))
    if tolerance is None:
        others = set(_keys(after.loc[~labelled]))
        v.checks["row_equals_an_unlabelled_row"] = all(
            k in others for k in _keys(after.loc[list(changes)])
        )
        v.checks["row_differed_before"] = all(
            map(ne, _keys(before.loc[list(changes)]), _keys(after.loc[list(changes)]))
        )
        return
    sources = before.loc[~labelled]
    found = []
    for r in changes:
        row = after.loc[r]
        mismatch = sources.ne(row) & ~(sources.isna() & row.isna().to_numpy())
        hit = False
        for s in mismatch.index[mismatch.sum(axis=1).to_numpy() == 1]:
            column = mismatch.columns[mismatch.loc[s].to_numpy()][0]
            if pd.api.types.is_numeric_dtype(before[column]):
                size = abs(float(row[column]) - float(sources.at[s, column]))
                if 0 < size <= tolerance * _std(before, column) * (1 + 1e-6):
                    hit = True
                    break
        found.append(hit)
    v.checks["exactly_one_cell_differs_from_a_source"] = all(found)


def _check_order(v, before, after, changes):
    v.checks["two_columns_exchanged"] = _single(changes, 2)
    if v.checks["two_columns_exchanged"]:
        pairs = {tuple(c) for c in changes.values()}
        v.checks["same_pair_in_every_row"] = len(pairs) == 1
        x, y = next(iter(pairs))
        both = before[[x, y]].dropna()
        low, high = (x, y) if (both[x] <= both[y]).all() else (y, x)
        v.checks["values_exchanged"] = all(
            np.isclose(before.at[r, low], after.at[r, high])
            and np.isclose(before.at[r, high], after.at[r, low])
            for r in changes
        )
        v.checks["pair_ordered_before_in_every_complete_row"] = bool(
            (both[low] <= both[high]).all() and (both[low] < both[high]).any()
        )
        v.checks["order_broken_in_labelled_rows"] = all(
            after.at[r, low] > after.at[r, high] for r in changes
        )


def _check_text(v, before, after, changes, kind: str):
    v.checks["exactly_one_cell_per_row"] = _single(changes)
    cells = [(r, c[0]) for r, c in changes.items() if len(c) == 1]
    v.notes["replaced_missing_cells"] = sum(pd.isna(before.at[r, c]) for r, c in cells)
    missing_ok = kind == "invalid_category"  # version 1.0 may overwrite a missing cell
    v.checks["cell_was_text_and_stays_text"] = all(
        (isinstance(before.at[r, c], str) or (missing_ok and pd.isna(before.at[r, c])))
        and isinstance(after.at[r, c], str)
        for r, c in cells
    )
    if not v.checks["cell_was_text_and_stays_text"]:
        return
    pairs = [(str(before.at[r, c]), str(after.at[r, c])) for r, c in cells]
    if kind == "invalid_category":
        v.checks["new_code_never_held_by_the_column"] = all(
            str(after.at[r, c]) not in set(before[c].dropna().astype(str)) for r, c in cells
        )
    elif kind == "malformed_format":
        v.checks["one_character_replaced_by_hash"] = all(
            len(a) == len(b) and sum(map(ne, a, b)) == 1 and "#" in b for a, b in pairs
        )
    elif kind == "representation_variant":
        v.checks["same_text_up_to_case_and_trailing_space"] = all(
            a.lower().strip() == b.lower().strip() and a != b for a, b in pairs
        )
    elif kind == "text_typo":
        v.checks["two_adjacent_characters_exchanged"] = all(
            sorted(a) == sorted(b)
            and sum(map(ne, a, b)) == 2
            and any(a[i] == b[i + 1] and a[i + 1] == b[i] for i in range(len(a) - 1))
            for a, b in pairs
        )


def _check_disguised(v, before, after, changes):
    v.checks["exactly_one_cell_per_row"] = _single(changes)
    v.checks["cell_not_missing_after"] = all(
        len(c) == 1 and not pd.isna(after.at[r, c[0]]) for r, c in changes.items()
    )
    v.checks["placeholder_absent_elsewhere_in_column"] = all(
        len(c) == 1 and after.at[r, c[0]] not in set(before[c[0]].dropna().to_numpy().tolist())
        for r, c in changes.items()
    )


def _exchanged(before, after, r, first, second) -> bool:
    """Value of ``first`` moved to ``second`` and back; an integer column keeps the integer part."""

    def moved(value, column):
        if pd.api.types.is_integer_dtype(before[column]) and not pd.isna(value):
            return float(int(value))
        return value

    return _same(moved(before.at[r, first], second), after.at[r, second]) and _same(
        moved(before.at[r, second], first), after.at[r, first]
    )


def _exact(before, after, changes) -> bool:
    """The two changed cells of every row hold each other's value unaltered."""
    return all(
        len(c) == 2
        and _same(before.at[r, c[0]], after.at[r, c[1]])
        and _same(before.at[r, c[1]], after.at[r, c[0]])
        for r, c in changes.items()
    )


def _check_misaligned(v, before, after, changes):
    v.checks["two_columns_exchanged"] = _single(changes, 2)
    v.checks["values_exchanged_up_to_integer_truncation"] = all(
        len(c) == 2 and _exchanged(before, after, r, c[0], c[1]) for r, c in changes.items()
    )
    v.notes["exchange_exact"] = _exact(before, after, changes)


VALIDATED = (
    "shift",
    "scale",
    "disguised_missing",
    "misaligned_fields",
    "invalid_category",
    "malformed_format",
    "shift_correlated",
    "collective_shift",
    "missing_random",
    "missing_conditional",
    "duplicate_row",
    "near_duplicate_row",
    "order_violation",
    "representation_variant",
    "text_typo",
    "misaligned_fields_v2",
    "embedded_value",
)


def validate(
    operator: str,
    before: pd.DataFrame,
    after: pd.DataFrame,
    truth: list[str],
    severity: float = 0.0,
    requested: int | None = None,
    near_tolerance: float = 0.05,
) -> Validation:
    """Check that ``after`` is ``before`` with exactly the anomaly of ``operator`` on ``truth``."""
    if operator not in VALIDATED:
        raise KeyError(f"no validator for operator {operator!r}")
    v = Validation(operator)
    changes = _general(v, before, after, truth, requested)
    if not changes:
        return v
    if operator == "shift":
        _check_shift(v, before, after, changes, severity)
    elif operator == "scale":
        _check_scale(v, before, after, changes, severity)
    elif operator == "disguised_missing":
        _check_disguised(v, before, after, changes)
    elif operator == "misaligned_fields":
        _check_misaligned(v, before, after, changes)
    elif operator == "embedded_value":
        v.checks["exactly_one_cell_per_row"] = _single(changes, 1)
        v.checks["another_value_of_the_row_is_appended"] = all(
            len(c) == 1
            and any(
                str(after.at[r, c[0]]) == f"{before.at[r, c[0]]} {before.at[r, other]}"
                for other in before.columns
                if other != c[0] and not pd.isna(before.at[r, other])
            )
            for r, c in changes.items()
        )
    elif operator == "misaligned_fields_v2":
        v.checks["two_columns_exchanged"] = _single(changes, 2)
        v.checks["exchange_is_exact"] = _exact(before, after, changes)
    elif operator in (
        "invalid_category",
        "malformed_format",
        "representation_variant",
        "text_typo",
    ):
        _check_text(v, before, after, changes, operator)
    elif operator == "shift_correlated":
        _check_shift_correlated(v, before, after, changes, severity)
    elif operator == "collective_shift":
        _check_collective_shift(v, before, after, changes, severity)
    elif operator in ("missing_random", "missing_conditional"):
        _check_missing(v, before, after, changes, operator == "missing_conditional")
    elif operator == "duplicate_row":
        _check_duplicate(v, before, after, changes, None)
    elif operator == "near_duplicate_row":
        _check_duplicate(v, before, after, changes, near_tolerance if severity == 0 else severity)
    elif operator == "order_violation":
        _check_order(v, before, after, changes)
    return v
