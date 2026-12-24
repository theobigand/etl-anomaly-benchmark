"""Per-phase peaks: a block held and released inside a phase shows there and not afterwards."""

from __future__ import annotations

import mmap
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import phase_memory as pm  # noqa: E402


def hold(mib: int) -> None:
    block = mmap.mmap(-1, mib * 2**20)
    view = np.frombuffer(block, dtype=np.uint8)
    view[:] = 1
    del view
    block.close()


def test_each_phase_has_its_own_peak():
    phases = pm.Phases()
    if sys.platform != "darwin":  # the counters are those of the macOS kernel
        assert phases.run("large", lambda: 7) == 7
        assert phases.found == {} and pm.read() is None
        return
    assert phases.run("large", lambda: hold(200) or 7) == 7
    phases.run("small", lambda: hold(20))
    large, small = phases.found["large"], phases.found["small"]
    assert 195 < large["peak_above_start"] < 500
    assert 15 < small["peak_above_start"] < 100
    assert large["peak"] == pytest.approx(large["start"] + large["peak_above_start"], abs=0.1)
    assert large["end"] < large["peak"] - 150
    assert pm.read()["lifetime_peak"] >= large["peak"]


def test_elsewhere_nothing_is_reported(monkeypatch):
    monkeypatch.setattr(pm, "_LIB", None)
    phases = pm.Phases()
    assert phases.run("x", lambda: 1) == 1
    assert phases.found == {} and pm.read() is None
    pm.reset_peak()
