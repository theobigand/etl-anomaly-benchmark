"""The audit finds copies, subsets and column subsets, and leaves independent tables alone."""

import numpy as np
import pandas as pd

from tools import duplication_audit as da


def frame(seed, rows=400, columns=6):
    rng = np.random.default_rng(seed)
    return pd.DataFrame(rng.normal(size=(rows, columns)), columns=[f"c{i}" for i in range(columns)])


def sketches(*frames):
    return {f"t{i}": da.table_sketches(f) for i, f in enumerate(frames)}


def test_a_copy_a_row_subset_and_a_column_subset_are_related_but_an_independent_table_is_not():
    a = frame(1)
    subset = a.sample(frac=0.9, random_state=3).reset_index(drop=True)
    columns = a[["c0", "c1", "c2"]].copy()
    other = frame(2)
    pairs = da.related(sketches(a, subset, columns, other))
    names = {(p["a"], p["b"]) for p in pairs}
    assert ("t0", "t1") in names and ("t0", "t2") in names
    assert not any("t3" in pair for pair in names)


def test_low_cardinality_and_label_columns_are_not_sketched():
    f = pd.DataFrame({"flag": [0, 1] * 100, "label": range(200), "x": np.arange(200) * 1.5})
    assert set(da.table_sketches(f)) == {"x"}


def test_a_dense_integer_range_is_an_index_and_is_not_sketched():
    f = pd.DataFrame({"id": np.arange(500), "wide": np.arange(500) * 7})
    assert set(da.table_sketches(f)) == {"wide"}


def test_jaccard_of_identical_and_disjoint_sketches():
    s = da.sketch(pd.Series(np.arange(500) * 7))
    t = da.sketch(pd.Series(np.arange(10_000, 10_500) * 7))
    assert da.jaccard(s, s) == 1.0 and da.jaccard(s, t) == 0.0


def test_audit_reports_only_pairs_that_involve_a_candidate(tmp_path):
    a = frame(1)
    a.to_csv(tmp_path / "ref1.csv", index=False)
    a.sample(frac=0.9, random_state=3).to_csv(tmp_path / "cand1.csv", index=False)
    frame(5).to_csv(tmp_path / "cand2.csv", index=False)
    frame(6).to_csv(tmp_path / "ref2.csv", index=False)
    (tmp_path / "bad.csv").write_bytes(b"")
    out = da.audit(
        [tmp_path / "cand1.csv", tmp_path / "cand2.csv", tmp_path / "bad.csv"],
        [tmp_path / "ref1.csv", tmp_path / "ref2.csv"],
    )
    assert out["candidates_with_a_related_table"] == [f"{tmp_path.name}/cand1.csv"]
    assert len(out["related_pairs"]) == 1 and out["candidates"] == 2
    assert out["unreadable"] == [f"{tmp_path.name}/bad.csv"]


def test_a_table_listed_as_candidate_and_reference_stays_a_candidate(tmp_path):
    frame(1).to_csv(tmp_path / "a.csv", index=False)
    frame(1).to_csv(tmp_path / "b.csv", index=False)
    both = [tmp_path / "a.csv", tmp_path / "b.csv"]
    out = da.audit([tmp_path / "a.csv"], both)
    assert out["candidates"] == 1 and out["reference"] == 1 and len(out["related_pairs"]) == 1
