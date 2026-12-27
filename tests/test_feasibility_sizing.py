import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))

from tools import feasibility_sizing as fs


def test_the_textbook_sample_size_is_reproduced():
    # effect of half a standard deviation, two-sided 0.05, power 0.80: 34 units
    assert fs.clusters_needed(1.0, 0.5) == 34


def test_the_planning_factor_and_design_effect_are_applied():
    out = fs.sizing([0.0, 0.1, 0.2])
    assert abs(out["planning_sd"] - 0.1 * 1.755) < 1e-12
    assert (
        out["effect_0.05"]["raw"] > out["effect_0.05"]["effective"] > out["effect_0.1"]["effective"]
    )
