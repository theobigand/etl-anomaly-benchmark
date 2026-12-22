import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import aggregate_unit as au  # noqa: E402
import obs_failures as of  # noqa: E402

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
    with pytest.raises(of.InapplicableFailure, match="among"):
        au.inject(CLEAN, "aggregate_drift", 41, 0)
    with pytest.raises(of.InapplicableFailure, match="severity"):
        au.inject(CLEAN, "derived_mismatch", 1, 0, severity=0)
    broken, _ = au.inject(CLEAN, "aggregate_drift", 1, 0)
    with pytest.raises(of.InapplicableFailure, match="already"):
        au.inject(broken, "aggregate_drift", 1, 0)
    floats = {**CLEAN, "detail": CLEAN["detail"].astype({"price": float})}
    with pytest.raises(of.InapplicableFailure, match="integer"):
        au.inject(floats, "aggregate_drift", 1, 0)
    twice = {**CLEAN, "aggregate": pd.concat([CLEAN["aggregate"]] * 2)}
    with pytest.raises(of.InapplicableFailure, match="unique"):
        au.inject(twice, "aggregate_drift", 1, 0)
    with pytest.raises(ValueError):
        au.inject(CLEAN, "other", 1, 0)


def test_a_line_without_an_aggregate_row_is_a_broken_group():
    data = {"detail": CLEAN["detail"], "aggregate": CLEAN["aggregate"].drop(index=0)}
    assert au.violations(data)["groups"] == {0}
