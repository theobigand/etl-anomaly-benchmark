"""Every selected feed gets exactly one disposition, in order of cause."""

import json

from tools import gtfs_dispositions as gd


def test_view_name_matches_the_registry_naming():
    assert gd.view_name("mdb-1085") == "gtfs_mdb_1085"
    assert gd.view_name("jbda-Kochi.City_Bus") == "gtfs_jbda_kochi_city_bus"


def test_dispositions_follow_the_order_of_cause(tmp_path):
    d, r = tmp_path / gd.DISCOVERY, tmp_path / gd.REGISTRY
    d.mkdir(parents=True), r.mkdir(parents=True)
    ids = ["a", "b", "c", "d", "e", "f"]
    (d / "selection.json").write_text(json.dumps({"candidates": [{"id": i} for i in ids]}))
    fetch = [{"id": "a", "ok": False, "reason": "HTTP 403"}] + [
        {"id": i, "ok": True} for i in ids[1:5]
    ]
    (d / "fetch_log.jsonl").write_text("\n".join(map(json.dumps, fetch)))
    structure = [
        {"id": "b", "usable": False, "reason": "below floor"},
        {"id": "c", "usable": True},
        {"id": "d", "usable": True},
        {"id": "e", "usable": True},
    ]
    (d / "structure.jsonl").write_text("\n".join(map(json.dumps, structure)))
    groups = [
        {"view": "gtfs_c", "registered_floor": True, "small_source_floor": True},
        {"view": "gtfs_d", "registered_floor": False, "small_source_floor": True},
    ]
    (r / "loadability.json").write_text(json.dumps({"groups": groups}))
    out = gd.build(tmp_path)
    got = {x["id"]: x["disposition"] for x in out["rows"]}
    assert got == {
        "a": "not_downloaded",
        "b": "not_usable",
        "c": "relational_registered_floor_met",
        "d": "relational_small_source_only",
        "e": "not_usable",
        "f": "not_downloaded",
    }
    assert out["candidates"] == 6 and sum(out["counts"].values()) == 6
