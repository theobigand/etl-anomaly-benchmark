import numpy as np
import pandas as pd

from tools import wikimedia_loss_study as w


def test_a_deep_dip_is_flagged_and_its_recovery_is_not_a_second_deficit():
    hours = pd.date_range("2020-01-01", periods=24 * 7 * 12, freq="h")
    rng = np.random.default_rng(0)
    views = pd.Series(1000 + rng.normal(0, 5, len(hours)), index=hours)
    views.iloc[1500:1503] = 700
    affected = pd.Series(False, index=hours)
    affected.iloc[1500:1503] = True
    found = {arm: w.measure(score, affected, ~affected) for arm, score in w.monitors(views).items()}
    assert found["seasonal_deficit"]["finds"] and found["seasonal_deficit"]["delay_hours"] == 0
    assert found["sudden_deficit"]["notices"] and not found["sudden_deficit"]["finds"]
