"""Every selected table gets exactly one disposition (no network)."""

from __future__ import annotations

import json

from tools import openml_disposition as od


def _write_lines(path, rows):
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n")


def test_each_selected_table_gets_one_disposition(tmp_path):
    acq, reg = tmp_path / "acq", tmp_path / "reg"
    acq.mkdir()
    reg.mkdir()
    ids = {"1": "reserve", "2": "reserve", "3": "reserve", "4": "exploratory", "5": "exploratory"}
    selection = {
        "reserve_candidates": [{"did": d} for d, p in ids.items() if p == "reserve"],
        "exploratory_candidates": [{"did": d} for d, p in ids.items() if p == "exploratory"],
    }
    (acq / "selection.json").write_text(json.dumps(selection))
    _write_lines(
        acq / "fetch_log.jsonl",
        [{"did": d, "name": f"t{d}", "status": "stored"} for d in ids if d != "5"]
        + [{"did": "5", "name": "t5", "status": "missing"}],
    )
    _write_lines(
        acq / "structure.jsonl",
        [{"did": d, "usable": d != "3", "reason": "bad"} for d in ids if d != "5"],
    )
    groups = [{"id": f"openml:{d}"} for d in ("1", "2", "4")]
    (acq / "registered_groups.json").write_text(json.dumps({"groups": groups}))
    facts = {
        f"openml:{d}:table": {
            "independent_group": f"openml_{d}",
            "units": units,
            "protected_reserve": reserve,
        }
        for d, units, reserve in (("1", 50_000, True), ("2", 500, True), ("4", 50_000, False))
    }
    (reg / "readiness_facts.json").write_text(json.dumps({"facts": facts}))
    panel = tmp_path / "panel.json"
    panel.write_text(json.dumps({"groups": ["openml_4"]}))
    result = od.dispositions(acq, reg, panel, "study-x")
    got = {r["did"]: r["disposition"] for r in result["rows"]}
    assert got == {
        "1": "protected_reserve_floor_met",
        "2": "protected_reserve_below_floor",
        "3": "excluded_structure",
        "4": "exploratory_evaluation",
        "5": "not_stored",
    }
    assert sum(result["counts"].values()) == len(ids)
