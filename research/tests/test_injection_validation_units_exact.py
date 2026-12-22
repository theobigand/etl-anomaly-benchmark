"""Pinned check names and one negative control per check, for every non-tabular validator."""

import ground_truth as gt
import injection_validation_units as uv
import numpy as np
import pandas as pd
import pytest

T = "_t"


def failed(result, *names):
    assert result.failed == list(names), result.checks


def names(result):
    return set(result.checks)


# ---- windows ---------------------------------------------------------------------------------

W = 4
SERIES = pd.DataFrame({"u": np.arange(12.0), "v": np.arange(12.0) * 2})
SD_U = float(np.std(np.arange(12.0), ddof=1))


def shifted(window=1, column="u", size=6.0, rows=None):
    out = SERIES.copy()
    rows = range(window * W, (window + 1) * W) if rows is None else rows
    spread = SD_U if column == "u" else 2 * SD_U
    out.loc[list(rows), column] += size * spread
    return out


def ts(after, truth=("('u', 1)",), severity=0.0, requested=1, operator="level_shift"):
    return uv.validate_units("P-TS", operator, SERIES, after, list(truth), severity, requested, W)


def test_window_checks_are_exactly_these_and_each_has_a_failing_case():
    good = ts(shifted())
    assert names(good) == {
        "shape_kept",
        "labels_are_distinct_windows",
        "requested_count",
        "only_labelled_cells_changed",
        "offset_has_the_requested_size",
    }
    failed(good)
    failed(ts(shifted().iloc[:-1]), "shape_kept")
    failed(ts(shifted(), ["('u', 1)", "('u', 1)"], requested=2), "labels_are_distinct_windows")
    failed(ts(shifted(), ["('w', 1)"]), "labels_are_distinct_windows")
    failed(ts(shifted(), ["('u', 3)"]), "labels_are_distinct_windows")
    failed(ts(shifted(), ["('u', -1)"]), "labels_are_distinct_windows")
    failed(ts(shifted(), requested=2), "requested_count")
    failed(ts(shifted(), requested=None))
    extra = shifted()
    extra.loc[0, "v"] += 1
    failed(ts(extra), "only_labelled_cells_changed")
    failed(ts(shifted(size=5.0)), "offset_has_the_requested_size")
    failed(ts(shifted(size=2.0), severity=2.0))
    failed(ts(SERIES.copy()), "offset_has_the_requested_size")
    # the last window and the first are legal labels
    failed(ts(shifted(window=2), ["('u', 2)"]))
    failed(ts(shifted(window=0), ["('u', 0)"]))
    failed(ts(shifted(column="v"), ["('v', 1)"]))


def test_a_spike_is_the_middle_cell_only_and_missing_cells_are_skipped():
    spike = shifted(rows=[W + W // 2], size=8.0)
    failed(ts(spike, operator="spike"))
    failed(ts(shifted(size=8.0), operator="spike"), "only_labelled_cells_changed")
    holed = SERIES.copy()
    holed.loc[W, "u"] = np.nan
    after = holed.copy()
    spread = float(np.nanstd(holed["u"], ddof=1))
    after.loc[W : 2 * W - 1, "u"] += 6 * spread
    result = uv.validate_units("P-TS", "level_shift", holed, after, ["('u', 1)"], 0.0, 1, W)
    failed(result)
    flat = pd.DataFrame({"u": np.ones(8)})
    after = flat.copy()
    after.loc[0:3, "u"] += 6.0  # a constant series has spread 1 by rule
    failed(uv.validate_units("P-TS", "level_shift", flat, after, ["('u', 0)"], 0.0, 1, W))


# ---- sequences -------------------------------------------------------------------------------

SEQ = {"a": ["p", "q", "r", "s"], "b": ["p", "q"]}


def seq(after, truth=("a",), severity=0.0, requested=1, operator="registered"):
    return uv.validate_units("P-SEQ", operator, SEQ, after, list(truth), severity, requested, 0)


def test_swap_checks_are_exactly_these_and_each_has_a_failing_case():
    good = seq({**SEQ, "a": ["q", "p", "r", "s"]})
    assert names(good) == {
        "same_sequences",
        "labels_are_sequences",
        "requested_count",
        "unlabelled_unchanged",
        "one_adjacent_pair_exchanged",
    }
    failed(good)
    failed(seq({**SEQ, "a": ["p", "q", "s", "r"]}))
    failed(seq({"a": SEQ["a"]}), "same_sequences")
    swapped = {**SEQ, "a": ["q", "p", "r", "s"]}
    failed(seq(swapped, ["a", "a"], requested=2), "labels_are_sequences")
    assert "labels_are_sequences" in seq(swapped, ["a", "z"], requested=2).failed
    failed(seq(swapped, requested=2), "requested_count")
    failed(seq({**swapped, "b": ["q", "p"]}), "unlabelled_unchanged")
    failed(seq({**SEQ, "a": ["r", "q", "p", "s"]}), "one_adjacent_pair_exchanged")
    failed(seq({**SEQ, "a": ["q", "p", "s", "r"]}), "one_adjacent_pair_exchanged")
    failed(seq({**SEQ, "a": ["q", "p", "r"]}), "one_adjacent_pair_exchanged")
    failed(seq({**SEQ, "a": ["x", "y", "r", "s"]}), "one_adjacent_pair_exchanged")
    failed(seq({**SEQ, "a": ["q", "x", "r", "s"]}), "one_adjacent_pair_exchanged")


def drop(after, severity=2.0):
    return seq({**SEQ, "a": after}, severity=severity, operator="drop_event")


def test_a_dropped_block_has_the_requested_size_and_position():
    assert "one_block_of_the_requested_size_removed" in drop(["p", "s"]).checks
    for kept in (["r", "s"], ["p", "s"], ["p", "q"]):
        failed(drop(kept))
    for wrong in (["p", "r"], ["p", "q", "r"], ["p"], ["x", "y"]):
        failed(drop(wrong), "one_block_of_the_requested_size_removed")
    failed(drop(["p", "q", "r"], severity=1.0))


# ---- nested ----------------------------------------------------------------------------------

DOC = [{"m": {"id": "x", "k": 1}, "n": 2}, {"m": {"id": "y", "k": 1}, "n": 3}]


def nest(after, truth=("(0, 'm.id')",), requested=1, operator="registered"):
    return uv.validate_units("P-NEST", operator, DOC, after, list(truth), 0.0, requested, 0)


def first(record):
    return [record, DOC[1]]


def test_nested_checks_are_exactly_these_and_each_has_a_failing_case():
    removed = first({"m": {"k": 1}, "n": 2})
    good = nest(removed)
    assert names(good) == {
        "same_records",
        "labels_are_distinct_records",
        "requested_count",
        "unlabelled_unchanged",
        "path_removed_or_retyped_and_nothing_else",
    }
    failed(good)
    failed(nest(removed[:1]), "same_records")
    failed(nest(removed, ["(0, 'm.id')"] * 2, requested=2), "labels_are_distinct_records")
    failed(nest(removed, requested=2), "requested_count")
    failed(nest([removed[0], {"n": 3}]), "unlabelled_unchanged")
    path = "path_removed_or_retyped_and_nothing_else"
    for record in (
        DOC[0],
        {"m": {"k": 9}, "n": 2},
        {"m": {"k": 1}, "n": 9},
        {"m": {"id": 0, "k": 1}, "n": 2},
        {"m": "text", "n": 2},
        {"n": 2},
    ):
        failed(nest(first(record)), path)
    failed(nest(removed, ["(0, 'm.zz')"]), path)
    failed(nest(removed, ["(0, 'zz.id')"]), path)
    retyped = first({"m": {"id": 0, "k": 1}, "n": 2})
    failed(nest(retyped, operator="type_change"))
    failed(nest(first({"m": {"id": "z", "k": 1}, "n": 2}), operator="type_change"), path)
    failed(nest(removed, operator="type_change"), path)


# ---- relational ------------------------------------------------------------------------------


def tables():
    return {
        "parent": pd.DataFrame({"parent_id": [1, 2]}),
        "child": pd.DataFrame({"parent_id": [1, 2, 1], "x": [1.0, np.nan, 3.0]}),
    }


def rel(change=None, truth=("0",), requested=1):
    before, after = tables(), tables()
    after["child"].loc[0, "parent_id"] = 99
    if change:
        change(after)
    return uv.validate_units("P-REL", "registered", before, after, list(truth), 0.0, requested, 0)


def test_relational_checks_are_exactly_these_and_each_has_a_failing_case():
    good = rel()
    assert names(good) == {
        "parent_unchanged",
        "child_shape_kept",
        "labels_are_the_changed_rows",
        "requested_count",
        "only_the_reference_changed",
        "old_reference_resolved",
        "new_reference_is_absent",
    }
    failed(good)
    failed(rel(lambda a: a.update(parent=a["parent"].iloc[:1])), "parent_unchanged")
    failed(
        rel(lambda a: a["parent"].rename(columns={"parent_id": "p"}, inplace=True)),
        "parent_unchanged",
    )
    failed(rel(lambda a: a.update(child=a["child"].iloc[:2])), "child_shape_kept")
    failed(rel(lambda a: a.update(child=a["child"].set_axis([5, 6, 7]))), "child_shape_kept")
    failed(rel(truth=("1",)), "labels_are_the_changed_rows")
    failed(rel(truth=("0", "0"), requested=2), "labels_are_the_changed_rows")
    failed(rel(requested=2), "requested_count")

    def other(a):
        a["child"].loc[0, "x"] = 7.0

    failed(rel(other), "only_the_reference_changed")

    def back(a):
        a["child"].loc[0, "parent_id"] = 2

    failed(rel(back), "new_reference_is_absent")
    before, after = tables(), tables()
    before["child"].loc[0, "parent_id"] = 50
    after["child"].loc[0, "parent_id"] = 99
    failed(
        uv.validate_units("P-REL", "registered", before, after, ["0"], 0.0, 1, 0),
        "old_reference_resolved",
    )


def test_an_unknown_protocol_or_mechanism_has_no_validator():
    with pytest.raises(KeyError, match="no validator for protocol 'P-TAB'"):
        uv.validate_units("P-TAB", "x", 1, 2, [])
    frame = pd.DataFrame({"a": [1.0], T: [pd.Timestamp("2026-01-01")]})
    with pytest.raises(KeyError, match="no validator for mechanism 'zzz'"):
        uv.validate_batch("zzz", 1, frame, frame, [], pd.Series(dtype=float), T)
    with pytest.raises(KeyError, match="no validator for mechanism 'zzz'"):
        uv.validate_pipeline("zzz", frame, frame, [0], 1.0)
    assert uv.validate_units("P-REL", "r", tables(), tables(), []).operator == "P-REL:r"


# ---- batch -----------------------------------------------------------------------------------


def batch():
    return pd.DataFrame(
        {
            "a": np.arange(10.0),
            "b": np.arange(10.0) + 20,
            "c": np.arange(10.0) + 40,
            T: pd.date_range("2026-01-01", periods=10, freq="min"),
        }
    )


SD = pd.Series({"a": 2.0, "b": 2.0, "c": 2.0})


def check(mechanism, value, after, history=(), before=None):
    before = batch() if before is None else before
    return uv.validate_batch(mechanism, value, before, after, list(history), SD, T)


def edited(column, rows, value):
    out = batch()
    out.loc[list(rows), column] = value
    return out


def test_partial_and_duplicate_loads():
    good = check("partial_load", 0.4, batch().iloc[[0, 2, 5, 9]])
    assert names(good) == {"rows_are_an_ordered_subset", "requested_count", "batch_changed"}
    failed(good)
    failed(check("partial_load", 0.4, batch().iloc[[2, 0, 5, 9]]), "rows_are_an_ordered_subset")
    failed(check("partial_load", 0.4, batch().iloc[:3]), "requested_count")
    failed(check("partial_load", 1.0, batch()), "batch_changed")
    failed(check("partial_load", 0.01, batch().iloc[:2]))  # at least two rows are kept
    twice = pd.concat([batch(), batch().iloc[[1, 1]]], ignore_index=True)
    good = check("duplicate_load", 0.2, twice)
    assert names(good) == {
        "original_rows_kept",
        "requested_count",
        "added_rows_are_copies",
        "batch_changed",
    }
    failed(good)
    failed(check("duplicate_load", 0.01, pd.concat([batch(), batch().iloc[[3]]])))
    moved = twice.copy()
    moved.loc[0, "a"] = 100
    assert "original_rows_kept" in check("duplicate_load", 0.2, moved).failed
    failed(check("duplicate_load", 0.3, twice), "requested_count")
    new = twice.copy()
    new.loc[11, "a"] = 100
    failed(check("duplicate_load", 0.2, new), "added_rows_are_copies")
    assert "batch_changed" in check("duplicate_load", 0.2, batch()).failed


def test_a_stale_batch_is_the_load_that_many_back():
    old, older = edited("a", [0], -1.0), edited("a", [0], -2.0)
    good = check("stale_batch", 1, old, [older, old])
    assert names(good) == {"batch_is_the_earlier_load", "batch_changed"}
    failed(good)
    failed(check("stale_batch", 2, older, [older, old]))
    failed(check("stale_batch", 9, older, [older, old]))
    failed(check("stale_batch", 1, older, [older, old]), "batch_is_the_earlier_load")
    failed(check("stale_batch", 1, batch(), []), "batch_changed")


def test_a_schema_drop_removes_the_requested_columns_only():
    good = check("schema_drop", 1, batch().drop(columns=["b"]))
    assert names(good) == {"requested_count", "other_columns_unchanged", "batch_changed"}
    failed(good)
    failed(check("schema_drop", -1, batch().drop(columns=["a"])))
    failed(check("schema_drop", 9, batch().drop(columns=["a", "b"])))
    failed(check("schema_drop", 2, batch().drop(columns=["a"])), "requested_count")
    failed(check("schema_drop", 1, batch().drop(columns=[T])), "requested_count")
    failed(
        check("schema_drop", 1, edited("a", [0], 5.0).drop(columns=["b"])),
        "other_columns_unchanged",
    )
    failed(
        check("schema_drop", 1, batch().drop(columns=["b"]).assign(z=1)), "other_columns_unchanged"
    )
    failed(check("schema_drop", 0, batch()), "batch_changed")


def test_null_spikes():
    good = check("null_spike", 0.3, edited("a", [1, 2, 3], np.nan))
    assert names(good) == {
        "shape_kept",
        "time_unchanged",
        "batch_changed",
        "one_column",
        "only_missing_values_added",
        "requested_count",
    }
    failed(good)
    failed(check("null_spike", 0.01, edited("a", [1], np.nan)))
    assert "batch_changed" in check("null_spike", 0.3, batch()).failed
    two = edited("a", [1, 2, 3], np.nan)
    two.loc[[1], "b"] = np.nan
    failed(check("null_spike", 0.3, two), "one_column")
    failed(
        check("null_spike", 0.3, edited("a", [1, 2, 3], 99.0)),
        "only_missing_values_added",
        "requested_count",
    )
    failed(check("null_spike", 0.3, edited("a", [1, 2], np.nan)), "requested_count")
    failed(check("null_spike", 0.3, edited("a", [1, 2, 3, 4], np.nan)), "requested_count")
    already = edited("a", [1], np.nan)
    failed(check("null_spike", 0.3, edited("a", [1, 2, 3], np.nan), before=already))


def test_a_changed_time_or_shape_is_reported():
    later = edited("a", [1, 2, 3], np.nan)
    later.loc[0, T] = pd.Timestamp("2027-01-01")
    failed(check("null_spike", 0.3, later), "time_unchanged")
    failed(check("unit_change", 2.0, batch().iloc[:-1]), "shape_kept")
    failed(check("unit_change", 2.0, batch()[["b", "a", "c", T]]), "shape_kept")
    reindexed = batch().assign(a=lambda f: f["a"] * 2).set_axis(range(10, 20))
    failed(check("unit_change", 2.0, reindexed))


def test_unit_change_and_distribution_shift():
    good = check("unit_change", 2.0, batch().assign(a=np.arange(10.0) * 2))
    assert names(good) == {
        "shape_kept",
        "time_unchanged",
        "batch_changed",
        "one_column",
        "requested_magnitude",
    }
    failed(good)
    failed(check("unit_change", 3.0, batch().assign(a=np.arange(10.0) * 2)), "requested_magnitude")
    assert "one_column" in check("unit_change", 2.0, batch().assign(a=1.0, b=2.0)).failed
    assert "batch_changed" in check("unit_change", 2.0, batch()).failed
    failed(check("distribution_shift", 0.5, batch().assign(b=np.arange(10.0) + 21)))
    failed(
        check("distribution_shift", 0.5, batch().assign(b=np.arange(10.0) + 22)),
        "requested_magnitude",
    )


def test_silent_corruption():
    out = batch()
    out.loc[[0, 1], "a"] = [1.0, 0.0]
    good = check("silent_corruption", 0.2, out)
    assert names(good) == {
        "shape_kept",
        "time_unchanged",
        "batch_changed",
        "at_most_two_columns",
        "values_of_each_column_preserved",
        "no_more_rows_than_requested",
    }
    failed(good)
    three = out.copy()
    three.loc[[0, 1], "b"] = [21.0, 20.0]
    failed(check("silent_corruption", 0.2, three))
    three.loc[[0, 1], "c"] = [41.0, 40.0]
    failed(check("silent_corruption", 0.2, three), "at_most_two_columns")
    failed(
        check("silent_corruption", 0.2, edited("a", [0], 100.0)), "values_of_each_column_preserved"
    )
    wide = batch()
    wide.loc[[0, 1, 2], "a"] = [1.0, 2.0, 0.0]
    failed(check("silent_corruption", 0.2, wide), "no_more_rows_than_requested")
    failed(check("silent_corruption", 0.3, wide))
    failed(check("silent_corruption", 0.01, out))  # two rows are always allowed
    assert "batch_changed" in check("silent_corruption", 0.2, batch()).failed


# ---- pipeline --------------------------------------------------------------------------------


def orders():
    return pd.DataFrame({"order_id": [1, 2, 3], "amount": [10.0, 20.0, 30.0]})


def test_pipeline_duplicates():
    copies = pd.concat([orders(), orders().iloc[[1]]], ignore_index=True)
    good = uv.validate_pipeline("duplicate_rows", orders(), copies, [3], 10.0)
    assert names(good) == {
        "labels_are_distinct",
        "original_rows_kept",
        "labels_are_the_appended_rows",
        "appended_rows_are_copies",
    }
    failed(good)
    failed(
        uv.validate_pipeline("duplicate_rows", orders(), copies, [2], 10.0),
        "labels_are_the_appended_rows",
    )
    twice = uv.validate_pipeline("duplicate_rows", orders(), copies, [3, 3], 10.0)
    assert "labels_are_distinct" in twice.failed
    assert (
        "labels_are_distinct"
        in uv.validate_pipeline("duplicate_rows", orders(), orders(), [], 10.0).failed
    )
    lost = copies.drop(index=0)
    assert (
        "original_rows_kept"
        in uv.validate_pipeline("duplicate_rows", orders(), lost, [3], 10.0).failed
    )
    invented = copies.copy()
    invented.loc[3, "amount"] = 1.0
    failed(
        uv.validate_pipeline("duplicate_rows", orders(), invented, [3], 10.0),
        "appended_rows_are_copies",
    )


def test_pipeline_outliers():
    def run(after, rows=(1,), factor=10.0):
        return uv.validate_pipeline("univariate_outlier", orders(), after, list(rows), factor)

    big = orders()
    big.loc[1, "amount"] = 200.0
    good = run(big)
    assert names(good) == {
        "labels_are_distinct",
        "shape_kept",
        "labels_are_the_changed_rows",
        "only_amount_changed",
        "requested_magnitude",
    }
    failed(good)
    failed(run(big.set_axis([7, 8, 9])))
    failed(run(big.iloc[:2]), "shape_kept")
    assert "labels_are_the_changed_rows" in run(big, rows=(2,)).failed
    other = big.copy()
    other.loc[1, "order_id"] = 9
    failed(run(other), "only_amount_changed")
    failed(run(big, factor=5.0), "requested_magnitude")


# ---- labels and metrics ----------------------------------------------------------------------


def test_missing_cells_and_share_bounds():
    before = pd.DataFrame({"a": [np.nan, 1.0]})
    after = pd.DataFrame({"a": [2.0, np.nan]})
    assert gt.changed_cells(before, after)["a"].tolist() == [True, True]
    assert not gt.changed_cells(before, before)["a"].any()
    with pytest.raises(ValueError) as error:
        gt.group_labels([], {}, min_share=1.5)
    assert str(error.value) == "min_share lies in [0, 1]"


def test_metrics_values_on_a_hand_computed_ranking():
    scores = pd.Series([5, 4, 3, 2, 1], index=list("abcde"))
    out = gt.metrics(scores, ["a", "c"], ["a", "b"])
    assert out["prevalence"] == 0.4
    assert out["auroc"] == pytest.approx(5 / 6)
    assert out["average_precision"] == pytest.approx((1 + 2 / 3) / 2)
    assert out["recall_at_positives"] == 0.5
    assert out["precision_at_budget"] == 0.5
    assert out["false_alert_rate"] == pytest.approx(1 / 3)
    tied = pd.Series([1.0, 1.0, 1.0], index=list("abc"))
    assert gt.metrics(tied, ["a"], ["a"])["recall_at_positives"] == 1.0
    every = gt.metrics(tied, ["a", "b", "c"], [])
    assert every["false_alert_rate"] is None and every["precision_at_budget"] is None
    assert every["auroc"] is None


def test_cells_already_missing_outside_and_inside_the_fault_are_not_changes():
    holed = SERIES.copy()
    holed.loc[0, "v"] = np.nan
    after = holed.copy()
    after.loc[W : 2 * W - 1, "u"] += 6 * SD_U
    failed(uv.validate_units("P-TS", "level_shift", holed, after, ["('u', 1)"], 0.0, 1, W))
    ragged = pd.DataFrame({"u": np.arange(13.0)})
    result = uv.validate_units("P-TS", "level_shift", ragged, ragged, ["('u', 3)"], 0.0, 1, W)
    failed(result, "labels_are_distinct_windows")
    before = batch()
    before.loc[0, "a"] = np.nan
    permuted = before.copy()
    permuted.loc[[0, 1], "a"] = [1.0, np.nan]
    failed(check("silent_corruption", 0.2, permuted, before=before))


def test_one_third_of_the_columns_and_every_sequence_labelled():
    wide = batch().assign(d=1.0, e=2.0, f=3.0)
    failed(check("schema_drop", -1, wide.drop(columns=["a", "b"]), before=wide))
    swapped = {"a": ["q", "p", "r", "s"], "b": ["q", "p"]}
    failed(seq(swapped, ["a", "b"], requested=2))
    assert check("schema_drop", 1, batch()).operator == "schema_drop"
    nothing = uv.validate_pipeline("duplicate_rows", orders(), orders(), [], 1.0)
    assert nothing.operator == "duplicate_rows"


def test_broken_references_of_a_load_pass_and_each_wrong_edit_fails():
    before = pd.DataFrame({"ref": [1, 2, 9, 1, 2], "x": [1.0, np.nan, 3.0, 4.0, 5.0]})
    resolved = np.array([True, True, False, True, True])
    mask = np.array([True, False, False, True, False])
    after = before.copy()
    after.loc[[0, 3], "ref"] = [100, 101]

    def run(new=after, flags=mask, share=0.4):
        return uv.validate_orphans(before, new, flags, "ref", share, resolved, pd.Series([1, 2]))

    good = run()
    assert names(good) == {
        "shape_kept",
        "one_flag_per_row",
        "labels_are_the_changed_rows",
        "only_the_reference_changed",
        "only_resolving_rows_broken",
        "new_reference_is_absent",
        "requested_share",
    }
    failed(good)
    assert good.operator == "orphans"
    failed(run(after.iloc[:4]), "shape_kept")
    failed(run(after.set_axis(range(5, 10))), "shape_kept")
    failed(run(flags=mask[:4]), "one_flag_per_row")
    assert "labels_are_the_changed_rows" in run(flags=np.roll(mask, 1)).failed
    other = after.copy()
    other.loc[0, "x"] = 7.0
    failed(run(other), "only_the_reference_changed")
    natural = before.copy()
    natural.loc[[0, 2], "ref"] = [100, 101]
    failed(run(natural, np.array([True, False, True, False, False])), "only_resolving_rows_broken")
    present = before.copy()
    present.loc[[0, 3], "ref"] = [2, 2]
    failed(run(present), "new_reference_is_absent")
    failed(run(share=0.6), "requested_share")
    every = after.copy()
    every.loc[[1, 4], "ref"] = [102, 103]
    failed(run(every, resolved.copy(), share=1.0))  # capped at the resolving rows
