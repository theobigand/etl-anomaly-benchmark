import duplicate_rules as dup
import numpy as np
import pandas as pd
import pytest


def table():
    return pd.DataFrame(
        {
            "a": [0.0, 1.0, 2.0, 2.0, np.nan],
            "b": [10.0, 11.0, 12.0, 12.0, 13.0],
            "t": ["x", "y", "z", "z", None],
        }
    )


def test_exact_copies_in_the_batch_score_highest_and_both_are_flagged():
    scores = dup.DuplicateDistance("batch").fit(table()).score(table())
    assert scores["2"] == scores["3"] == 0 == scores.max()
    assert (scores[["0", "1", "4"]] < 0).all()


def test_history_finds_only_replays_of_training_rows():
    model = dup.DuplicateDistance("history").fit(table().iloc[:2])
    scores = model.score(table().iloc[1:3])
    assert scores["1"] == 0 and scores["2"] < 0


def test_a_missing_cell_equals_a_missing_cell_and_differs_from_a_value():
    batch = pd.DataFrame({"a": [np.nan, np.nan, 0.0], "t": [None, None, None]})
    scores = dup.DuplicateDistance("batch").fit(batch).score(batch)
    assert scores["0"] == scores["1"] == 0 and scores["2"] == -1.0


def test_distance_is_in_training_spreads_plus_one_per_other_column():
    train = pd.DataFrame({"a": [0.0, 2.0], "t": ["x", "y"]})
    batch = pd.DataFrame({"a": [0.0, 2.0], "t": ["x", "y"]})
    scores = dup.DuplicateDistance("batch").fit(train).score(batch)
    assert scores.tolist() == [-5.0, -5.0]


def test_chunks_do_not_change_the_result_and_the_scope_is_checked(monkeypatch):
    whole = dup.DuplicateDistance("batch").fit(table()).score(table())
    monkeypatch.setattr(dup, "CHUNK", 2)
    pd.testing.assert_series_equal(
        dup.DuplicateDistance("batch").fit(table()).score(table()), whole
    )
    with pytest.raises(ValueError, match="scope is one of"):
        dup.DuplicateDistance("keys")


def test_fit_splits_columns_and_guards_empty_and_constant_ones():
    frame = pd.DataFrame(
        {"n": [1.0, 5.0], "empty": [np.nan, np.nan], "same": [7, 7], "flag": [True, False]}
    )
    model = dup.DuplicateDistance("history")
    assert model.fit(frame) is model and model.scope == "history"
    assert model.numeric == ["n", "empty", "same"] and model.other == ["flag"]
    assert model.mean.to_dict() == {"n": 3.0, "empty": 0.0, "same": 7.0}
    assert model.std.to_dict() == {"n": 2.0, "empty": 1.0, "same": 1.0}
    assert model.history is frame


def test_encoding_is_scaled_values_missing_flags_and_codes():
    model = dup.DuplicateDistance("batch").fit(pd.DataFrame({"a": [1, 5], "t": ["x", "y"]}))
    batch = pd.DataFrame({"a": [7.0, np.nan], "t": ["y", None]})
    numbers, coded = model._encode(batch, {"t": {"y": 0, dup.MISSING: 1}})
    np.testing.assert_array_equal(numbers, [[2.0, 0.0], [0.0, 1.0]])
    np.testing.assert_array_equal(coded, [[0.0], [1.0]])
    assert coded.dtype == numbers.dtype == np.float64
    plain = dup.DuplicateDistance("batch").fit(pd.DataFrame({"a": [1, 5]}))
    assert plain._encode(batch, {})[1].shape == (2, 0)


def test_scores_are_exact_negated_distances_with_string_row_ids():
    train = pd.DataFrame({"a": [0.0, 2.0], "t": ["x", "y"], "u": ["p", "q"]})
    model = dup.DuplicateDistance("history").fit(train)
    batch = pd.DataFrame(
        {"a": [3.0, np.nan, 0.0], "t": ["y", "x", "new"], "u": ["q", None, "p"]}, index=[5, 6, 7]
    )
    expected = pd.Series([-1.0, -3.0, -1.0], index=["5", "6", "7"])
    pd.testing.assert_series_equal(model.score(batch), expected)


def test_a_value_seen_only_in_the_reference_differs_from_a_missing_one():
    model = dup.DuplicateDistance("history").fit(pd.DataFrame({"t": ["old"]}))
    assert model.score(pd.DataFrame({"t": [None]})).tolist() == [-1.0]
    assert model.score(pd.DataFrame({"t": ["old"]})).tolist() == [0.0]


@pytest.mark.parametrize("chunk", [1, 2, 3, 7])
def test_every_chunk_size_excludes_only_the_row_itself(monkeypatch, chunk):
    monkeypatch.setattr(dup, "CHUNK", chunk)
    batch = pd.DataFrame({"a": [0.0, 1.0, 3.0, 7.0, 15.0]})
    model = dup.DuplicateDistance("batch").fit(batch)
    variance = batch["a"].var(ddof=0)
    np.testing.assert_allclose(model.score(batch), -np.array([1, 1, 4, 16, 64]) / variance)
    assert dup.DuplicateDistance("history").fit(batch).score(batch).tolist() == [0.0] * 5


def test_the_scope_error_is_exact():
    with pytest.raises(ValueError) as error:
        dup.DuplicateDistance("keys")
    assert str(error.value) == "scope is one of ('batch', 'history')"


def test_the_batch_scope_compares_within_the_scored_batch_not_with_training_rows():
    model = dup.DuplicateDistance("batch").fit(pd.DataFrame({"a": [0.0, 2.0]}))
    scores = model.score(pd.DataFrame({"a": [10.0, 13.0, 19.0]}))
    assert scores.tolist() == [-9.0, -9.0, -36.0] and scores.dtype == np.float64


def test_rows_are_compared_one_chunk_at_a_time(monkeypatch):
    sizes = []
    real = dup.cdist
    monkeypatch.setattr(dup, "cdist", lambda a, b, m: sizes.append(len(a)) or real(a, b, m))
    monkeypatch.setattr(dup, "CHUNK", 2)
    batch = pd.DataFrame({"a": [0.0, 1.0, 3.0, 7.0, 15.0]})
    dup.DuplicateDistance("batch").fit(batch).score(batch)
    assert sizes == [2, 2, 1]
