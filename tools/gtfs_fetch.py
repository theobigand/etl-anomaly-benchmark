"""Fetch the selected transit feeds and check their relational structure (no labels, no detectors).

Rules fixed before any feed was downloaded. Each candidate of ``selection.json`` is downloaded once
from its catalogue address (at most 150 MB, 90 s) and stored under ``<root>/<id>/feed.zip`` with its
address, SHA-256, size and time in ``fetch_log.jsonl`` (append-only; a stored feed is never fetched
again; a failed download is logged with its reason and is not retried here). The structural check
opens the archive and reads only counts: a feed is structurally usable when it holds the tables
agency, stops, routes, trips and stop_times with the key columns route_id, trip_id and stop_id,
at least 1,000 trips and at least 10,000 stop times (the floor of the relational protocol's
child units). The share of stop times whose trip is absent from trips and of trips whose route is
absent from routes is recorded as a descriptive property of the feed, not as a result.

    python -m tools.gtfs_fetch fetch --selection <selection.json> --root <dir> \\
        --log <fetch_log.jsonl>
    python -m tools.gtfs_fetch check --root <dir> --out <structure.jsonl>
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import time
import urllib.error
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path

MAX_BYTES, TIMEOUT = 150 * 2**20, 90
MIN_TRIPS, MIN_STOP_TIMES = 1_000, 10_000
REQUIRED = {
    "agency": (),
    "stops": ("stop_id",),
    "routes": ("route_id",),
    "trips": ("route_id", "trip_id"),
    "stop_times": ("trip_id", "stop_id"),
}
AGENT = "etl-benchmark-acquisition/1.0 (public research)"


def download(url: str) -> tuple[bytes | None, str]:
    """(bytes, "") or (None, reason)."""
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})  # noqa: S310
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:  # noqa: S310
            data = response.read(MAX_BYTES + 1)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        return None, f"{type(exc).__name__}: {exc}"[:200]
    if len(data) > MAX_BYTES:
        return None, "larger than the 150 MB limit"
    return data, ""


def fetch(selection: Path, root: Path, log: Path) -> None:
    done = set()
    if log.exists():
        done = {json.loads(line)["id"] for line in log.read_text().splitlines() if line}
    for cand in json.loads(selection.read_text())["candidates"]:
        if cand["id"] in done:
            continue
        data, reason = download(cand["urls.direct_download"])
        entry = {
            "id": cand["id"], "provider": cand["provider"], "address": cand["urls.direct_download"],
            "time": datetime.now(UTC).isoformat(timespec="seconds"), "ok": data is not None,
            "reason": reason,
        }  # fmt: skip
        if data is not None:
            target = root / cand["id"]
            target.mkdir(parents=True, exist_ok=True)
            (target / "feed.zip").write_bytes(data)
            entry |= {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        with log.open("a") as handle:
            handle.write(json.dumps(entry) + "\n")
        time.sleep(1)


def _table(archive: zipfile.ZipFile, name: str) -> str | None:
    for member in archive.namelist():
        if member.rsplit("/", 1)[-1] == f"{name}.txt":
            return member
    return None


def _column(archive: zipfile.ZipFile, member: str, column: str):
    with archive.open(member) as raw:
        reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", errors="replace"))
        for row in reader:
            yield row.get(column, "")


def check_feed(path: Path) -> dict:
    out: dict = {"usable": False}
    try:
        archive = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        return out | {"reason": "not a zip archive"}
    with archive:
        members = {name: _table(archive, name) for name in REQUIRED}
        missing = [n for n, m in members.items() if m is None]
        if missing:
            return out | {"reason": f"missing tables: {', '.join(missing)}"}
        for name, columns in REQUIRED.items():
            with archive.open(members[name]) as raw:
                text = io.TextIOWrapper(raw, encoding="utf-8-sig", errors="replace")
                header = next(csv.reader(text), [])
            absent = [c for c in columns if c not in [h.strip() for h in header]]
            if absent:
                return out | {"reason": f"{name} lacks columns: {', '.join(absent)}"}
        trips = set(_column(archive, members["trips"], "trip_id"))
        routes = set(_column(archive, members["routes"], "route_id"))
        n_trips = n_times = no_route = no_trip = 0
        for route in _column(archive, members["trips"], "route_id"):
            n_trips += 1
            no_route += route not in routes
        for trip in _column(archive, members["stop_times"], "trip_id"):
            n_times += 1
            no_trip += trip not in trips
        out |= {
            "trips": n_trips,
            "stop_times": n_times,
            "stop_times_without_trip": no_trip / max(1, n_times),
            "trips_without_route": no_route / max(1, n_trips),
        }
        out["usable"] = out["trips"] >= MIN_TRIPS and out["stop_times"] >= MIN_STOP_TIMES
        if not out["usable"]:
            out["reason"] = "below the trips or stop-time floor"
    return out


def check(root: Path, out: Path) -> None:
    lines = [
        json.dumps({"id": feed.parent.name, **check_feed(feed)}, sort_keys=True)
        for feed in sorted(root.glob("*/feed.zip"))
    ]
    out.write_text("".join(line + "\n" for line in lines))


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--selection", type=Path, required=True)
    f.add_argument("--root", type=Path, required=True)
    f.add_argument("--log", type=Path, required=True)
    c = sub.add_parser("check")
    c.add_argument("--root", type=Path, required=True)
    c.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "fetch":
        fetch(args.selection, args.root, args.log)
    else:
        check(args.root, args.out)


if __name__ == "__main__":
    main()
