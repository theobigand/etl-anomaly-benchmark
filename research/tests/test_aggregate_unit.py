import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import aggregate_unit as au  # noqa: E402

CLEAN = au.synthetic(40, 0)


def test_clean_tables_break_no_constraint():
    assert au.violations(CLEAN) == {"rows": set(), "groups": set()}


@pytest.mark.parametrize("operator", au.OPERATORS)
def test_each_operator_is_validated_and_found_by_the_declared_rules(operator):
    faulty, truth = au.inject(CLEAN, operator, 3, 1)
    assert au.validate(CLEAN, faulty, operator, truth) == []
    found = au.violations(faulty)
    kind = "rows" if au.OPERATORS[operator][0] == "row" else "groups"
    assert found[kind] == set(truth) and len(truth) == 3
    assert au.inject(CLEAN, operator, 3, 1)[1] == truth
    assert au.violations(CLEAN) == {"rows": set(), "groups": set()}  # input untouched


@pytest.mark.parametrize("operator", au.OPERATORS)
def test_the_validator_rejects_wrong_labels_and_an_unchanged_pair(operator):
    faulty, truth = au.inject(CLEAN, operator, 2, 3)
    assert au.validate(CLEAN, faulty, operator, truth[:1])
    assert au.validate(CLEAN, CLEAN, operator, truth)
    assert au.validate(CLEAN, CLEAN, operator, [])


def test_refusals():
    with pytest.raises(au.Inapplicable, match="among"):
        au.inject(CLEAN, "aggregate_drift", 41, 0)
    with pytest.raises(au.Inapplicable, match="severity"):
        au.inject(CLEAN, "derived_mismatch", 1, 0, severity=0)
    broken, _ = au.inject(CLEAN, "aggregate_drift", 1, 0)
    with pytest.raises(au.Inapplicable, match="already"):
        au.inject(broken, "aggregate_drift", 1, 0)
    floats = {**CLEAN, "detail": CLEAN["detail"].astype({"price": float})}
    with pytest.raises(au.Inapplicable, match="integer"):
        au.inject(floats, "aggregate_drift", 1, 0)
    twice = {**CLEAN, "aggregate": pd.concat([CLEAN["aggregate"]] * 2)}
    with pytest.raises(au.Inapplicable, match="unique"):
        au.inject(twice, "aggregate_drift", 1, 0)
    with pytest.raises(ValueError):
        au.inject(CLEAN, "other", 1, 0)


def test_a_line_without_an_aggregate_row_is_a_broken_group():
    data = {"detail": CLEAN["detail"], "aggregate": CLEAN["aggregate"].drop(index=0)}
    assert au.violations(data)["groups"] == {0}


def test_the_synthetic_pair_is_pinned_for_a_seed():
    data = au.synthetic(3, 0)
    assert list(data) == ["detail", "aggregate"]
    assert data["detail"].to_dict("list") == {
        "group": [0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 2, 2, 2, 2],
        "quantity": [6, 6, 1, 2, 1, 4, 16, 13, 18, 10, 12, 19, 14, 13, 11],
        "price": [5643, 9357, 2845, 8176, 6741, 127, 4002, 8588, 5587, 432, 7672, 7323, 8481]
        + [1838, 983],
        "amount": [33858, 56142, 2845, 16352, 6741, 508, 64032, 111644, 100566, 4320, 92064]
        + [139137, 118734, 23894, 10813],
    }
    assert data["aggregate"].to_dict("list") == {
        "lines": [6, 5, 4],
        "total": [116446, 372626, 292578],
    }


@pytest.mark.parametrize(
    ("operator", "truth", "totals", "lines", "amount"),
    [
        ("aggregate_drift", [2, 3, 6], {2: 283078, 3: 129931, 6: 56208}, 27, 1370830),
        ("stale_aggregate", [2, 3, 6], {2: 257344, 3: 118119, 6: 51098}, 24, 1183027),
        ("derived_mismatch", [11, 13, 20], {2: 271124, 3: 118119, 4: 279626}, 27, 1399325),
    ],
)
def test_each_change_is_pinned_for_a_seed(operator, truth, totals, lines, amount):
    faulty, chosen = au.inject(au.synthetic(8, 0), operator, 3, 1)
    assert chosen == truth
    assert {k: int(faulty["aggregate"].total[k]) for k in totals} == totals
    assert (len(faulty["detail"]), int(faulty["detail"].amount.sum())) == (lines, amount)


def pair(rows):
    detail = pd.DataFrame(rows, columns=["group", "quantity", "price"])
    detail["amount"] = detail.quantity * detail.price
    return {"detail": detail, "aggregate": au.aggregate_of(detail)}


def test_eligibility_boundaries_and_smallest_changes():
    data = pair([(0, 1, 3), (0, 1, 4), (1, 1, 0)])
    assert au.inject(data, "stale_aggregate", 1, 0)[1] == [0]  # exactly two lines
    faulty, chosen = au.inject(data, "aggregate_drift", 1, 0)  # a zero total is not eligible
    assert chosen == [0] and faulty["aggregate"].total[0] == 8  # 7 + max(1, round(0.7))
    faulty, chosen = au.inject(data, "derived_mismatch", 3, 0)  # every line at once
    assert chosen == [0, 1, 2] and faulty["detail"].amount.tolist() == [4, 5, 1]
    assert au.inject(pair([(0, 1, 1)]), "aggregate_drift", 1, 0)[1] == [0]  # a total of one


@pytest.mark.parametrize(
    ("call", "message"),
    [
        (lambda: au.inject(CLEAN, "other", 1, 0), f"operator is one of {tuple(au.OPERATORS)}"),
        (
            lambda: au.inject(CLEAN, "aggregate_drift", 0, 0),
            "0 faults requested among 40 units",
        ),
        (
            lambda: au.inject(CLEAN, "derived_mismatch", 1, 0, 0),
            "severity is a positive relative error",
        ),
        (
            lambda: au.inject(
                au.inject(CLEAN, "aggregate_drift", 1, 0)[0], "aggregate_drift", 1, 0
            ),
            "the clean tables already break a constraint",
        ),
        (
            lambda: au.inject(
                {**CLEAN, "detail": CLEAN["detail"].astype({"price": float})},
                "aggregate_drift",
                1,
                0,
            ),
            "the constraints need integer columns without missing values",
        ),
        (
            lambda: au.inject(
                {**CLEAN, "aggregate": pd.concat([CLEAN["aggregate"]] * 2)}, "aggregate_drift", 1, 0
            ),
            "line and group identifiers must be unique",
        ),
    ],
)
def test_refusal_messages(call, message):
    with pytest.raises(ValueError) as caught:
        call()
    assert str(caught.value) == message


def test_the_validator_names_every_failed_check():
    assert au.validate(CLEAN, CLEAN, "stale_aggregate", []) == ["at_least_one_unit_is_labelled"]
    faulty, truth = au.inject(CLEAN, "aggregate_drift", 1, 0)
    moved = {**faulty, "detail": faulty["detail"].iloc[1:].assign(quantity=0)}
    assert au.validate(CLEAN, moved, "aggregate_drift", truth) == [
        "exactly_the_labelled_units_break_a_constraint",
        "lines_are_only_removed_by_the_stale_aggregate",
        "untouched_columns_are_unchanged",
    ]


def test_a_single_line_group_is_never_stale_and_severity_does_not_apply_to_it():
    data = pair([(0, 1, 3), (0, 1, 4), (1, 1, 5)])
    with pytest.raises(au.Inapplicable, match="1 units"):
        au.inject(data, "stale_aggregate", 2, 0)
    assert au.inject(data, "stale_aggregate", 1, 0, severity=0)[1] == [0]
