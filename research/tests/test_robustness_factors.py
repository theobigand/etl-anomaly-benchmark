"""Prevalence, training contamination, label definition and the metrics of the engine."""

import ground_truth as gt
import injection_mechanisms as im
import injection_validation as iv
import injection_validation_units as uv
import numpy as np
import pandas as pd
import protocol_engine as pe
import pytest
import unit_executor as ex


def _table(n=9000, seed=0):
    rng = np.random.default_rng(seed)
    frame = pd.DataFrame(rng.normal(10, 2, size=(n, 3)), columns=["a", "b", "c"])
    frame["d"] = frame["a"] + 5
    return frame


class Recording:
    def __init__(self):
        self.fitted = None

    def fit(self, x):
        self.fitted = x.copy()
        return self

    def score(self, x):
        return pd.Series(x.abs().sum(axis=1).to_numpy(), index=[str(i) for i in x.index])


def _run(**kw):
    spy = Recording()
    kw.setdefault("operator", "scale")
    kw.setdefault("severity", 10.0)
    out = pe.evaluate_data("P-TAB", _table(), lambda: spy, seed=3, faults=0, budget=0.01, **kw)
    return out, spy


def test_defaults_keep_the_digest_and_each_factor_changes_it():
    base = ex.ExecutionConfig(protocol="P-TAB", detector="knn")
    explicit = ex.ExecutionConfig(
        protocol="P-TAB",
        detector="knn",
        prevalence=0.0,
        contamination=0.0,
        label_definition="intended",
    )
    assert base.digest() == explicit.digest()
    assert "prevalence" not in ex._config_record(base)
    for change in (
        {"prevalence": 0.05},
        {"contamination": 0.05},
        {"label_definition": "effective"},
    ):
        other = ex.ExecutionConfig(protocol="P-TAB", detector="knn", **change)
        assert other.digest() != base.digest()
        assert ex._config_record(other)[next(iter(change))] == next(iter(change.values()))


def test_prevalence_sets_the_injected_share_and_the_budget_stays():
    low, _ = _run(prevalence=0.01)
    high, _ = _run(prevalence=0.10)
    test_units = low["partitions"]["test_units"]
    assert low["positives"] == round(0.01 * test_units)
    assert high["positives"] == round(0.10 * test_units)
    assert high["k"] == low["k"]
    assert high["max_recall"] == pytest.approx(high["k"] / high["positives"])
    assert high["metrics"]["prevalence"] == pytest.approx(high["positives"] / test_units)
    assert high["factors"]["prevalence"] == 0.10


def test_contamination_touches_training_rows_only():
    clean, clean_spy = _run()
    dirty, dirty_spy = _run(contamination=0.10)
    assert clean["detail"]["truth"] == dirty["detail"]["truth"]
    assert "factors" not in clean
    rows = dirty["factors"]["contaminated_training_rows"]
    assert rows == round(0.10 * dirty["partitions"]["train_units"])
    assert dirty["factors"]["contaminated_validation_rows"] == 0
    assert dirty["checks"]["contamination_effective"]
    assert not np.allclose(clean_spy.fitted.to_numpy(), dirty_spy.fitted.to_numpy())


def test_an_unchanged_labelled_row_is_refused_or_dropped_never_counted(monkeypatch):
    real = pe._inject_test

    def padded(protocol, data, faults, seed, *args, **kwargs):
        out, truth = real(protocol, data, faults, seed, *args, **kwargs)
        spare = next(str(i) for i in data.index if str(i) not in truth)
        return out, sorted([*truth[1:], spare])

    monkeypatch.setattr(pe, "_inject_test", padded)
    with pytest.raises(Exception, match="injection_effective"):
        _run()
    out, _ = _run(label_definition="effective")
    assert out["factors"]["effective_positives"] == out["factors"]["intended_positives"] - 1
    assert out["positives"] == out["factors"]["effective_positives"]


def test_factor_requests_that_cannot_be_honoured_are_refused():
    with pytest.raises(ValueError, match="not both"):
        pe.evaluate_data("P-TAB", _table(), Recording, faults=5, prevalence=0.1)
    with pytest.raises(Exception, match="P-TAB only"):
        pe.evaluate_data("P-SEQ", {}, Recording, contamination=0.1)
    with pytest.raises(ValueError, match="lie in"):
        pe.evaluate_data("P-TAB", _table(), Recording, contamination=1.0)
    with pytest.raises(ValueError, match="label_definition"):
        pe.evaluate_data("P-TAB", _table(), Recording, label_definition="semantic")
    with pytest.raises(Exception, match="domain oracle"):
        pe.evaluate_data(
            "P-TAB",
            _table(),
            use_rule_baseline=True,
            rule_set="domain_oracle",
            contamination=0.1,
        )


def test_the_corrected_column_exchange_changes_every_labelled_row():
    frame = _table(200)
    frame.loc[frame.index[:150], ["a", "b", "c", "d"]] = np.nan
    out, rows = im.misaligned_fields_v2(frame, 1, 20)
    truth = [str(r) for r in rows]
    assert gt.effective_rows(frame, out, truth) == truth
    assert iv.validate("misaligned_fields_v2", frame, out, truth, requested=20).passed
    with pytest.raises(ValueError, match="count exceeds"):
        im.misaligned_fields_v2(frame, 1, 51)


def test_cell_row_and_batch_aggregation():
    before = pd.DataFrame({"a": [1.0, np.nan, 3.0], "b": ["x", "y", None]})
    after = before.copy()
    after.loc[0, "a"] = 2.0
    cells = gt.changed_cells(before, after)
    assert cells.to_numpy().sum() == 1
    assert gt.effective_rows(before, after, ["1", "0"]) == ["0"]
    groups = {"0": "w1", "1": "w1", "2": "w2"}
    assert gt.group_labels(["0"], groups) == {"w1"}
    assert gt.group_labels(["0"], groups, min_share=1.0) == set()
    assert gt.group_labels(["0", "1", "2"], groups, min_share=1.0) == {"w1", "w2"}


def test_metrics_on_a_perfect_and_a_non_finite_ranking():
    scores = pd.Series([0.9, 0.8, 0.1, 0.0], index=list("abcd"))
    out = gt.metrics(scores, ["a", "b"], ["a", "c"])
    assert out["auroc"] == out["average_precision"] == out["recall_at_positives"] == 1.0
    assert out["precision_at_budget"] == 0.5 and out["false_alert_rate"] == 0.5
    scores["d"] = np.nan
    assert gt.metrics(scores, ["a"], ["a"])["auroc"] is None


def test_the_corrected_exchange_between_an_integer_and_a_decimal_column_is_accepted():
    frame = pd.DataFrame({"count": np.arange(1, 101), "ratio": np.arange(1, 101) + 0.5})
    out, rows = im.misaligned_fields_v2(frame, 2, 10)
    truth = [str(r) for r in rows]
    result = iv.validate("misaligned_fields_v2", frame, out, truth, requested=10)
    assert result.failed == []
    half = out.copy()
    half.loc[rows[0], "ratio"] = float(int(frame.at[rows[0], "count"])) + 0.25
    assert "exchange_is_exact" in iv.validate("misaligned_fields_v2", frame, half, truth).failed


def test_an_embedded_value_carries_another_cell_of_its_row():
    frame = pd.DataFrame({"city": list("abcdefghij"), "zip": range(10), "n": [np.nan] * 10})
    out, rows = im.embedded_value(frame, 3, 4)
    truth = [str(r) for r in rows]
    assert iv.validate("embedded_value", frame, out, truth, requested=4).failed == []
    assert all(out.at[r, "city"] == f"{frame.at[r, 'city']} {frame.at[r, 'zip']}" for r in rows)
    wrong = out.copy()
    wrong.loc[rows[0], "city"] = frame.at[rows[0], "city"] + " 99"
    failed = iv.validate("embedded_value", frame, wrong, truth).failed
    assert failed == ["another_value_of_the_row_is_appended"]
    with pytest.raises(ValueError, match="count exceeds"):
        im.embedded_value(frame, 3, 11)
    with pytest.raises(ValueError, match="text column and another"):
        im.embedded_value(frame[["zip"]], 3, 1)


def test_a_wrong_parent_passes_integrity_and_only_its_validator_sees_it():
    parent = pd.DataFrame({"parent_id": np.arange(20)})
    rng = np.random.default_rng(0)
    child = pd.DataFrame({"parent_id": rng.integers(0, 20, 9000), "x": rng.normal(size=9000)})
    data = {"parent": parent, "child": child}
    out, truth = pe._inject_test("P-REL", data, 12, 4, operator="wrong_parent")
    assert out["child"]["parent_id"].isin(parent["parent_id"]).all()
    check = uv.validate_units("P-REL", "wrong_parent", data, out, truth, 0.0, 12)
    assert check.failed == [] and "new_reference_exists" in check.checks
    broken = uv.validate_units("P-REL", "registered", data, out, truth, 0.0, 12)
    assert broken.failed == ["new_reference_is_absent"]
    result = pe.evaluate_data(
        "P-REL",
        data,
        use_rule_baseline=True,
        seed=4,
        faults=0,
        budget=0.01,
        operator="wrong_parent",
    )
    assert result["checks"]["injection_effective"] and result["recall_at_k"] < 0.2
    with pytest.raises(Exception, match="two parents"):
        pe._inject_test("P-REL", {**data, "parent": parent.iloc[:1]}, 2, 1, operator="wrong_parent")
