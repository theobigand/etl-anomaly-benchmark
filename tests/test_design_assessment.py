"""The design assessment reuses the family simulation; these checks pin the arithmetic around it."""

from __future__ import annotations

from tools import design_assessment as da


def test_raw_clusters_round_up_and_keep_a_missing_requirement():
    assert da.raw_clusters(82, 1.3) == 107
    assert da.raw_clusters(100, 1.0) == 100
    assert da.raw_clusters(None, 1.3) is None


def test_the_run_covers_every_cell_with_the_three_designs(monkeypatch):
    monkeypatch.setattr(da.fs, "N_GRID", (40, 60))
    monkeypatch.setattr(da.fs, "REPS", 50)
    out = da.run()
    assert len(out["cells"]) == 2 * 2 * 3 * 2
    cell = out["cells"][0]
    assert set(cell["min_effective"]) == {"holm", "single", "gate"}
    assert set(cell["raw_at_design_effect"]) == {"1.0", "1.3", "1.7", "2.0"}
