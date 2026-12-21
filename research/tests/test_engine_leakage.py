"""Leakage through the integrated engine: what the test rows, their labels and the faults injected
into them can and cannot influence (issue 338, remediation task R02).

Each test runs ``protocol_engine.evaluate_data`` with a detector that records what it is fitted on.
The contract: everything fitted, tuned or calibrated sees the training partition only; the alert
count depends on the number of scored units and the budget, never on scores or labels.
"""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import engine_tuning as et  # noqa: E402
import fault_protocols as fp  # noqa: E402
import protocol_engine as pe  # noqa: E402

PROTOCOLS = pe.PROTOCOLS


class Spy:
    """Records the frame it is fitted on and scores every row by its absolute sum."""

    fitted: list[pd.DataFrame] = []

    def fit(self, df):
        Spy.fitted.append(df.copy())
        return self

    def score(self, df):
        return df.abs().sum(axis=1).astype(float)


def fit_input(protocol, raw, **kwargs):
    Spy.fitted = []
    result = pe.evaluate_data(protocol, raw, Spy, seed=3, **kwargs)
    assert len(Spy.fitted) == 1
    return Spy.fitted[0], result


def _test_keys(protocol, raw):
    parts, _ = pe.partition_units(protocol, raw)
    keys = [str(i) for i in range(len(raw["child"] if protocol == "P-REL" else raw))]
    if protocol == "P-SEQ":
        keys = sorted(raw)
    return fp.hash_partition(keys, pe.SPLIT_FRACTIONS)["test"], parts


def scramble_test_rows(protocol, raw):
    """A copy of ``raw`` whose test partition (and only it) is replaced by extreme values."""
    raw = copy.deepcopy(raw)
    test, parts = _test_keys(protocol, raw)
    if protocol == "P-TAB":
        ids = parts["test"].index
        for col in raw.columns:
            if pd.api.types.is_numeric_dtype(raw[col]):
                raw.loc[ids, col] = raw.loc[ids, col] * 1000 + 777
            else:  # the levels stay valid, their assignment to rows changes
                raw.loc[ids, col] = raw.loc[ids, col].to_numpy()[::-1]
    elif protocol == "P-TS":
        ids = parts["test"].index
        raw.loc[ids] = raw.loc[ids] * 1000 + 777
    elif protocol == "P-SEQ":
        donor = next(iter(parts["train"].values()))
        for key in test:
            raw[key] = list(donor)[::-1]
    elif protocol == "P-REL":
        ids = parts["test"]["child"].index
        raw["child"].loc[ids, "qty"] = raw["child"]["qty"].max() * 1000
    else:
        donor = copy.deepcopy(parts["train"][0])
        for key in test:
            raw[int(key)] = copy.deepcopy(donor)
    return raw


@pytest.mark.parametrize("protocol", PROTOCOLS)
def test_the_fitted_rows_do_not_depend_on_the_test_partition(protocol):
    raw = pe.synthetic_fixture(protocol, seed=11)
    base, _ = fit_input(protocol, raw)
    other, _ = fit_input(protocol, scramble_test_rows(protocol, raw))
    pd.testing.assert_frame_equal(base, other)


@pytest.mark.parametrize("protocol", PROTOCOLS)
def test_the_fitted_rows_do_not_depend_on_the_faults_injected_into_the_test_partition(protocol):
    raw = pe.synthetic_fixture(protocol, seed=11)
    base, _ = fit_input(protocol, raw, faults=2)
    for kwargs in ({"faults": 3}, {"budget": 0.3}):
        other, _ = fit_input(protocol, raw, **kwargs)
        pd.testing.assert_frame_equal(base, other)


@pytest.mark.parametrize("protocol", ["P-TAB", "P-TS"])
def test_the_fitted_rows_do_not_depend_on_the_operator_or_its_severity(protocol):
    raw = pe.synthetic_fixture(protocol, seed=11)
    ops = {"P-TAB": ("scale", "shift"), "P-TS": ("level_shift", "spike")}[protocol]
    base, _ = fit_input(protocol, raw, operator=ops[0], severity=3.0)
    other, _ = fit_input(protocol, raw, operator=ops[1], severity=9.0)
    pd.testing.assert_frame_equal(base, other)


@pytest.mark.parametrize("protocol", PROTOCOLS)
def test_changing_the_training_partition_does_change_the_fitted_rows(protocol):
    """The comparison above has teeth: the same probe on the training side is detected."""
    raw = pe.synthetic_fixture(protocol, seed=11)
    base, _ = fit_input(protocol, raw)
    mutated = copy.deepcopy(raw)
    parts, _ = pe.partition_units(protocol, mutated)
    if protocol == "P-TAB":
        mutated.loc[parts["train"].index, "amount"] += 1000.0
    elif protocol == "P-TS":
        mutated.loc[parts["train"].index] += 1000.0
    elif protocol == "P-SEQ":
        key = next(iter(parts["train"]))
        mutated[key] = list(mutated[key])[::-1] + list(mutated[key])
    elif protocol == "P-REL":
        mutated["child"].loc[parts["train"]["child"].index, "qty"] += 1000.0
    else:
        key = fp.hash_partition([str(i) for i in range(len(mutated))], pe.SPLIT_FRACTIONS)[
            "reference"
        ][0]
        mutated[int(key)] = {"other": mutated[int(key)]}
    other, _ = fit_input(protocol, mutated)
    assert not base.equals(other)


def test_a_featurizer_fitted_on_the_pooled_rows_would_be_caught(monkeypatch):
    original = pe._featurize_protocol

    def pooled(protocol, train, test, preprocessing="pooled", path=pe.ur.PATH):
        both = pd.concat([train, test])  # the leak: statistics from the test rows too
        ft = pe.TypedTabFeaturizer().fit(both)
        return ft.transform(train), ft.transform(test)

    raw = pe.synthetic_fixture("P-TAB", seed=11)
    scrambled = raw.copy()
    test_ids = pe.partition_units("P-TAB", raw)[0]["test"].index
    scrambled.loc[test_ids, "category"] = "A"  # moves the pooled level frequencies
    monkeypatch.setattr(pe, "_featurize_protocol", pooled)
    base, _ = fit_input("P-TAB", raw)
    other, _ = fit_input("P-TAB", scrambled)
    assert not base.equals(other)
    monkeypatch.setattr(pe, "_featurize_protocol", original)


@pytest.mark.parametrize("protocol", PROTOCOLS)
def test_the_alert_count_depends_on_the_unit_count_and_the_budget_only(protocol):
    raw = pe.synthetic_fixture(protocol, seed=11)
    _, first = fit_input(protocol, raw, faults=2)
    _, second = fit_input(protocol, scramble_test_rows(protocol, raw), faults=3)
    assert first["k"] == second["k"] == pe.us.alert_count(first["units_scored"], 0.15)


def test_no_row_is_fitted_and_scored_at_once_in_the_tabular_protocol():
    raw = pe.synthetic_fixture("P-TAB", seed=11)
    fitted, result = fit_input("P-TAB", raw)
    scored = set(result["detail"]["scores"].index)
    assert set(fitted.index).isdisjoint(scored)
    assert set(result["detail"]["truth"]) <= scored


def test_the_series_split_is_chronological_and_leaves_a_gap_at_each_boundary():
    raw = pe.synthetic_fixture("P-TS", seed=11)
    parts, summary = pe.partition_units("P-TS", raw)
    assert parts["train"].index.max() < parts["validation"].index.min()
    assert parts["validation"].index.max() < parts["test"].index.min()
    assert summary.train_units > 0 and summary.test_units > 0


def test_the_tuned_selection_through_the_engine_sees_the_training_rows_only(monkeypatch):
    seen = []
    real = et.select

    def spy(base, df, **kwargs):
        seen.append(df.copy())
        return real(base, df, **kwargs)

    monkeypatch.setattr(et, "select", spy)
    rng = np.random.default_rng(0)
    raw = pd.DataFrame({"a": rng.normal(size=400), "b": rng.normal(size=400)})

    def run(data):
        seen.clear()
        pe.evaluate_data("P-TAB", data, lambda: et.TunedHbos(budget=2), seed=3)
        assert len(seen) == 1
        return seen[0]

    base = run(raw)
    test_ids = pe.partition_units("P-TAB", raw)[0]["test"].index
    changed = raw.copy()
    changed.loc[test_ids, "a"] = 1e6
    pd.testing.assert_frame_equal(base, run(changed))
    assert len(base) == len(pe.partition_units("P-TAB", raw)[0]["train"])
