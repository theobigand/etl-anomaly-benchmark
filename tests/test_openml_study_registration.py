"""The population rule of the exploratory study on newly acquired tables (no network)."""

from __future__ import annotations

import json

from tools import openml_study_registration as reg


def _setup(tmp_path):
    registry = tmp_path / "registry"
    registry.mkdir()
    facts = {}
    datasets = []
    groups = []
    for did, units, reserve in (("1", 50_000, False), ("2", 500, False), ("3", 50_000, True)):
        fid = f"openml:{did}:table"
        facts[fid] = {
            "independent_group": f"openml_{did}",
            "protocol_id": "P-TAB",
            "units": units,
            "protected_reserve": reserve,
        }
        datasets.append({"id": fid, "stratum": "C1"})
        groups.append({"id": f"openml:{did}", "curator": "unstated" if did == "1" else "host.org"})
    (registry / "readiness_facts.json").write_text(json.dumps({"facts": facts}))
    (registry / "readiness.json").write_text(json.dumps({"datasets": datasets}))
    (tmp_path / "g.json").write_text(json.dumps({"groups": groups}))
    spec = {
        "owner_seed": 7,
        "arms": [
            {"protocol": "P-TAB", "operator": "registered"},
            {"protocol": "P-TS", "operator": "x"},
        ],
    }
    (tmp_path / "spec.json").write_text(json.dumps(spec))
    return registry


def test_panel_keeps_only_unprotected_tables_that_meet_the_floor(tmp_path):
    registry = _setup(tmp_path)
    out = tmp_path / "out"
    result = reg.register(registry, tmp_path / "g.json", "study-x", out, tmp_path / "spec.json")
    assert result == {"panel": 1, "reserved": 1, "runs": 9}
    panel = json.loads((out / "panel.json").read_text())
    assert panel["groups"] == ["openml_1"]
    ledger = json.loads((out / "exposure_ledger.json").read_text())
    assert (
        ledger["exposed_groups"] == ["openml_1"] and ledger["panel_sha256"] == panel["panel_sha256"]
    )
    spec = json.loads((out / "study_spec.json").read_text())
    assert [a["protocol"] for a in spec["arms"]] == ["P-TAB"]
    holdout = json.loads((out / "reserved_holdout.json").read_text())
    assert holdout["clusters"] == ["openml_3"]
    best = json.loads((out / "group_cluster_mapping.json").read_text())["curators"]
    worst = json.loads((out / "group_cluster_mapping_worst_case.json").read_text())["curators"]
    assert best == {"openml_1": "unstated:openml_1"} and worst == {"openml_1": "unstated"}
