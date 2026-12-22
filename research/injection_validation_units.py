"""Definition-based validators for the operators outside the tabular engine.

Each check is written from the definition of the fault and compares the data before and after,
without calling the operator. Window, sequence, nested-record and relational operators are
validated against their labels; batch and pipeline mechanisms against the delivered batch. The
result type and its meaning are those of ``injection_validation``. Negative controls are in the
tests: an unchanged input, an extra change and a wrong magnitude are rejected.
"""

from __future__ import annotations

import ast
from collections import Counter

import numpy as np
import pandas as pd
from injection_validation import CLOSE, Validation

WINDOW_SIZES = {"level_shift": 6.0, "spike": 8.0}


def _rows(frame: pd.DataFrame) -> list[tuple]:
    values = frame.astype(object).where(frame.notna(), None)
    return [tuple(r) for r in values.to_numpy(dtype=object)]


def _frames_equal(a: pd.DataFrame, b: pd.DataFrame) -> bool:
    return list(map(str, a.columns)) == list(map(str, b.columns)) and _rows(a) == _rows(b)


def windows(v: Validation, operator, before, after, truth, severity, requested, window) -> None:
    v.checks["shape_kept"] = before.shape == after.shape
    if not v.checks["shape_kept"]:
        return
    names = [str(c) for c in before.columns]
    old = before.to_numpy("float64")
    new = after.to_numpy("float64")
    changed = ~np.isclose(old, new, rtol=0, atol=CLOSE, equal_nan=True)
    labels = [ast.literal_eval(t) for t in truth]
    v.checks["labels_are_distinct_windows"] = len(set(truth)) == len(truth) and all(
        name in names and 0 <= w < len(before) // window for name, w in labels
    )
    if not v.checks["labels_are_distinct_windows"]:
        return
    v.checks["requested_count"] = requested is None or len(truth) == requested
    allowed = np.zeros_like(changed)
    size = severity or WINDOW_SIZES[operator]
    offsets = []
    for name, w in labels:
        column = names.index(name)
        start, length = w * window, window
        if operator == "spike":
            start, length = start + window // 2, 1
        allowed[start : start + length, column] = True
        spread = float(np.nanstd(old[:, column], ddof=1)) or 1.0
        delta = new[start : start + length, column] - old[start : start + length, column]
        delta = delta[~np.isnan(delta)]
        offsets.append(
            bool(len(delta)) and bool(np.allclose(delta, size * spread, rtol=1e-6, atol=CLOSE))
        )
    v.checks["only_labelled_cells_changed"] = not (changed & ~allowed).any()
    v.checks["offset_has_the_requested_size"] = all(offsets)


def sequences(v: Validation, operator, before, after, truth, severity, requested) -> None:
    v.checks["same_sequences"] = set(before) == set(after)
    if not v.checks["same_sequences"]:
        return
    labelled = set(truth)
    v.checks["labels_are_sequences"] = labelled <= set(before) and len(labelled) == len(truth)
    v.checks["requested_count"] = requested is None or len(truth) == requested
    v.checks["unlabelled_unchanged"] = all(
        before[n] == after[n] for n in before if n not in labelled
    )
    if not v.checks["labels_are_sequences"]:
        return
    if operator == "drop_event":
        dropped = int(severity)

        def removed(a, b) -> bool:
            return len(b) == len(a) - dropped and any(
                a[:i] + a[i + dropped :] == b for i in range(len(a) - dropped + 1)
            )

        v.checks["one_block_of_the_requested_size_removed"] = all(
            removed(list(before[n]), list(after[n])) for n in labelled
        )
        return

    def swapped(a, b) -> bool:
        if len(a) != len(b):
            return False
        at = [i for i, (x, y) in enumerate(zip(a, b, strict=True)) if x != y]
        return len(at) == 2 and at[1] == at[0] + 1 and a[at[0]] == b[at[1]] and a[at[1]] == b[at[0]]

    v.checks["one_adjacent_pair_exchanged"] = all(
        swapped(list(before[n]), list(after[n])) for n in labelled
    )


def nested(v: Validation, retype: bool, before, after, truth, requested) -> None:
    v.checks["same_records"] = len(before) == len(after)
    if not v.checks["same_records"]:
        return
    labels = dict(ast.literal_eval(t) for t in truth)
    v.checks["labels_are_distinct_records"] = len(labels) == len(truth)
    v.checks["requested_count"] = requested is None or len(truth) == requested
    v.checks["unlabelled_unchanged"] = all(
        before[i] == after[i] for i in range(len(before)) if i not in labels
    )

    def faulted(a, b, parts) -> bool:
        head, rest = parts[0], parts[1:]
        if not isinstance(a, dict) or not isinstance(b, dict) or head not in a:
            return False
        others = {k: x for k, x in a.items() if k != head}
        if {k: x for k, x in b.items() if k != head} != others:
            return False
        if rest:
            return head in b and faulted(a[head], b[head], rest)
        if not retype:
            return head not in b
        return head in b and isinstance(a[head], str) != isinstance(b[head], str)

    v.checks["path_removed_or_retyped_and_nothing_else"] = all(
        faulted(before[i], after[i], path.split(".")) for i, path in labels.items()
    )


def relational(v: Validation, wrong: bool, before, after, truth, requested) -> None:
    child, new = before["child"], after["child"]
    v.checks["parent_unchanged"] = _frames_equal(before["parent"], after["parent"])
    v.checks["child_shape_kept"] = child.shape == new.shape and list(child.index) == list(new.index)
    if not v.checks["child_shape_kept"]:
        return
    old, now = child.astype(object), new.astype(object)
    moved = old.ne(now) & ~(old.isna() & now.isna())
    hit = {str(i) for i in moved.index[moved.any(axis=1)]}
    v.checks["labels_are_the_changed_rows"] = hit == set(truth) and len(set(truth)) == len(truth)
    v.checks["requested_count"] = requested is None or len(truth) == requested
    v.checks["only_the_reference_changed"] = [c for c in moved.columns if moved[c].any()] in (
        [],
        ["parent_id"],
    )
    keys = set(before["parent"]["parent_id"])
    rows = moved.any(axis=1)
    v.checks["old_reference_resolved"] = bool(child.loc[rows, "parent_id"].isin(keys).all())
    if wrong:  # a valid but wrong reference: integrity still holds
        v.checks["new_reference_exists"] = bool(new.loc[rows, "parent_id"].isin(keys).all())
    else:
        v.checks["new_reference_is_absent"] = not new.loc[rows, "parent_id"].isin(keys).any()


def validate_orphans(
    before: pd.DataFrame,
    after: pd.DataFrame,
    mask: np.ndarray,
    column: str,
    share: float,
    resolved: np.ndarray,
    parent_keys: pd.Series,
) -> Validation:
    """Validate broken references of a delivered child load (``relational_faults.inject_orphans``).

    ``resolved`` marks the rows whose reference resolved before the fault; natural orphans are
    never labelled. ``column`` is the reference column that was replaced.
    """
    v = Validation("orphans")
    v.checks["shape_kept"] = before.shape == after.shape and list(before.index) == list(after.index)
    v.checks["one_flag_per_row"] = len(mask) == len(before)
    if not (v.checks["shape_kept"] and v.checks["one_flag_per_row"]):
        return v
    old, new = before.astype(object), after.astype(object)
    moved = (old.ne(new) & ~(old.isna() & new.isna())).to_numpy()
    at = list(before.columns).index(column)
    v.checks["labels_are_the_changed_rows"] = bool((moved.any(axis=1) == mask).all())
    v.checks["only_the_reference_changed"] = not np.delete(moved, at, axis=1).any()
    v.checks["only_resolving_rows_broken"] = bool(resolved[mask].all())
    v.checks["new_reference_is_absent"] = not after.loc[mask, column].isin(set(parent_keys)).any()
    v.checks["requested_share"] = int(mask.sum()) == min(
        int(resolved.sum()), max(1, int(round(share * len(before))))
    )
    return v


def validate_units(
    protocol: str,
    operator: str,
    before,
    after,
    truth: list[str],
    severity: float = 0.0,
    requested: int | None = None,
    window: int = 0,
) -> Validation:
    """Validate an injection of the event-window, sequence, nested or relational unit."""
    v = Validation(f"{protocol}:{operator}")
    if protocol == "P-TS":
        name = "spike" if operator == "spike" else "level_shift"
        windows(v, name, before, after, truth, severity, requested, window)
    elif protocol == "P-SEQ":
        sequences(v, operator, before, after, truth, severity, requested)
    elif protocol == "P-NEST":
        nested(v, operator == "type_change", before, after, truth, requested)
    elif protocol == "P-REL":
        relational(v, operator == "wrong_parent", before, after, truth, requested)
    else:
        raise KeyError(f"no validator for protocol {protocol!r}")
    return v


def validate_batch(
    mechanism: str,
    value: float,
    before: pd.DataFrame,
    after: pd.DataFrame,
    history: list[pd.DataFrame],
    sd: pd.Series,
    time: str,
) -> Validation:
    """Validate one delivered batch; ``value`` is the severity of the level that was applied."""
    v = Validation(mechanism)
    n = len(before)
    columns = [c for c in before.columns if c != time]
    old = _rows(before)
    if mechanism == "partial_load":
        keep = max(2, int(round(n * value)))
        rest = iter(old)
        v.checks["rows_are_an_ordered_subset"] = all(r in rest for r in _rows(after))
        v.checks["requested_count"] = len(after) == keep
        v.checks["batch_changed"] = len(after) < n
    elif mechanism == "duplicate_load":
        extra = max(1, int(round(n * value)))
        new = _rows(after)
        v.checks["original_rows_kept"] = new[:n] == old
        v.checks["requested_count"] = len(new) == n + extra
        v.checks["added_rows_are_copies"] = not Counter(new[n:]) - Counter({r: extra for r in old})
        v.checks["batch_changed"] = len(new) > n
    elif mechanism == "stale_batch":
        lag = min(int(value), len(history))
        v.checks["batch_is_the_earlier_load"] = _frames_equal(
            after, history[-lag] if lag else before
        )
        v.checks["batch_changed"] = not _frames_equal(after, before)
    elif mechanism == "schema_drop":
        count = max(1, len(columns) // 3) if value == -1 else min(int(value), len(columns) - 1)
        gone = [c for c in before.columns if c not in after.columns]
        v.checks["requested_count"] = len(gone) == count and time not in gone
        v.checks["other_columns_unchanged"] = set(after.columns) <= set(before.columns) and (
            _frames_equal(before[list(after.columns)], after)
        )
        v.checks["batch_changed"] = bool(gone)
    else:
        v.checks["shape_kept"] = before.shape == after.shape and list(before.columns) == list(
            after.columns
        )
        if not v.checks["shape_kept"]:
            return v
        a, b = before.set_axis(range(n)), after.set_axis(range(n))
        x, y = a[columns].astype(object), b[columns].astype(object)
        moved = x.ne(y) & ~(x.isna() & y.isna())
        touched = [c for c in columns if moved[c].any()]
        v.checks["time_unchanged"] = bool((a[time] == b[time]).all())
        v.checks["batch_changed"] = bool(touched)
        if mechanism == "null_spike":
            hit = max(1, int(round(n * value)))
            v.checks["one_column"] = len(touched) <= 1
            v.checks["only_missing_values_added"] = all(
                b.loc[moved[c], c].isna().all() for c in touched
            )
            v.checks["requested_count"] = bool(touched) and (
                int(b[touched[0]].isna().sum()) >= hit and int(moved[touched[0]].sum()) <= hit
            )
        elif mechanism in ("unit_change", "distribution_shift"):
            v.checks["one_column"] = len(touched) == 1
            if len(touched) == 1:
                c = touched[0]
                was = a[c].to_numpy("float64")
                want = was * value if mechanism == "unit_change" else was + value * float(sd[c])
                v.checks["requested_magnitude"] = bool(
                    np.allclose(b[c].to_numpy("float64"), want, equal_nan=True)
                )
        elif mechanism == "silent_corruption":
            v.checks["at_most_two_columns"] = len(touched) <= 2
            v.checks["values_of_each_column_preserved"] = all(
                Counter(x[c].fillna("missing")) == Counter(y[c].fillna("missing")) for c in touched
            )
            v.checks["no_more_rows_than_requested"] = int(moved.any(axis=1).sum()) <= max(
                2, int(round(n * value))
            )
        else:
            raise KeyError(f"no validator for mechanism {mechanism!r}")
    return v


def validate_pipeline(
    mechanism: str, before: pd.DataFrame, after: pd.DataFrame, rows: list[int], factor: float
) -> Validation:
    """Validate a fault of the raw pipeline stage; ``rows`` are the positions of the truth."""
    v = Validation(mechanism)
    n = len(before)
    v.checks["labels_are_distinct"] = len(set(rows)) == len(rows) and bool(rows)
    if mechanism == "duplicate_rows":
        new = _rows(after)
        v.checks["original_rows_kept"] = new[:n] == _rows(before)
        v.checks["labels_are_the_appended_rows"] = sorted(rows) == list(range(n, len(new)))
        v.checks["appended_rows_are_copies"] = all(r in new[:n] for r in new[n:])
    elif mechanism == "univariate_outlier":
        v.checks["shape_kept"] = before.shape == after.shape
        if not v.checks["shape_kept"]:
            return v
        x, y = before.astype(object), after.astype(object)
        x.index, y.index = range(n), range(n)
        moved = x.ne(y) & ~(x.isna() & y.isna())
        v.checks["labels_are_the_changed_rows"] = sorted(
            np.flatnonzero(moved.any(axis=1))
        ) == sorted(rows)
        v.checks["only_amount_changed"] = [c for c in moved.columns if moved[c].any()] == ["amount"]
        was = before["amount"].to_numpy("float64")[rows]
        v.checks["requested_magnitude"] = bool(
            np.allclose(after["amount"].to_numpy("float64")[rows], was * factor, rtol=1e-6)
        )
    else:
        raise KeyError(f"no validator for mechanism {mechanism!r}")
    return v
