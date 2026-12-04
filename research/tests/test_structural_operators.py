"""Structural operators of study E2: P-SEQ event drop, P-NEST type change and path-scoped fit."""

from __future__ import annotations

import protocol_engine as pe
import pytest
import unit_executor as ue
from obs_failures import InapplicableFailure


def _traces(n=30, length=6):
    return {f"case-{i:02d}": [f"e{j}" for j in range(length)] for i in range(n)}


def _records(n=40):
    return [{"id": i, "meta": {"owner": {"name": f"o{i}", "n": i + 1}}} for i in range(n)]


def test_drop_event_removes_exactly_severity_events_from_each_labelled_trace():
    data = _traces()
    out, truth = pe._inject_test("P-SEQ", data, 5, 3, operator="drop_event", severity=2.0)
    assert len(truth) == 5 and truth == sorted(truth)
    for name in truth:
        assert len(out[name]) == len(data[name]) - 2
    for name in data:
        if name not in truth:
            assert out[name] == data[name]
    assert pe.injected_units_changed("P-SEQ", data, out, truth)


def test_drop_event_is_deterministic_and_leaves_the_input_untouched():
    data = _traces()
    snapshot = {k: list(v) for k, v in data.items()}
    first = pe._inject_test("P-SEQ", data, 4, 9, operator="drop_event", severity=1.0)
    again = pe._inject_test("P-SEQ", data, 4, 9, operator="drop_event", severity=1.0)
    assert first == again and data == snapshot


def test_drop_event_only_labels_traces_long_enough_to_keep_an_event():
    data = {f"short-{i}": ["a", "b"] for i in range(10)} | _traces(10, 5)
    out, truth = pe._inject_test("P-SEQ", data, 6, 1, operator="drop_event", severity=3.0)
    assert all(name.startswith("case-") for name in truth)
    assert all(len(out[name]) == 2 for name in out if name.startswith("short-"))


def test_drop_event_fails_when_no_trace_can_lose_that_many_events():
    data = {f"t{i}": ["a", "b"] for i in range(8)}
    with pytest.raises(Exception, match="precondition"):
        pe._inject_test("P-SEQ", data, 3, 1, operator="drop_event", severity=2.0)


def test_type_change_flips_the_type_of_the_target_field_in_labelled_records():
    data = _records()
    out, truth = pe._inject_test(
        "P-NEST", data, 6, 2, path="meta.owner.n", operator="type_change", severity=1.0
    )
    assert len(truth) == 6
    changed = [i for i in range(len(data)) if out[i] != data[i]]
    assert sorted(str((i, "meta.owner.n")) for i in changed) == truth
    assert all(isinstance(out[i]["meta"]["owner"]["n"], str) for i in changed)
    assert pe.injected_units_changed("P-NEST", data, out, truth)


def test_type_change_requires_the_registered_severity_one():
    with pytest.raises(InapplicableFailure, match="severity"):
        pe._inject_test(
            "P-NEST",
            _records(),
            3,
            1,
            path="meta.owner.n",
            operator="type_change",
            severity=2.0,
        )


def test_operators_are_declared_per_protocol():
    assert pe.OPERATORS["P-SEQ"] == ("registered", "drop_event")
    assert pe.OPERATORS["P-NEST"] == ("registered", "type_change")
    with pytest.raises(InapplicableFailure):
        pe._inject_test("P-REL", {}, 1, 1, operator="drop_event", severity=1.0)


def test_path_scoped_features_cover_only_the_target_path_rows():
    train, test = _records(30), _records(10)
    path = "meta.owner.name"
    x_train, x_test = pe._featurize_protocol("P-NEST", train, test, "path_scoped", path)
    assert list(x_train.index) == [str((i, path)) for i in range(30)]
    assert list(x_test.index) == [str((i, path)) for i in range(10)]
    full_train, _ = pe._featurize_protocol("P-NEST", train, test, "pooled", path)
    assert len(full_train) > len(x_train)
    assert x_train.equals(full_train.loc[x_train.index])


def test_path_scoped_needs_the_path_in_the_training_records():
    with pytest.raises(InapplicableFailure, match="path"):
        pe._featurize_protocol("P-NEST", _records(5), _records(5), "path_scoped", "no.such.path")


def test_path_scoped_evaluation_scores_the_same_units_as_the_pooled_one():
    raw = [
        {"id": i, "meta": {"owner": {"name": f"o{i % 50}", "tags": [1, 2]}, "n": i % 9}}
        for i in range(12000)
    ]

    def run(preprocessing):
        return pe.evaluate_data(
            "P-NEST",
            raw,
            ue.make_detector("hbos"),
            seed=3,
            faults=0,
            budget=0.05,
            preprocessing=preprocessing,
        )

    pooled, scoped = run("pooled"), run("path_scoped")
    assert pooled["units_scored"] == scoped["units_scored"]
    assert pooled["detail"]["truth"] == scoped["detail"]["truth"]


def test_executor_accepts_path_scoped_only_for_nested_paths():
    base = {"detector": "hbos", "mode": "synthetic", "faults": 2, "budget": 0.15}
    ue.validate_config(ue.ExecutionConfig(protocol="P-NEST", preprocessing="path_scoped", **base))
    for protocol in ("P-TAB", "P-TS", "P-SEQ", "P-REL"):
        with pytest.raises(InapplicableFailure):
            ue.validate_config(
                ue.ExecutionConfig(protocol=protocol, preprocessing="path_scoped", **base)
            )
    with pytest.raises(InapplicableFailure):
        ue.validate_config(
            ue.ExecutionConfig(protocol="P-NEST", preprocessing="series_scaled", **base)
        )


def test_executor_accepts_the_new_operators_with_a_positive_severity():
    base = {"detector": "hbos", "mode": "synthetic", "faults": 2, "budget": 0.15}
    ue.validate_config(
        ue.ExecutionConfig(protocol="P-SEQ", operator="drop_event", severity=1.0, **base)
    )
    ue.validate_config(
        ue.ExecutionConfig(protocol="P-NEST", operator="type_change", severity=1.0, **base)
    )
    with pytest.raises(ValueError, match="severity"):
        ue.validate_config(ue.ExecutionConfig(protocol="P-SEQ", operator="drop_event", **base))


class _FK:
    def __init__(self, child, parent, columns, parent_columns):
        self.child, self.parent = child, parent
        self.columns, self.parent_columns = columns, parent_columns


def _rel_tables(tmp_path, monkeypatch, parent_rows, child_refs):
    import pandas as pd
    import relational_units as rel

    parent = tmp_path / "parent.csv"
    child = tmp_path / "child.csv"
    pd.DataFrame({"pid": parent_rows, "w": [1.0] * len(parent_rows)}).to_csv(parent, index=False)
    pd.DataFrame({"ref": child_refs, "q": [1.0] * len(child_refs)}).to_csv(child, index=False)
    keys = [(_FK("child", "parent", ("ref",), ("pid",)), 3)]
    monkeypatch.setattr(rel, "declared_keys", lambda m: {"v": keys})
    return ue._load_rel([parent, child], {}, {"view": "v"}, tmp_path)


def test_a_complete_parent_table_keeps_natural_orphans(tmp_path, monkeypatch):
    tables, meta = _rel_tables(tmp_path, monkeypatch, [1, 2, 3], [1, 2, 9, 3])
    assert list(tables["child"]["parent_id"]) == [1, 2, 9, 3]
    assert meta["parent_truncated"] is False and meta["orphans_dropped"] == 0


def test_a_parent_table_cut_by_the_row_cap_drops_the_orphans_the_cut_created(tmp_path, monkeypatch):
    monkeypatch.setattr(ue, "MAX_REAL_ROWS", 3)
    tables, meta = _rel_tables(tmp_path, monkeypatch, [1, 2, 3, 4, 5], [1, 2, 4, 3, 5])
    assert list(tables["parent"]["parent_id"]) == [1, 2, 3]
    assert list(tables["child"]["parent_id"]) == [1, 2]
    assert meta["parent_truncated"] is True and meta["orphans_dropped"] == 1
    assert meta["child_rows"] == 2


def test_the_orphan_closure_counts_the_rows_it_removes(tmp_path, monkeypatch):
    monkeypatch.setattr(ue, "MAX_REAL_ROWS", 4)
    tables, meta = _rel_tables(tmp_path, monkeypatch, [1, 2, 3, 4, 5, 6], [1, 2, 3, 9])
    assert list(tables["child"]["parent_id"]) == [1, 2, 3]
    assert meta == {
        "child": "child",
        "parent": "parent",
        "child_rows": 3,
        "parent_truncated": True,
        "orphans_dropped": 1,
    }


def test_integer_typed_series_are_scored_and_injected_like_float_series():
    import numpy as np
    import pandas as pd

    rng = np.random.default_rng(0)
    base = rng.integers(0, 50, size=(24 * 2500, 3))
    ints = pd.DataFrame(base, columns=["a", "b", "c"])
    floats = ints.astype(float)

    def run(frame):
        return pe.evaluate_data(
            "P-TS",
            frame,
            ue.make_detector("hbos"),
            seed=4,
            faults=0,
            budget=0.1,
            operator="level_shift",
            severity=6.0,
        )

    a, b = run(ints), run(floats)
    assert a["detail"]["truth"] == b["detail"]["truth"] and a["recall_at_k"] == b["recall_at_k"]
    assert pe.partition_units("P-TS", ints)[0]["test"].dtypes.eq(float).all()
