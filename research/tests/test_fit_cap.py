"""A fit cap fits the detector on a seeded sample of the training rows and changes nothing else."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import campaign_runner as cr
import numpy as np
import obs_failures as of
import pandas as pd
import pilot_runner as pr
import protocol_engine as pe
import pytest
import unit_executor as ex

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def cfg(**kw) -> ex.ExecutionConfig:
    return ex.ExecutionConfig(protocol=kw.pop("protocol", "P-TAB"), detector="iforest", **kw)


def _frame(rows: int = 2000) -> pd.DataFrame:
    rng = np.random.default_rng(0)
    return pd.DataFrame({"a": rng.normal(size=rows), "b": rng.normal(size=rows)})


class Recorder:
    """A detector that remembers the rows it was fitted on."""

    seen: list[pd.DataFrame] = []

    def fit(self, frame):
        Recorder.seen.append(frame)
        return self

    def score(self, frame):
        return pd.Series(np.arange(len(frame), dtype=float), index=frame.index)


def test_the_default_cap_leaves_the_digest_and_the_record_of_earlier_runs_unchanged():
    config = cfg(seed=3)
    legacy = {
        k: v
        for k, v in config.__dict__.items()
        if k
        not in (
            "fit_cap",
            "profile",
            "representation",
            "rule_set",
            "prevalence",
            "contamination",
            "label_definition",
        )
    }
    for key in ("operator", "severity", "preprocessing"):
        legacy.pop(key)
    assert (
        config.digest() == hashlib.sha256(json.dumps(legacy, sort_keys=True).encode()).hexdigest()
    )
    assert "fit_cap" not in ex._config_record(config)
    assert cfg(seed=3, fit_cap=5000).digest() != config.digest()
    assert ex._config_record(cfg(fit_cap=5000))["fit_cap"] == 5000


@pytest.mark.parametrize("bad", [-1, 50])
def test_a_cap_below_one_hundred_rows_is_refused(bad):
    with pytest.raises(ValueError):
        ex.validate_config(cfg(fit_cap=bad))


def test_a_cap_is_refused_outside_p_tab_and_accepted_for_the_rule_baseline_on_p_tab():
    with pytest.raises(of.InapplicableFailure):
        ex.validate_config(cfg(protocol="P-TS", fit_cap=1000))
    ex.validate_config(
        ex.ExecutionConfig(protocol="P-TAB", detector=ex.RULE_BASELINE, fit_cap=1000)
    )


def test_the_rule_baseline_is_fitted_on_the_capped_sample_too(monkeypatch):
    seen = []

    class Spy(pe.TabularConstraints):
        def fit(self, df):
            seen.append(len(df))
            return super().fit(df)

    monkeypatch.setattr(pe, "TabularConstraints", Spy)
    pe.evaluate_data("P-TAB", _frame(), None, faults=2, budget=0.15, use_rule_baseline=True)
    pe.evaluate_data(
        "P-TAB", _frame(), None, faults=2, budget=0.15, use_rule_baseline=True, fit_cap=300
    )
    assert seen[1] == 300 and seen[0] > 300


def test_the_detector_is_fitted_on_the_capped_sample_and_the_cap_is_recorded():
    Recorder.seen = []
    out = pe.evaluate_data("P-TAB", _frame(), Recorder, faults=2, budget=0.15, fit_cap=300)
    assert len(Recorder.seen[0]) == 300
    train = out["partitions"]["train_units"]
    assert out["detector_audit"]["fit"] == {"cap": 300, "train_rows": train, "fit_rows": 300}
    assert out["units_scored"] == out["partitions"]["test_units"]  # scoring is not capped


def test_a_cap_above_the_training_rows_fits_on_all_of_them_and_no_cap_adds_no_record():
    Recorder.seen = []
    out = pe.evaluate_data("P-TAB", _frame(), Recorder, faults=2, budget=0.15, fit_cap=10**6)
    assert len(Recorder.seen[0]) == out["partitions"]["train_units"]
    assert out["detector_audit"]["fit"]["fit_rows"] == out["partitions"]["train_units"]
    Recorder.seen = []
    out = pe.evaluate_data("P-TAB", _frame(), Recorder, faults=2, budget=0.15)
    assert "fit" not in out["detector_audit"]


def test_the_sample_of_a_smaller_cap_is_inside_that_of_a_larger_one():
    Recorder.seen = []
    for cap in (200, 400, 800):
        pe.evaluate_data("P-TAB", _frame(), Recorder, faults=2, budget=0.15, seed=5, fit_cap=cap)
    small, mid, large = (set(f.index) for f in Recorder.seen)
    assert small < mid < large


def test_the_cap_reaches_the_subprocess_and_the_campaign_rows():
    spec = {
        "study": "s", "purpose": "exploratory", "owner_seed": 1,
        "participations": [{"group": "g", "category": "C1", "protocol": "P-TAB"}],
        "detectors": ["zscore", "iforest"],
        "arms": [
            {"protocol": "P-TAB", "operator": "registered", "severity": 0.0,
             "detectors": ["zscore"]},
            {"protocol": "P-TAB", "operator": "registered", "severity": 0.0, "fit_cap": 2000,
             "detectors": ["iforest"]},
        ],
    }  # fmt: skip
    rows = cr.expand(spec)
    assert [(r["detector"], r.get("fit_cap", 0)) for r in rows] == [
        ("zscore", 0),
        ("iforest", 2000),
    ]
    assert cr.config_for(rows[1], spec).fit_cap == 2000
    assert (
        pr.ex.build_parser().parse_args(["--protocol", "P-TAB", "--fit-cap", "7000"]).fit_cap
        == 7000
    )


def test_a_cap_that_does_not_bind_on_a_table_is_not_planned_for_it():
    spec = {
        "study": "s", "purpose": "exploratory", "owner_seed": 1,
        "participations": [
            {"group": "big", "category": "C1", "protocol": "P-TAB", "train_rows": 90000},
            {"group": "small", "category": "C1", "protocol": "P-TAB", "train_rows": 30000},
        ],
        "detectors": ["iforest"],
        "arms": [
            {"protocol": "P-TAB", "operator": "registered", "severity": 0.0, "fit_cap": 50000},
            {"protocol": "P-TAB", "operator": "registered", "severity": 0.0},
        ],
    }  # fmt: skip
    planned = [(r["group"], r.get("fit_cap", 0)) for r in cr.expand(spec)]
    assert planned == [("big", 50000), ("big", 0), ("small", 0)]


def _fitted_index(cap: int, seed: int = 5, rule: bool = False) -> pd.Index:
    """Index of the rows a learned detector (or the rule baseline) was fitted on."""
    seen: list[pd.Index] = []
    if rule:

        class Spy(pe.TabularConstraints):
            def fit(self, df):
                seen.append(df.index)
                return super().fit(df)

        original, pe.TabularConstraints = pe.TabularConstraints, Spy
        try:
            pe.evaluate_data(
                "P-TAB", _frame(), None, faults=2, budget=0.15, seed=seed, fit_cap=cap,
                use_rule_baseline=True,
            )  # fmt: skip
        finally:
            pe.TabularConstraints = original
    else:
        Recorder.seen = []
        pe.evaluate_data("P-TAB", _frame(), Recorder, faults=2, budget=0.15, seed=seed, fit_cap=cap)
        seen = [Recorder.seen[0].index]
    return seen[0]


@pytest.mark.parametrize("rule", [False, True])
def test_the_capped_sample_is_the_seeded_sample_and_a_cap_equal_to_the_rows_keeps_their_order(rule):
    full = _fitted_index(0, rule=rule)
    assert _fitted_index(len(full), rule=rule).equals(full)  # equal cap: no resampling, same order
    assert _fitted_index(len(full) - 1, rule=rule).equals(
        full.to_series().sample(n=len(full) - 1, random_state=5).index
    )
    assert len(_fitted_index(1, rule=rule)) == 1  # the smallest cap still caps
    assert not _fitted_index(300, seed=5, rule=rule).equals(_fitted_index(300, seed=6, rule=rule))


def test_the_smallest_accepted_cap_is_one_hundred_rows_and_the_refusals_say_why():
    ex.validate_config(cfg(fit_cap=100))
    with pytest.raises(ValueError, match="^fit_cap is 0 .no cap. or at least 100 rows$"):
        ex.validate_config(cfg(fit_cap=99))
    with pytest.raises(of.InapplicableFailure, match="^a fit cap applies to P-TAB only$"):
        ex.validate_config(cfg(protocol="P-TS", fit_cap=1000))


def test_a_cap_equal_to_the_training_rows_is_not_planned():
    spec = {
        "study": "s", "purpose": "exploratory", "owner_seed": 1,
        "participations": [
            {"group": "g", "category": "C1", "protocol": "P-TAB", "train_rows": 5000}
        ],
        "detectors": ["iforest"],
        "arms": [{"protocol": "P-TAB", "operator": "registered", "severity": 0.0, "fit_cap": 5000}],
    }  # fmt: skip
    assert cr.expand(spec) == []
    spec["participations"][0]["train_rows"] = 5001
    assert len(cr.expand(spec)) == 1
