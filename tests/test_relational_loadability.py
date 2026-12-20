"""Loadability of a built transit view against the unit floors."""

import json
import zipfile

from tools import gtfs_views as gv
from tools import relational_loadability as rl


def test_a_built_view_loads_and_a_small_one_misses_the_registered_floor(tmp_path):
    raw = tmp_path / "raw" / "m1"
    raw.mkdir(parents=True)
    trips = "".join(f"r1,t{i},w\n" for i in range(40))
    with zipfile.ZipFile(raw / "feed.zip", "w") as z:
        z.writestr("stops.txt", "stop_id\ns1\n")
        z.writestr("routes.txt", "route_id,route_type\nr1,3\n")
        z.writestr("trips.txt", "route_id,trip_id,service_id\n" + trips)
        z.writestr("stop_times.txt", "trip_id,stop_id,stop_sequence\nt1,s1,1\n")
    sel = tmp_path / "sel.json"
    sel.write_text(json.dumps({"candidates": [{"id": "m1", "provider": "P"}]}))
    st = tmp_path / "st.jsonl"
    st.write_text(json.dumps({"id": "m1", "usable": True, "stop_times": 1}) + "\n")
    gv.build(sel, st, tmp_path / "raw", tmp_path / "views", tmp_path / "out")
    result = rl.check(tmp_path / "out", tmp_path / "views")
    assert result["loadable"] == 1 and result["failed"] == []
    group = result["groups"][0]
    assert (group["child"], group["parent"], group["child_rows"]) == ("trips", "routes", 40)
    assert group["registered_floor"] is False and group["small_source_floor"] is False
    assert result["registered_floor"] == 0
