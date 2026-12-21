"""Each learned-detector run carries an audit: settings, convergence flag, non-finite scores."""

from __future__ import annotations

import numpy as np
import pandas as pd
import protocol_engine as pe

from etl_benchmark.quality.autoencoder import AutoencoderDetector
from etl_benchmark.quality.rules import ZScoreDetector


def _frame(rows: int = 400) -> pd.DataFrame:
    rng = np.random.default_rng(0)
    return pd.DataFrame({"a": rng.normal(size=rows), "b": rng.normal(size=rows)})


def test_learned_detector_run_records_its_settings_and_convergence():
    out = pe.evaluate_data("P-TAB", _frame(), AutoencoderDetector, faults=2, budget=0.15)
    audit = out["detector_audit"]
    assert audit["non_finite_scores"] == 0
    assert isinstance(audit["settings"]["converged"], bool)
    assert audit["settings"]["n_iter"] >= 1


def test_detector_without_settings_still_reports_non_finite_count():
    out = pe.evaluate_data("P-TAB", _frame(), ZScoreDetector, faults=2, budget=0.15)
    assert out["detector_audit"] == {"non_finite_scores": 0, "settings": None, "features": 4}


def test_rule_baseline_run_has_no_detector_audit():
    out = pe.evaluate_data("P-TAB", _frame(), None, faults=2, budget=0.15, use_rule_baseline=True)
    assert "detector_audit" not in out
