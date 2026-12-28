"""Fitting rows are earlier than evaluation rows, and known and unseen entities do not mix."""

import numpy as np
import pandas as pd

from tools import entity_information_study as ei


def test_temporal_split_keeps_time_and_entities_apart():
    groups = np.repeat(np.arange(20), 10)
    year = np.tile(np.arange(2010, 2020), 20)
    faulty = np.random.default_rng(0).random(200) < 0.3
    late, known, unseen, cut = ei.temporal(groups, year, faulty, 1)
    assert year[late].min() >= cut > max(year[known].max(), year[unseen].max())
    assert set(groups[late]) <= set(groups[known])
    assert not set(groups[late]) & set(groups[unseen])


def test_years_read_from_dates_and_integers():
    table = pd.DataFrame({"report_date": pd.to_datetime(["2020-01-01"]), "report_year": [2021]})
    assert ei.years(table, ["report_date"]).tolist() == [2020]
    assert ei.years(table, ["report_year"]).tolist() == [2021]
    assert ei.years(table, ["record_id"]) is None
