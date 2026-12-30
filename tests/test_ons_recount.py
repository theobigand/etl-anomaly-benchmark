import pandas as pd

from tools.ons_recount import count, fixed_scope, moved, read


def series(values):
    return pd.Series(
        values,
        index=pd.MultiIndex.from_tuples([("2016", "AAAA"), ("2016 Q1", "AAAA"), ("2017", "BBBB")]),
    )


def test_recount_rules(tmp_path):
    old = series([100.0, 0.0, 10.0])
    assert moved(series([102.0, 5.0, 10.0]), old, 0.01).tolist() == [True, False, False]
    # only the named period counts, and a value repeated from the release before is reported as such
    files = [
        (2016, 2016, "AAAA was wrong", series([102.0, 1.0, 20.0]), old, series([102.0, 1.0, 10.0]))
    ]
    assert count(files, 0.001) == {
        "notices": 1,
        "wrong_cells": 1,
        "present_before": 1,
        "repeated_before": 1,
        "mostly_repeated": 1,
    }
    path = tmp_path / "x.csv"
    path.write_text('"CDID","AAAA"\n"2016","1.5"\n"note","x"\n')
    assert read(path).to_dict() == {("2016", "AAAA"): 1.5}


def test_fixed_scope_varies_only_the_cut_off():
    index = pd.MultiIndex.from_tuples([("2000", "AAAA"), ("2000", "BBBB")])
    faulty = pd.Series([1.0005, 2.0], index=index)
    right = pd.Series([1.0, 1.0], index=index)
    out = fixed_scope([(None, None, "", faulty, right, faulty)], cuts=(0.0, 0.001))
    assert [out[c]["eligible_cells"] for c in ("0.0", "0.001")] == [1, 1]
    assert [out[c]["wrong_cells"] for c in ("0.0", "0.001")] == [1, 1]
    assert out["0.001"]["repeated_before"] == 1
