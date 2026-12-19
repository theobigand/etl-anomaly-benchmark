"""The structural rule on small synthetic archives and the resumable fetch log."""

import json
import zipfile

from tools import gtfs_fetch as gf


def feed(path, trips=1000, stop_times=10_000, drop=None, orphan=0):
    tables = {
        "agency.txt": "agency_id,agency_name\n1,A\n",
        "stops.txt": "stop_id,stop_name\ns1,x\n",
        "routes.txt": "route_id\nr1\n",
        "trips.txt": "route_id,trip_id\n" + "".join(f"r1,t{i}\n" for i in range(trips)),
        "stop_times.txt": "trip_id,stop_id\n"
        + "".join(f"t{i % trips},s1\n" for i in range(stop_times - orphan))
        + "".join("ghost,s1\n" for _ in range(orphan)),
    }
    with zipfile.ZipFile(path, "w") as z:
        for name, text in tables.items():
            if name != drop:
                z.writestr("gtfs/" + name, text)
    return path


def test_a_feed_at_the_floor_is_usable_and_orphans_are_measured(tmp_path):
    out = gf.check_feed(feed(tmp_path / "a.zip", orphan=100))
    assert out["usable"] is True and out["trips"] == 1000 and out["stop_times"] == 10_000
    assert out["stop_times_without_trip"] == 0.01 and out["trips_without_route"] == 0.0


def test_a_quoted_header_is_read_as_columns(tmp_path):
    path = feed(tmp_path / "q.zip", drop="stops.txt")
    with zipfile.ZipFile(path, "a") as z:
        z.writestr("gtfs/stops.txt", '"stop_id","stop_name"\ns1,x\n')
    assert gf.check_feed(path)["usable"] is True


def test_each_structural_failure_has_its_reason(tmp_path):
    assert gf.check_feed(feed(tmp_path / "b.zip", trips=999))["reason"].startswith("below")
    assert gf.check_feed(feed(tmp_path / "c.zip", drop="stops.txt"))["reason"] == (
        "missing tables: stops"
    )
    bad = tmp_path / "d.zip"
    bad.write_bytes(b"not a zip")
    assert gf.check_feed(bad)["reason"] == "not a zip archive"
    with zipfile.ZipFile(tmp_path / "e.zip", "w") as z:
        for name in ("agency", "stops", "routes", "trips", "stop_times"):
            z.writestr(f"{name}.txt", "a,b\n")
    assert gf.check_feed(tmp_path / "e.zip")["reason"] == "stops lacks columns: stop_id"


def test_fetch_logs_failures_and_never_refetches(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(gf, "download", lambda url: calls.append(url) or (None, "URLError: no"))
    monkeypatch.setattr(gf.time, "sleep", lambda s: None)
    sel = tmp_path / "s.json"
    sel.write_text(
        json.dumps({"candidates": [{"id": "x", "provider": "P", "urls.direct_download": "u"}]})
    )
    log = tmp_path / "log.jsonl"
    gf.fetch(sel, tmp_path / "root", log)
    gf.fetch(sel, tmp_path / "root", log)
    assert len(calls) == 1
    row = json.loads(log.read_text())
    assert row["ok"] is False and row["reason"] == "URLError: no"
    assert not (tmp_path / "root" / "x").exists()


def test_check_writes_one_line_per_stored_feed(tmp_path):
    feed(tmp_path / "root" / "m1" / "feed.zip") if (tmp_path / "root" / "m1").mkdir(
        parents=True
    ) is None else None
    gf.check(tmp_path / "root", tmp_path / "o.jsonl")
    rows = [json.loads(x) for x in (tmp_path / "o.jsonl").read_text().splitlines()]
    assert rows == [
        {"id": "m1", "stop_times": 10_000, "stop_times_without_trip": 0.0,
         "trips": 1000, "trips_without_route": 0.0, "usable": True}
    ]  # fmt: skip
