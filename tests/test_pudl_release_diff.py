import numpy as np
import pandas as pd

from tools import pudl_release_diff as rd


def test_a_new_fault_is_visible_and_an_old_one_is_inherited():
    previous = pd.DataFrame({"id": range(40), "v": [1.0] * 40})
    faulty = previous.assign(v=[9.0] * 4 + [1.0] * 36)
    truth = np.arange(40) < 4
    assert rd.reached(previous, faulty, truth, ["id"], ["v"])["reading"] == "visible"
    assert rd.reached(faulty, faulty, truth, ["id"], ["v"])["reading"] == "inherited"
