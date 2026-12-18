"""Fetch bookkeeping and the structural rule of the candidate acquisition (no network)."""

from __future__ import annotations

import json

import pandas as pd

from tools import openml_fetch as of


def _selection(path, names):
    path.write_text(
        json.dumps(
            {
                "reserve_candidates": [
                    {"did": str(i), "name": n, "licence": "CC0"} for i, n in enumerate(names)
                ]
            }
        )
    )


def test_fetch_stores_a_file_once_and_logs_its_hash(tmp_path, monkeypatch):
    frame = pd.DataFrame({"a": range(5)})
    calls = []

    def fake(url):
        calls.append(url)
        if url.endswith("/0"):
            return json.dumps(
                {"data_set_description": {"parquet_url": "https://x/d.pq", "md5_checksum": "m"}}
            ).encode()
        path = tmp_path / "src.pq"
        frame.to_parquet(path)
        return path.read_bytes()

    monkeypatch.setattr(of, "_open", fake)
    _selection(tmp_path / "sel.json", ["one"])
    assert of.fetch(tmp_path / "sel.json", tmp_path / "root", "reserve") == {"stored": 1}
    assert of.fetch(tmp_path / "sel.json", tmp_path / "root", "reserve") == {}
    assert len(calls) == 2
    record = json.loads((tmp_path / "root" / "fetch_log.jsonl").read_text().splitlines()[0])
    assert record["status"] == "stored" and len(record["sha256"]) == 64
    assert (tmp_path / "root" / "0" / "raw" / "dataset.pq").exists()


def test_a_failed_fetch_is_logged_not_fatal(tmp_path, monkeypatch):
    def fake(url):
        raise RuntimeError("still rate limited")

    monkeypatch.setattr(of, "_open", fake)
    _selection(tmp_path / "sel.json", ["one"])
    assert of.fetch(tmp_path / "sel.json", tmp_path / "root", "reserve") == {"failed": 1}


def test_structural_rule_needs_rows_and_varying_columns(tmp_path):
    root = tmp_path / "root"
    big = pd.DataFrame({f"c{i}": range(1200) for i in range(5)})
    small = pd.DataFrame({f"c{i}": range(10) for i in range(5)})
    constant = pd.DataFrame({"a": range(1200), "b": 1, "c": 2, "d": 3, "e": 4})
    log = []
    for did, frame in enumerate((big, small, constant)):
        (root / str(did) / "raw").mkdir(parents=True)
        frame.to_parquet(root / str(did) / "raw" / "dataset.pq")
        log.append({"did": str(did), "name": f"n{did}", "status": "stored", "sha256": "h"})
    (root / "fetch_log.jsonl").write_text("\n".join(json.dumps(r) for r in log) + "\n")
    assert of.check(root, tmp_path / "out.jsonl") == {"usable": 1, "not_usable": 2}
    rows = [json.loads(x) for x in (tmp_path / "out.jsonl").read_text().splitlines()]
    assert [r["usable"] for r in rows] == [True, False, False]


def test_register_keeps_only_usable_candidates_and_flags_the_reserve(tmp_path):
    sel = {
        "reserve_candidates": [
            {"did": "1", "name": "a", "licence": "CC0", "origin_url": "https://example.org/x"},
            {"did": "2", "name": "b", "licence": "CC0", "origin_url": None},
        ],
        "exploratory_candidates": [
            {"did": "3", "name": "c", "licence": "Public", "origin_url": None}
        ],
    }
    (tmp_path / "sel.json").write_text(json.dumps(sel))
    rows = [
        {"did": "1", "name": "a", "usable": True, "rows": 2000, "columns": 6, "sha256": "x"},
        {"did": "2", "name": "b", "usable": False},
        {"did": "3", "name": "c", "usable": True, "rows": 1500, "columns": 5, "sha256": "y"},
    ]
    (tmp_path / "st.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    out = tmp_path / "groups.json"
    assert of.register(tmp_path / "sel.json", tmp_path / "st.jsonl", out) == {
        "registered": 2,
        "protected_reserve": 1,
        "flagged_for_known_collection": 0,
    }
    groups = {g["id"]: g for g in json.loads(out.read_text())["groups"]}
    assert (
        groups["openml:1"]["curator"] == "example.org" and groups["openml:1"]["protected_reserve"]
    )
    assert (
        groups["openml:3"]["curator"] == "unstated" and not groups["openml:3"]["protected_reserve"]
    )


def test_a_candidate_naming_a_known_collection_leaves_the_protected_reserve(tmp_path):
    cache = tmp_path / "cache"
    cache.mkdir()
    for did, text in (("1", "Data from the UCI repository"), ("2", "Scraped from a city portal")):
        (cache / f"data_{did}.json").write_text(
            json.dumps({"data_set_description": {"description": text, "tag": []}})
        )
    sel = {
        "reserve_candidates": [
            {"did": "1", "name": "a", "licence": "CC0", "origin_url": None},
            {"did": "2", "name": "b", "licence": "CC0", "origin_url": None},
        ],
        "exploratory_candidates": [],
    }
    (tmp_path / "sel.json").write_text(json.dumps(sel))
    rows = [
        {"did": d, "name": n, "usable": True, "rows": 2000, "columns": 6, "sha256": "x"}
        for d, n in (("1", "a"), ("2", "b"))
    ]
    (tmp_path / "st.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    out = tmp_path / "g.json"
    result = of.register(tmp_path / "sel.json", tmp_path / "st.jsonl", out, cache)
    assert result == {"registered": 2, "protected_reserve": 1, "flagged_for_known_collection": 1}
    groups = {g["id"]: g for g in json.loads(out.read_text())["groups"]}
    assert (
        groups["openml:1"]["protected_reserve"] is False and groups["openml:1"]["provenance_flag"]
    )
    assert groups["openml:2"]["protected_reserve"] is True
