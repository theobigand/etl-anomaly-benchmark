import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))

from tools import chronological_calibration as cc


def test_blocks_move_whole_and_nothing_is_lost():
    order = cc.block_order(23, 5, np.random.default_rng(0))
    assert sorted(order.tolist()) == list(range(23))
    steps = np.diff(order)
    assert (steps == 1).sum() >= 23 - 5  # only block edges break the run


def test_every_source_has_one_class():
    names = [s for members in cc.CLASSES.values() for s in members]
    assert len(names) == len(set(names)) == 22
