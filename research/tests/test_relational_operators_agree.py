"""The two referential-integrity operators keep the same invariants (#138, T425 of #131).

``fault_protocols.break_foreign_key`` (a count of faults on one numeric key, used by the synthetic
unit runner and the PostgreSQL experiment) and ``relational_faults.inject_orphans`` (the declared-
key operator of T425: composite and polymorphic keys, a severity share) select rows differently
but must agree on what a referential fault is.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fault_protocols as fp  # noqa: E402
import relational_faults as rf  # noqa: E402

PARENT = pd.DataFrame({"parent_id": np.arange(1, 21)})


def _child():
    refs = np.random.default_rng(3).integers(1, 21, 60)
    refs[:2] = [900, 901]  # natural orphans
    return pd.DataFrame({"parent_id": refs, "payload": np.arange(60)})


def _protocol(child, seed):
    out, rows, baseline = fp.break_foreign_key(
        child, "parent_id", set(PARENT["parent_id"]), 5, seed
    )
    mask = np.zeros(len(child), dtype=bool)
    mask[rows] = True
    return out, mask, baseline


def _declared(child, seed):
    fk = rf.ForeignKey("child", ("parent_id",), "parent", ("parent_id",))
    out, mask = rf.inject_orphans(
        fk, {"parent": PARENT, "child": child}, child, 0, np.random.default_rng(seed)
    )
    return (
        out,
        mask,
        [int(i) for i in np.flatnonzero(~child["parent_id"].isin(PARENT["parent_id"]))],
    )


@pytest.mark.parametrize(
    "operator", [_protocol, _declared], ids=["fault_protocols", "relational_faults"]
)
def test_the_operator_breaks_only_resolvable_rows_and_labels_exactly_those(operator):
    child = _child()
    out, mask, baseline = operator(child, 7)
    changed = out["parent_id"].to_numpy() != child["parent_id"].to_numpy()
    assert changed.sum() > 0
    assert (changed == mask).all()  # the labelled rows are exactly the rows that changed
    assert not mask[baseline].any()  # a natural orphan is never chosen
    assert (
        child["parent_id"].isin(PARENT["parent_id"])[mask].all()
    )  # only resolvable rows were broken


@pytest.mark.parametrize(
    "operator", [_protocol, _declared], ids=["fault_protocols", "relational_faults"]
)
def test_a_broken_reference_resolves_to_no_parent_and_natural_orphans_are_untouched(operator):
    child = _child()
    out, mask, baseline = operator(child, 7)
    assert not out["parent_id"][mask].isin(PARENT["parent_id"]).any()
    assert (out["parent_id"].to_numpy()[baseline] == child["parent_id"].to_numpy()[baseline]).all()
    assert (out["payload"] == child["payload"]).all()  # nothing but the reference column changed


@pytest.mark.parametrize(
    "operator", [_protocol, _declared], ids=["fault_protocols", "relational_faults"]
)
def test_the_input_is_not_modified_and_a_seed_gives_the_same_fault(operator):
    child = _child()
    before = child.copy()
    first = operator(child, 11)
    assert child.equals(before)
    again = operator(child, 11)
    assert first[0].equals(again[0]) and (first[1] == again[1]).all()
    other = operator(child, 12)
    assert not (other[1] == first[1]).all()
