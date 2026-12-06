"""Published benchmark tables must agree with the archived result files.

The manuscript is read with its generated macros expanded (``tests/manuscript_text.py``). The
per-dataset benchmark tables of the earlier manuscript are no longer part of it; the two calibration
tables below are.
"""

import re
from decimal import Decimal
from pathlib import Path

import pandas as pd
import pytest

from tests.manuscript_text import manuscript

ROOT = Path(__file__).resolve().parents[1]


def test_fixed_calibration_table_matches_both_archived_protocols():
    text = manuscript()
    table = re.search(r"\\label\{tab:fixed\}(.*?)\\end\{table\}", text, re.S)
    assert table
    datasets = {
        "Credit Card Fraud": "credit_card",
        "Cardio": "cardio",
        "Water Quality": "water_quality",
    }
    seen = set()
    for line in table.group(1).splitlines():
        title = line.split("&", 1)[0].strip()
        if title not in datasets:
            continue
        name = datasets[title]
        seen.add(name)
        baseline = pd.read_csv(ROOT / "verification/evidence" / f"benchmark_{name}.csv")
        fixed = pd.read_csv(ROOT / "verification/evidence" / f"fixed_benchmark_{name}.csv")
        baseline = baseline.set_index("detector").loc["isolation_forest"]
        fixed = fixed.set_index("detector").loc["isolation_forest"]
        shown = [Decimal(cell.strip().removesuffix(r"\\")) for cell in line.split("&")[1:]]
        actual = [
            baseline.f1_mean,
            fixed.f1_mean,
            baseline.flagged_pct_mean,
            fixed.flagged_pct_mean,
        ]
        assert len(shown) == len(actual)
        for rounded, value in zip(shown, actual, strict=True):
            assert abs(Decimal(str(value)) - rounded) <= Decimal("0.0005")
        assert baseline.pr_auc_mean == pytest.approx(fixed.pr_auc_mean)
    assert seen == set(datasets.values())


def test_contamination_sweep_table_matches_the_archived_sweep():
    text = manuscript()
    table = re.search(r"\\label\{tab:contam\}(.*?)\\end\{table\}", text, re.S)
    assert table
    datasets = {
        "Credit Card Fraud": "credit_card",
        "Cardio": "cardio",
        "Water Quality": "water_quality",
        "Synthetic": "synthetic",
    }
    sweep = pd.read_csv(ROOT / "verification/evidence/contamination_sweep.csv")
    checked = 0
    for line in table.group(1).splitlines():
        if "&" not in line:
            continue
        title, contamination, *cells = (cell.strip() for cell in line.split("&"))
        if title not in datasets:
            continue
        is_prevalence = contamination.startswith("prev.")
        value = Decimal(re.search(r"\d+\.\d+", contamination).group())
        rows = sweep[(sweep.dataset == datasets[title]) & (sweep.is_prevalence == is_prevalence)]
        rows = rows[(rows.contamination.map(Decimal.from_float) - value).abs() < Decimal("0.0006")]
        assert len(rows) == 1, (title, contamination)
        for column, cell in zip(("precision", "recall", "flagged_pct"), cells, strict=True):
            shown = Decimal(re.sub(r"[^0-9.]", "", cell))
            actual = Decimal(str(rows.iloc[0][column]))
            tolerance = Decimal("0.5") * Decimal(10) ** shown.as_tuple().exponent
            assert abs(actual - shown) <= tolerance, (title, contamination, column, shown, actual)
        checked += 1
    assert checked == 8
