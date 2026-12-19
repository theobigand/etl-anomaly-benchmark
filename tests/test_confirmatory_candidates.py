"""The candidate list composes the three sources and counts clusters under two readings."""

import json

from tools import confirmatory_candidates as cc


def _w(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj))


def _fixture(root):
    reg = root / "dataset_registry_v2"
    _w(reg / "readiness_facts.json", {"facts": {"f1": {"independent_group": "g1", "view": "v1"}}})
    _w(reg / "experimental_views.json", {"v1": {"files": {"a.csv": {"sha256": "aa"}}}})
    _w(
        reg / "corpus_technical_audit.json",
        {
            "groups": {
                "g1": {
                    "cluster_id": "c1",
                    "confirmatory_eligibility": {"eligible_strict_unexposed": True},
                },
                "g2": {
                    "cluster_id": "c2",
                    "confirmatory_eligibility": {"eligible_strict_unexposed": False},
                },
            }
        },
    )
    _w(
        root / "coverage/corpus_disposition_2026-12-06.json",
        {
            "dispositions": {
                "g1": "reserved_holdout",
                "g2": "reserved_holdout",
                "g3": "pilot_evidence",
            }
        },
    )
    oreg = root / "confirmatory_registry_2026-12-19"
    reading = [
        {"did": "1", "origin_class": "kaggle_mirror", "leaves_reserve": False},
        {"did": "2", "origin_class": "kaggle_mirror", "leaves_reserve": False},
        {"did": "3", "origin_class": "known_benchmark_collection", "leaves_reserve": True},
        {"did": "4", "origin_class": "world_bank_ibrd", "leaves_reserve": False},
        {"did": "5", "origin_class": "world_bank_ibrd", "leaves_reserve": False},
    ]
    _w(oreg / "origin_reading.json", {"rows": reading})
    _w(
        oreg / "dispositions.json",
        {
            "rows": [
                {"did": r["did"], "disposition": "protected_reserve_floor_met"} for r in reading
            ]
        },
    )
    _w(
        oreg / "experimental_views.json",
        {f"openml_{r['did']}": {"files": {"x.csv": {"sha256": r["did"]}}} for r in reading},
    )
    for name, rows in (
        ("z1", [("10", "independent_record"), ("11", "course_scraping_project")]),
        ("z2", [("12", "course_scraping_project"), ("13", "authors_withheld")]),
    ):
        d = root / name
        _w(
            d / "origin_reading.json",
            {
                "rows": [
                    {"did": i, "origin_class": c, "leaves_reserve": c == "authors_withheld"}
                    for i, c in rows
                ]
            },
        )
    z = root / "z2" / "views_registry"
    ids = ["10", "11", "12", "13"]
    _w(
        z / "readiness_facts.json",
        {"facts": {f"k{i}": {"view": f"zenodo_{i}", "units": 5000} for i in ids}},
    )
    _w(
        z / "experimental_views.json",
        {f"zenodo_{i}": {"files": {"z.csv": {"sha256": i}}} for i in ids},
    )


def test_the_list_counts_clusters_under_both_readings_and_drops_what_left_the_reserve(
    tmp_path, monkeypatch
):
    _fixture(tmp_path)
    monkeypatch.setattr(cc, "EV", tmp_path)
    monkeypatch.setattr(cc.pe, "meets_floor", lambda protocol, units: units >= 1000)
    names = ["z1", "z2"]
    records = cc.earlier() + cc.openml() + cc.zenodo([tmp_path / n for n in names])
    by = {s: [r for r in records if r["source"] == s] for s in ("earlier", "openml", "zenodo")}
    assert [r["group"] for r in by["earlier"]] == [
        "g1"
    ]  # g2 is not strictly eligible, g3 is not reserved
    assert {r["group"] for r in by["openml"]} == {
        "openml_1",
        "openml_2",
        "openml_4",
        "openml_5",
    }  # 3 left
    assert {r["group"] for r in by["zenodo"]} == {"zenodo_10", "zenodo_11", "zenodo_12"}  # 13 left
    openml = {r["group"]: r for r in by["openml"]}
    assert (
        openml["openml_1"]["cluster_cautious"]
        == openml["openml_2"]["cluster_cautious"]
        == "block:kaggle"
    )
    assert openml["openml_1"]["cluster_best"] != openml["openml_2"]["cluster_best"]
    assert openml["openml_4"]["cluster_best"] == openml["openml_5"]["cluster_best"] == "world_bank"
    zen = {r["group"]: r for r in by["zenodo"]}
    assert (
        zen["zenodo_11"]["cluster_cautious"]
        == zen["zenodo_12"]["cluster_cautious"]
        == "block:course"
    )
    assert zen["zenodo_10"]["view_sha256"] == {"zenodo_10": {"z.csv": "10"}}


def test_the_list_is_marked_not_frozen(monkeypatch):
    monkeypatch.setattr(cc, "earlier", lambda: [])
    monkeypatch.setattr(cc, "openml", lambda: [])
    monkeypatch.setattr(cc, "zenodo", lambda dirs: [])
    result = cc.build()
    assert result["frozen"] is False and result["summary"]["records"] == 0
