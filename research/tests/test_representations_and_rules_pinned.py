"""Exact outputs of the representations and the domain-oracle rules on small hand-checked tables."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import domain_rules as dru  # noqa: E402
import representations as rep  # noqa: E402

NAN = np.nan


def train_frame():
    return pd.DataFrame(
        {
            "n": [1.0, 2.0, 4.0, NAN],
            "t": ["ab", "ab", "A1b", None],
            "c": ["x", "y", "x", "x"],
            "d": ["p", "q", "r", "p"],
        },
        index=[10, 11, 12, 13],
    )


def test_patterns_collapse_runs_of_each_character_class():
    assert [rep.pattern(v) for v in ["AB12cd-_", "", 12, "a b", "Zz"]] == [
        "A9a-_",
        "",
        "9",
        "a a",
        "Aa",
    ]


def test_duplicate_multiplicity_counts_the_other_identical_rows():
    df = pd.DataFrame({"a": [1, 1, 2, NAN, NAN], "b": ["x", "x", "y", None, None]})
    assert rep._duplicates(df).tolist() == [1.0, 1.0, 0.0, 1.0, 1.0]


def test_numeric_columns_exclude_booleans_and_text():
    df = pd.DataFrame({"a": [1, 2], "b": [True, False], "c": ["x", "y"], "d": [0.5, 1.5]})
    assert rep._numeric_columns(df) == ["a", "d"]


def test_numeric_only_state_and_exact_output():
    ft = rep.NumericOnly()
    assert ft.numeric_cols == [] and ft.medians == {}
    ft.fit(train_frame())
    assert ft.numeric_cols == ["n"] and ft.medians == {"n": 2.0}
    test = pd.DataFrame({"n": [NAN, 8.0, "oops"]}, index=[5, 6, 7])
    out = ft.transform(test)
    assert list(out.index) == ["5", "6", "7"] and list(out.columns) == ["num__n"]
    assert out["num__n"].tolist() == [2.0, 8.0, 2.0]


def test_numeric_only_uses_zero_for_an_all_missing_column_and_refuses_no_numeric_column():
    df = pd.DataFrame({"a": [NAN, NAN], "b": [1.0, 3.0]})
    ft = rep.NumericOnly().fit(df)
    assert ft.medians == {"a": 0.0, "b": 2.0}
    with pytest.raises(ValueError, match="^numeric-only representation needs a numeric column$"):
        rep.NumericOnly().fit(pd.DataFrame({"t": ["x"]}))


def test_encoded_fitted_state_is_exact():
    ft = rep.Encoded(one_hot_levels=2)
    assert ft.one_hot_levels == 2 and ft.freq == {} and ft.length == {} and ft.levels == {}
    assert rep.Encoded().one_hot_levels == rep.ONE_HOT_LEVELS == 8
    ft.fit(train_frame())
    assert ft.numeric_cols == ["n"] and ft.text_cols == ["t", "c", "d"]
    assert ft.medians == {"n": 2.0}
    assert ft.freq["t"] == pytest.approx({"ab": 2 / 3, "A1b": 1 / 3})
    assert ft.freq["c"] == pytest.approx({"x": 0.75, "y": 0.25})
    assert ft.pattern_freq["t"] == pytest.approx({"a": 2 / 3, "A9a": 1 / 3})
    assert ft.pattern_freq["c"] == pytest.approx({"a": 1.0})
    assert ft.levels == {"t": ["A1b", "ab"], "c": ["x", "y"], "d": []}
    assert ft.length["t"] == pytest.approx((7 / 3, 1.0)) and ft.length["c"] == (1.0, 1.0)


def test_encoded_scales_a_text_length_deviation_by_the_training_spread():
    df = pd.DataFrame({"t": ["a", "aaaaaaaaaa"] * 4, "n": [1.0] * 8})
    ft = rep.Encoded().fit(df)
    assert ft.length["t"] == pytest.approx((5.5, 4.5))
    out = ft.transform(pd.DataFrame({"t": ["aaaaaaaaaaaaaa"], "n": [1.0]}))
    assert out["length_dev__t"].tolist() == pytest.approx([(14 - 5.5) / 4.5])


def test_encoded_an_all_missing_text_column_has_neutral_statistics():
    df = pd.DataFrame({"t": [None, None], "n": [1.0, 2.0]})
    ft = rep.Encoded().fit(df)
    assert ft.freq["t"] == {} and ft.length["t"] == (0.0, 1.0) and ft.levels["t"] == []
    assert ft.medians == {"n": 1.5}
    with pytest.raises(ValueError, match="^representation needs at least one row and column$"):
        rep.Encoded().fit(pd.DataFrame({"a": []}))
    with pytest.raises(ValueError, match="^representation needs at least one row and column$"):
        rep.Encoded().fit(pd.DataFrame(index=[1, 2]))


EXPECTED_ENCODED = {
    "num__n": [2.0, 8.0, 2.0],
    "missing__n": [1.0, 0.0, 0.0],
    "missing__t": [0.0, 0.0, 1.0],
    "cat_freq__t": [2 / 3, 0.0, 0.0],
    "cat_unseen__t": [0.0, 1.0, 0.0],
    "fmt_unseen__t": [0.0, 1.0, 0.0],
    "fmt_freq__t": [2 / 3, 0.0, 0.0],
    "nonalnum_share__t": [0.0, 0.25, 0.0],
    "length_dev__t": [1 / 3, 5 / 3, 0.0],
    "is__t__A1b": [0.0, 0.0, 0.0],
    "is__t__ab": [1.0, 0.0, 0.0],
    "missing__c": [0.0, 0.0, 0.0],
    "cat_freq__c": [0.0, 0.75, 0.25],
    "cat_unseen__c": [1.0, 0.0, 0.0],
    "fmt_unseen__c": [0.0, 0.0, 0.0],
    "fmt_freq__c": [1.0, 1.0, 1.0],
    "nonalnum_share__c": [0.0, 0.0, 0.0],
    "length_dev__c": [0.0, 0.0, 0.0],
    "is__c__x": [0.0, 1.0, 0.0],
    "is__c__y": [0.0, 0.0, 1.0],
    "missing__d": [0.0, 0.0, 0.0],
    "cat_freq__d": [0.0, 0.0, 0.0],
    "cat_unseen__d": [1.0, 1.0, 1.0],
    "fmt_unseen__d": [0.0, 0.0, 0.0],
    "fmt_freq__d": [1.0, 1.0, 1.0],
    "nonalnum_share__d": [0.0, 0.0, 0.0],
    "length_dev__d": [0.0, 0.0, 0.0],
    "meta__missing_count": [1.0, 0.0, 1.0],
    "meta__duplicate_multiplicity": [0.0, 0.0, 0.0],
}


def test_encoded_transform_is_exact_in_values_names_and_order():
    test = pd.DataFrame(
        {"n": [NAN, 8.0, 2.0], "t": ["ab", "zz9!", None], "c": ["q", "x", "y"], "d": ["z"] * 3},
        index=[5, 6, 7],
    )
    test.loc[7, "d"] = "z"
    out = rep.Encoded(one_hot_levels=2).fit(train_frame()).transform(test)
    assert list(out.index) == ["5", "6", "7"]
    assert list(out.columns) == list(EXPECTED_ENCODED)
    for name, expected in EXPECTED_ENCODED.items():
        assert out[name].tolist() == pytest.approx(expected), name


def test_encoded_marks_duplicates_and_missing_counts_per_row():
    ft = rep.Encoded().fit(train_frame())
    out = ft.transform(pd.concat([train_frame().head(2), train_frame().head(1)]))
    assert out["meta__duplicate_multiplicity"].tolist() == [1.0, 0.0, 1.0]
    assert out["meta__missing_count"].tolist() == [0.0, 0.0, 0.0]


def test_a_text_column_with_exactly_the_level_limit_is_still_one_hot():
    df = pd.DataFrame({"t": list("abcdefgh") * 2, "n": [1.0] * 16})
    assert rep.Encoded().fit(df).levels["t"] == list("abcdefgh")
    wider = pd.DataFrame({"t": list("abcdefghi") * 2, "n": [1.0] * 18})
    assert rep.Encoded().fit(wider).levels["t"] == []


def test_make_refuses_unknown_names_with_the_name_in_the_message():
    with pytest.raises(ValueError, match="^unknown representation 'typed'$"):
        rep.make("typed")
    assert isinstance(rep.make("encoded"), rep.Encoded)
    assert isinstance(rep.make("numeric_only"), rep.NumericOnly)


# ---- domain-oracle rules ---------------------------------------------------------------------


def domain_frame():
    return pd.DataFrame(
        {
            "id": [1, 2, 3, 4],
            "lo": [1.0, 2.0, 3.0, 4.0],
            "hi": [2.0, 2.5, 3.5, 9.0],
            "m": [0.5, 0.25, 0.5, NAN],
            "k": ["a1", "b2", "a1", "b2"],
            "w": ["x", "x", "y", None],
        }
    )


def scored_frame():
    return pd.DataFrame(
        {
            "id": [1, 1, 7, 5],
            "lo": [0.0, 5.0, 3.0, NAN],
            "hi": [2.0, 4.0, 3.5, 1.0],
            "m": [0.5, 0.5, 10.0, NAN],
            "k": ["a1", "zz", "a1", None],
            "w": ["x", "y", "q", None],
        },
        index=[3, 4, 5, 6],
    )


def test_oracle_initial_state_and_fitted_constraints_are_exact():
    oracle = dru.DomainOracleRules(domain_frame())
    assert oracle.fitted is False and oracle.allowed == {} and oracle.ranges == {}
    assert oracle.not_null == set() and oracle.unique == set() and oracle.ordered == []
    assert oracle.numeric == [] and oracle.text == [] and oracle.patterns == {}
    assert (dru.MAX_DOMAIN, dru.MAX_PAIRS) == (50, 30)
    assert oracle.fit() is oracle and oracle.fitted is True
    assert oracle.numeric == ["id", "lo", "hi", "m"] and oracle.text == ["k", "w"]
    assert oracle.allowed == {"k": {"a1", "b2"}, "w": {"x", "y"}}
    assert oracle.patterns == {"k": {"a9"}, "w": {"a"}}
    assert oracle.ranges == {
        "id": (1.0, 4.0),
        "lo": (1.0, 4.0),
        "hi": (2.0, 9.0),
        "m": (0.25, 0.5),
    }
    assert oracle.not_null == {"id", "lo", "hi", "k"} and oracle.unique == {"id", "lo"}
    assert oracle.ordered == [("id", "hi"), ("m", "id"), ("lo", "hi"), ("m", "lo"), ("m", "hi")]
    assert oracle.counts() == {
        "schema": 6,
        "allowed_values": 2,
        "format": 2,
        "range": 4,
        "nullability": 4,
        "uniqueness": 2,
        "consistency": 5,
    }
    assert tuple(oracle.counts()) == dru.CLASSES


def test_oracle_violations_are_exact_per_class_and_row():
    v = dru.DomainOracleRules(domain_frame()).fit().violations(scored_frame())
    assert {k: a.tolist() for k, a in v.items()} == {
        "schema": [0.0, 0.0, 0.0, 0.0],
        "allowed_values": [0.0, 1.0, 1.0, 0.0],
        "format": [0.0, 1.0, 0.0, 0.0],
        "range": [1.0, 1.0, 2.0, 2.0],
        "nullability": [0.0, 0.0, 0.0, 2.0],
        "uniqueness": [1.0, 1.0, 0.0, 0.0],
        "consistency": [1.0, 1.0, 4.0, 1.0],
    }
    score = dru.DomainOracleRules(domain_frame()).fit().score(scored_frame())
    assert score.tolist() == [3.0, 5.0, 7.0, 5.0] and list(score.index) == ["3", "4", "5", "6"]


def test_oracle_schema_counts_text_in_a_number_column_and_numbers_in_a_text_column():
    oracle = dru.DomainOracleRules(domain_frame()).fit()
    bad = domain_frame().astype({"lo": object, "k": object})
    bad.loc[0, "lo"] = "oops"
    bad.loc[1, "k"] = 5
    v = oracle.violations(bad)
    assert v["schema"].tolist() == [1.0, 1.0, 0.0, 0.0]
    assert v["allowed_values"].tolist() == [0.0, 1.0, 0.0, 0.0]
    assert v["range"].tolist() == [0.0, 0.0, 0.0, 0.0]
    assert v["uniqueness"].tolist() == [0.0, 0.0, 0.0, 0.0]
    assert v["nullability"].tolist() == [0.0, 0.0, 0.0, 0.0]


def test_oracle_skips_constraints_on_columns_the_scored_table_lacks():
    oracle = dru.DomainOracleRules(domain_frame()).fit()
    v = oracle.violations(pd.DataFrame({"id": [1, 1]}))
    assert {k: a.tolist() for k, a in v.items()} == {
        "schema": [0.0, 0.0],
        "allowed_values": [0.0, 0.0],
        "format": [0.0, 0.0],
        "range": [0.0, 0.0],
        "nullability": [0.0, 0.0],
        "uniqueness": [1.0, 1.0],
        "consistency": [0.0, 0.0],
    }
    missing_one = oracle.violations(pd.DataFrame({"id": [9], "hi": [1.0]}))
    assert missing_one["consistency"].tolist() == [1.0]
    assert missing_one["range"].tolist() == [2.0]


def test_oracle_keys_need_text_or_whole_numbers_and_at_least_two_rows():
    measured = pd.DataFrame({"id": [1, 2, 3, 4], "lo": [1.5, 2.0, 3.0, 4.0]})
    assert dru.DomainOracleRules(measured).fit().unique == {"id"}
    assert dru.DomainOracleRules(domain_frame().head(1)).fit().unique == set()
    texty = pd.DataFrame({"s": ["a", "b", "c"], "n": [1.0, 1.0, 2.0]})
    assert dru.DomainOracleRules(texty).fit().unique == {"s"}
    assert dru._integer_valued(pd.Series([1.0, 2.0])) is True
    assert dru._integer_valued(pd.Series([1.0, 2.5])) is False


def test_oracle_domain_limits_pairs_and_an_unfitted_oracle():
    wide = pd.DataFrame({f"c{i}": [float(i), float(i) + 1] for i in range(4)})
    full = dru.DomainOracleRules(wide).fit()
    assert len(full.ordered) == 6 and full.ordered[0] == ("c0", "c1")
    many = pd.DataFrame({"t": [str(i) for i in range(51)] * 2, "n": [1.0, 2.0] * 51})
    assert dru.DomainOracleRules(many).fit().allowed == {}
    fifty = pd.DataFrame({"t": [str(i) for i in range(50)] * 2, "n": [1.0, 2.0] * 50})
    assert len(dru.DomainOracleRules(fifty).fit().allowed["t"]) == 50
    with pytest.raises(RuntimeError, match="^DomainOracleRules must be fitted before scoring$"):
        dru.DomainOracleRules(wide).violations(wide)


def test_oracle_pair_search_stops_at_the_limit(monkeypatch):
    monkeypatch.setattr(dru, "MAX_PAIRS", 2)
    wide = pd.DataFrame({f"c{i}": [float(i), float(i) + 1] for i in range(4)})
    assert dru.DomainOracleRules(wide).fit().ordered == [("c0", "c1"), ("c0", "c2")]


def test_oracle_all_missing_columns_state_no_range_and_no_order():
    df = pd.DataFrame({"a": [NAN, NAN, NAN], "b": [1.0, 2.0, 3.0], "t": [None, None, None]})
    oracle = dru.DomainOracleRules(df).fit()
    assert oracle.ranges == {"b": (1.0, 3.0)} and oracle.ordered == []
    assert oracle.allowed == {"t": set()} and oracle.patterns == {"t": set()}
    assert oracle.not_null == {"b"}


def test_duplicate_keys_tell_missing_from_the_words_nan_and_placeholders():
    assert rep._duplicates(pd.DataFrame({"a": [NAN, "nan", "XXXX"]})).tolist() == [0.0, 0.0, 0.0]
    assert rep._duplicates(pd.DataFrame({"a": [NAN, ""]})).tolist() == [1.0, 1.0]
    assert rep._duplicates(pd.DataFrame({"a": ["1|2", "1"], "b": ["3", "2|3"]})).tolist() == [
        0.0,
        0.0,
    ]


def test_encoded_fit_edge_statistics():
    ft = rep.Encoded()
    assert (
        ft.numeric_cols == [] and ft.text_cols == [] and ft.medians == {} and ft.pattern_freq == {}
    )
    assert rep.Encoded().fit(pd.DataFrame({"a": [NAN, NAN]})).medians == {"a": 0.0}
    one = rep.Encoded().fit(pd.DataFrame({"a": [1.0, 2.0]}))
    assert one.medians == {"a": 1.5}
    single = rep.Encoded().fit(pd.DataFrame({"t": ["x", None]}))
    assert single.freq["t"] == {"x": 1.0} and single.pattern_freq["t"] == {"a": 1.0}


def test_encoded_transform_edge_cells():
    ft = rep.Encoded().fit(pd.DataFrame({"n": [1.0, 3.0], "t": ["123", "nan"], "u": ["12", "34"]}))
    test = pd.DataFrame({"n": ["oops", 5.0], "t": [None, "!"], "u": [None, "nan"]})
    out = ft.transform(test)
    assert out["num__n"].tolist() == [2.0, 5.0] and out["missing__n"].tolist() == [1.0, 0.0]
    assert out["cat_freq__t"].tolist() == [0.0, 0.0]
    assert out["fmt_unseen__t"].tolist() == [0.0, 1.0]
    assert out["fmt_unseen__u"].tolist() == [0.0, 1.0]
    assert out["nonalnum_share__t"].tolist() == [0.0, 1.0]
    assert out["fmt_freq__t"].tolist() == [0.0, 0.0]


def test_oracle_two_row_domains_ties_and_repeated_keys():
    two = pd.DataFrame({"id": [1, 2], "x": [1.5, 1.5]})
    assert dru.DomainOracleRules(two).fit().unique == {"id"}
    ordered = pd.DataFrame({"a": [1.0, 2.0, 2.0], "b": [2.0, 2.0, 3.0]})
    assert dru.DomainOracleRules(ordered).fit().ordered == [("a", "b")]
    reverse = pd.DataFrame({"a": [2.0, 2.0, 3.0], "b": [1.0, 2.0, 2.0]})
    assert dru.DomainOracleRules(reverse).fit().ordered == [("b", "a")]
    tie = pd.DataFrame({"a": [1.0, 2.0, 2.0], "b": [1.0, 3.0, 2.0]})
    assert dru.DomainOracleRules(tie).fit().ordered == [("a", "b")]
    equal = pd.DataFrame({"a": [1.0, 2.0], "b": [1.0, 2.0]})
    assert dru.DomainOracleRules(equal).fit().ordered == []
    v = dru.DomainOracleRules(ordered).fit().violations(pd.DataFrame({"a": [2.0], "b": [2.0]}))
    assert v["consistency"].tolist() == [0.0]


def test_oracle_uniqueness_adds_up_over_key_columns():
    oracle = dru.DomainOracleRules(pd.DataFrame({"id": [1, 2, 3, 4], "lo": [5, 6, 7, 8]})).fit()
    v = oracle.violations(pd.DataFrame({"id": [1, 1, 2, 3], "lo": [5, 5, 7, 7]}))
    assert v["uniqueness"].tolist() == [2.0, 2.0, 1.0, 1.0]
    assert oracle.score(pd.DataFrame({"id": [1], "lo": [5]})).tolist() == [0.0]
    assert oracle.score(pd.DataFrame({"id": [1, 1], "lo": [5, 6]})).dtype == np.float64
