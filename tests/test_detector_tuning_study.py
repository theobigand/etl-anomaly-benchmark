"""The tuning study on one cheap detector: the rule is what is tested."""

import numpy as np
import pytest

from tools import detector_tuning_study as ts


@pytest.mark.parametrize("family", ts.FAMILIES)
def test_data_are_seeded_with_five_percent_anomalies_in_validation_and_test(family):
    a, b = ts.data(3, family), ts.data(3, family)
    assert np.array_equal(a[3].to_numpy(), b[3].to_numpy())
    assert a[2].sum() == 30 and a[4].sum() == 30 and len(a[0]) == 1500


def test_one_cell_reports_default_tuned_and_cost(monkeypatch):
    monkeypatch.setattr(ts, "CONFIGURATIONS", 3)
    cell = ts.one("hbos", "shift", 11)
    assert cell["auc_tuned"] >= 0 and cell["validation_auc_best"] >= 0.5 - 0.2
    assert set(cell["best_params"]) == {"n_bins", "alpha"} and cell["failed_configurations"] == 0
    assert cell["fit_seconds_tuned"] > 0 and cell["peak_mb_default"] > 0


def test_a_detector_whose_every_configuration_fails_is_kept_as_a_failure(monkeypatch):
    real = ts.run

    def run(cls, params, *rest):
        if "n_bins" in params:
            raise RuntimeError("no fit")
        return real(cls, params, *rest)

    monkeypatch.setattr(ts, "run", run)
    monkeypatch.setattr(ts, "CONFIGURATIONS", 2)
    assert ts.one("hbos", "shift", 11) == {"failed": True, "trials": 2}


def test_summary_counts_failed_seeds_and_ranks():
    cell = {"auc_default": 0.6, "auc_tuned": 0.7}
    cells = {n: {f: [cell, {"failed": True}] for f in ts.FAMILIES} for n in ts.SPACES}
    with pytest.warns(Warning):  # constant ranks make the correlation undefined
        s = ts.summarise(cells)
    row = s["by_family"]["shift"]["hbos"]
    assert row["failed_seeds"] == 1 and row["seeds"] == 1 and row["mean_gain"] == pytest.approx(0.1)
