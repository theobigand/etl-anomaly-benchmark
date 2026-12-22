"""A detail table with its aggregate: declared constraints, fault operators and their validator.

Amounts are integers (cents), so every constraint is exact. Two declared constraints: a detail
amount is the product of two other columns (cross-column), and each aggregate row holds the line
count and amount sum of its group (aggregation level).
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

import numpy as np
import pandas as pd

#: operator -> (fault unit, what it breaks)
OPERATORS = {
    "aggregate_drift": ("group", "the aggregate amount differs from the sum of its lines"),
    "stale_aggregate": ("group", "a line is gone and the aggregate still counts it"),
    "derived_mismatch": ("row", "a line amount is not quantity times price"),
}
DETAIL = ("group", "quantity", "price", "amount")
AGGREGATE = ("lines", "total")


class Inapplicable(ValueError):
    """The tables cannot carry the requested fault."""


def synthetic(groups: int, seed: int) -> dict[str, pd.DataFrame]:
    """A consistent pair: 2 to 6 lines per group."""
    rng = np.random.default_rng(seed)
    keys = np.repeat(np.arange(groups), rng.integers(2, 7, groups))
    detail = pd.DataFrame(
        {
            "group": keys,
            "quantity": rng.integers(1, 20, len(keys)),
            "price": rng.integers(100, 10_000, len(keys)),
        }
    )
    detail["amount"] = detail["quantity"] * detail["price"]
    return {"detail": detail, "aggregate": aggregate_of(detail)}


def aggregate_of(detail: pd.DataFrame) -> pd.DataFrame:
    return detail.groupby("group").agg(lines=("amount", "size"), total=("amount", "sum"))


def violations(data: dict[str, pd.DataFrame]) -> dict[str, set]:
    """The declared-constraint detector: broken lines and broken groups. Reads no label."""
    detail, aggregate = data["detail"], data["aggregate"]
    rows = detail.index[detail["amount"] != detail["quantity"] * detail["price"]]
    found = aggregate_of(detail).reindex(aggregate.index, fill_value=0)
    groups = aggregate.index[(found != aggregate[list(AGGREGATE)]).any(axis=1)]
    orphan = set(detail["group"]) - set(aggregate.index)
    return {"rows": set(rows), "groups": set(groups) | orphan}


def _check(data: dict[str, pd.DataFrame]) -> None:
    detail, aggregate = data["detail"], data["aggregate"]
    columns = [detail[c] for c in DETAIL] + [aggregate[c] for c in AGGREGATE]
    if not all(pd.api.types.is_integer_dtype(c) for c in columns):
        raise Inapplicable("the constraints need integer columns without missing values")
    if not (detail.index.is_unique and aggregate.index.is_unique):
        raise Inapplicable("line and group identifiers must be unique")
    if any(violations(data).values()):
        raise Inapplicable("the clean tables already break a constraint")


def inject(
    data: dict[str, pd.DataFrame], operator: str, faults: int, seed: int, severity: float = 0.1
) -> tuple[dict[str, pd.DataFrame], list]:
    """Faulty copies of both tables and the identifiers of the changed units."""
    if operator not in OPERATORS:
        raise ValueError(f"operator is one of {tuple(OPERATORS)}")
    _check(data)
    detail, aggregate = data["detail"].copy(), data["aggregate"].copy()
    if operator == "derived_mismatch":
        candidates = list(detail.index)
    elif operator == "stale_aggregate":
        candidates = list(aggregate.index[aggregate["lines"] >= 2])
    else:
        candidates = list(aggregate.index[aggregate["total"] != 0])
    if not 0 < faults <= len(candidates):
        raise Inapplicable(f"{faults} faults requested among {len(candidates)} units")
    if operator != "stale_aggregate" and not severity > 0:
        raise Inapplicable("severity is a positive relative error")
    rng = np.random.default_rng(seed)
    chosen = sorted(candidates[i] for i in rng.choice(len(candidates), faults, replace=False))
    for unit in chosen:
        if operator == "aggregate_drift":
            total = int(aggregate.at[unit, "total"])
            aggregate.at[unit, "total"] = total + max(1, round(abs(total) * severity))
        elif operator == "stale_aggregate":
            lines = detail.index[detail["group"] == unit]
            detail = detail.drop(index=lines[int(rng.integers(len(lines)))])
        else:
            amount = int(detail.at[unit, "amount"])
            step = max(1, round(abs(amount) * severity))
            detail.at[unit, "amount"] = amount + step
            # the aggregate follows the changed line, so only the cross-column rule is broken
            aggregate.at[detail.at[unit, "group"], "total"] += step
    return {"detail": detail, "aggregate": aggregate}, chosen


def validate(
    clean: dict[str, pd.DataFrame], faulty: dict[str, pd.DataFrame], operator: str, truth: list
) -> list[str]:
    """Checks that failed, computed row by row without the detector's code. Empty is valid."""
    sums: dict[Any, list[int]] = defaultdict(lambda: [0, 0])
    broken_rows = set()
    for line, row in faulty["detail"].iterrows():
        sums[row["group"]][0] += 1
        sums[row["group"]][1] += int(row["amount"])
        if int(row["quantity"]) * int(row["price"]) != int(row["amount"]):
            broken_rows.add(line)
    broken_groups = {
        key
        for key, row in faulty["aggregate"].iterrows()
        if [int(row["lines"]), int(row["total"])] != sums[key]
    }
    by_row = OPERATORS[operator][0] == "row"
    checks = {
        "exactly_the_labelled_units_break_a_constraint": (broken_rows, broken_groups)
        == ((set(truth), set()) if by_row else (set(), set(truth))),
        "lines_are_only_removed_by_the_stale_aggregate": len(clean["detail"])
        - len(faulty["detail"])
        == (len(truth) if operator == "stale_aggregate" else 0),
        "untouched_columns_are_unchanged": clean["detail"]
        .loc[faulty["detail"].index, ["group", "quantity", "price"]]
        .equals(faulty["detail"][["group", "quantity", "price"]]),
        "at_least_one_unit_is_labelled": bool(truth),
    }
    return [name for name, passed in checks.items() if not passed]
