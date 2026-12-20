"""The view builder keeps key columns only, measures orphans and registers coverage, not reserve."""

import json
import zipfile

from tools import gtfs_views as gv


def make(tmp_path):
    raw = tmp_path / "raw" / "m1"
    raw.mkdir(parents=True)
    with zipfile.ZipFile(raw / "feed.zip", "w") as z:
        z.writestr("agency.txt", "agency_id,agency_name\n1,Name\n")
        z.writestr("stops.txt", '"stop_id","stop_name","stop_lat"\ns1,Nom,1.5\ns2,Nom2,2.5\n')
        z.writestr("routes.txt", "route_id,route_type,route_long_name\nr1,3,Long\n")
        z.writestr("trips.txt", "route_id,trip_id,service_id,trip_headsign\nr1,t1,w,H\nrX,t2,w,H\n")
        z.writestr(
            "stop_times.txt",
            "trip_id,stop_id,stop_sequence,arrival_time\nt1,s1,1,08:00\nt1,s9,2,08:05\n",
        )
    sel = tmp_path / "sel.json"
    sel.write_text(json.dumps({"candidates": [{"id": "m1", "provider": "Prov"}]}))
    st = tmp_path / "st.jsonl"
    st.write_text(json.dumps({"id": "m1", "usable": True, "stop_times": 2}) + "\n")
    st.write_text(st.read_text() + json.dumps({"id": "m2", "usable": False}) + "\n")
    return sel, st, tmp_path / "raw"


def test_only_key_columns_are_kept_and_orphans_are_measured(tmp_path):
    sel, st, raw = make(tmp_path)
    summary = gv.build(sel, st, raw, tmp_path / "views", tmp_path / "out")
    assert summary == {"experiment_ready": 1}
    folder = tmp_path / "views" / "gtfs_m1"
    assert (folder / "stops.csv").read_text().splitlines() == ["stop_id", "s1", "s2"]
    assert (folder / "trips.csv").read_text().splitlines()[0] == "trip_id,route_id,service_id"
    manifest = json.loads((tmp_path / "out" / "experimental_views.json").read_text())["gtfs_m1"]
    shares = {r["child"]: r["orphans"] for r in manifest["relations"]}
    assert shares == {"trips.route_id": 1, "stop_times.trip_id": 0, "stop_times.stop_id": 1}
    assert "calendar_dates.csv" not in manifest["files"]


def test_registered_as_relational_coverage_not_reserve(tmp_path):
    sel, st, raw = make(tmp_path)
    gv.build(sel, st, raw, tmp_path / "views", tmp_path / "out")
    fact = json.loads((tmp_path / "out" / "readiness_facts.json").read_text())["facts"]["gtfs_m1"]
    assert fact["protocol_id"] == "P-REL" and fact["protected_reserve"] is False
    assert fact["curator"] == "Prov" and fact["units"] == 2
    ready = json.loads((tmp_path / "out" / "readiness.json").read_text())
    assert ready["ready_groups"] == {"C5": ["gtfs_m1"]}
