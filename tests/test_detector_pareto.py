"""Pareto front mechanics, and the nested-selection property of the tuning study."""

import numpy as np
import pytest

from tools import detector_pareto as dp
from tools import detector_tuning_study as dts


def pt(auc, seconds, mb):
    return {"auc": auc, "seconds": seconds, "peak_mb": mb}


def test_dominance_and_front():
    a, b, c, d = pt(0.9, 1, 1), pt(0.8, 2, 2), pt(0.95, 5, 1), pt(0.9, 1, 1)
    assert dp.dominates(a, b) and not dp.dominates(a, c) and not dp.dominates(a, d)
    assert dp.front([a, b, c, d]) == [a, c, d]  # an exact tie keeps both points


def test_points_average_over_seeds_and_skip_failed_runs():
    run = {
        f"{k}_{arm}": v
        for arm in ("default", "tuned")
        for k, v in {"auc": 0.8, "fit_seconds": 1.0, "score_seconds": 0.5, "peak_mb": 3.0}.items()
    }
    study = {
        "cells": {
            "x": {"f": [run, {**run, "auc_default": 0.6, "auc_tuned": 1.0}, {"failed": True}]}
        }
    }
    default, tuned = dp.points(study)["f"]
    assert default["auc"] == pytest.approx(0.7) and tuned["auc"] == pytest.approx(0.9)
    assert default["seconds"] == pytest.approx(1.5)


def test_selection_ignores_test_labels(monkeypatch):
    """The configuration is chosen on the validation part only: flipping test labels changes the
    reported test area but not the chosen configuration."""
    real = dts.data

    def flipped(seed, family):
        train, val, val_y, test, test_y = real(seed, family)
        return train, val, val_y, test, 1 - test_y

    first = dts.one("hbos", "shift", 11)
    monkeypatch.setattr(dts, "data", flipped)
    second = dts.one("hbos", "shift", 11)
    assert first["best_params"] == second["best_params"]
    assert first["validation_auc_best"] == second["validation_auc_best"]
    assert not np.isclose(first["auc_tuned"], second["auc_tuned"])
