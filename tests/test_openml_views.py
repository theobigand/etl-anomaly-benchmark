"""Views and registry of the newly acquired tables (no network)."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from tools import openml_views as ov


def _table(rows=1500):
    rng = np.random.default_rng(0)
    return pd.DataFrame(
        {
            "a": rng.normal(size=rows),
            "b": rng.normal(size=rows),
            "c": rng.integers(0, 5, rows),
            "d": rng.normal(size=rows),
            "const": 1,
            "mostly_missing": [None] * (rows - 10) + [1.0] * 10,
            "ident": [f"id{i}" for i in range(rows)],
            "kind": rng.choice(["x", "y", "z"], rows),
        }
    )


def test_clean_drops_constant_missing_and_identifier_columns_and_says_so():
    frame, dropped = ov.clean(_table())
    assert list(frame.columns) == ["a", "b", "c", "d", "kind"]
    assert dropped == {
        "constant": ["const"],
        "mostly_missing": ["mostly_missing"],
        "identifier_or_text": ["ident"],
    }


def test_stratum_follows_the_numeric_share():
    assert ov.stratum(_table()[["a", "b", "c", "d"]]) == "C1"
    assert ov.stratum(_table()[["a", "kind", "ident"]]) == "C2a"


def test_build_writes_the_three_registry_files_and_the_view(tmp_path):
    raw = tmp_path / "raw"
    for did, rows in (("1", 1500), ("2", 50)):
        (raw / did / "raw").mkdir(parents=True)
        _table(rows).to_parquet(raw / did / "raw" / "dataset.pq")
    groups = {
        "groups": [
            {
                "id": f"openml:{d}",
                "partition": "reserve",
                "protected_reserve": True,
                "sha256": "s" + d,
            }
            for d in ("1", "2")
        ]
    }
    (tmp_path / "g.json").write_text(json.dumps(groups))
    out = tmp_path / "evidence"
    summary = ov.build(tmp_path / "g.json", raw, tmp_path / "views", out)
    assert summary == {"experiment_ready": 1, "skipped_after_cleaning": 1}
    facts = json.loads((out / "readiness_facts.json").read_text())["facts"]
    (fact,) = facts.values()
    assert fact["protocol_id"] == "P-TAB" and fact["units"] == 1500 and fact["protected_reserve"]
    manifest = json.loads((out / "experimental_views.json").read_text())["openml_1"]
    assert manifest["files"]["openml_1.csv"]["rows"] == 1500
    assert (tmp_path / "views" / "flat" / "openml_1.csv").exists()
    ready = json.loads((out / "readiness.json").read_text())["ready_groups"]
    assert ready["C1"] == ["openml_1"] and ready["C2a"] == []


def test_a_zenodo_record_gets_its_own_view_name_and_snapshot(tmp_path):
    raw = tmp_path / "raw"
    (raw / "77" / "raw").mkdir(parents=True)
    _table().to_parquet(raw / "77" / "raw" / "dataset.pq")
    record = {"id": "zenodo:77", "partition": "reserve", "protected_reserve": True, "sha256": "s"}
    (tmp_path / "g.json").write_text(json.dumps({"groups": [record]}))
    ov.build(tmp_path / "g.json", raw, tmp_path / "views", tmp_path / "out")
    manifest = json.loads((tmp_path / "out" / "experimental_views.json").read_text())
    assert list(manifest) == ["zenodo_77"]
    assert manifest["zenodo_77"]["source_snapshot"] == "zenodo/77"
    assert (tmp_path / "views" / "flat" / "zenodo_77.csv").exists()
