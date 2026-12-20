"""The join reports licences and origins and names the gaps."""

import json

from tools import candidate_provenance as cp


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj))


def test_join_names_the_gaps(tmp_path):
    ev = tmp_path / cp.EV
    write(
        ev / "confirmatory_candidates_2026-12-20/candidate_list.json",
        {
            "records": [
                {"group": "openml_1", "source": "openml"},
                {"group": "zenodo_2", "source": "zenodo"},
                {"group": "alpha", "source": "earlier"},
                {"group": "beta", "source": "earlier"},
            ]
        },
    )
    write(
        ev / "acquisition_2026-12-18/selection.json",
        {"reserve_candidates": [{"did": 1, "licence": "CC0"}], "exploratory_candidates": []},
    )
    write(
        ev / "acquisition_zenodo_x/selection.json", {"candidates": [{"id": "2", "licence": None}]}
    )
    write(
        ev / "reading/origin_reading.json",
        {"rows": [{"did": "1", "origin_class": "kaggle_mirror"}]},
    )
    write(
        ev / "dataset_registry_v2/acquired_sources.json",
        {"entries": [{"id": "x:alpha", "licence_class": "open"}]},
    )
    out = cp.build(tmp_path)
    assert out["licence_missing"] == ["zenodo_2", "beta"]
    assert out["origin_missing"] == ["zenodo_2"]
    assert (
        out["licence_counts"]["CC0"] == 1
        and out["licence_counts"]["None"] == 2
        and out["records"] == 4
    )
