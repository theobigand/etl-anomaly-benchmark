"""Declared keys, their verification and the provisional relational load unit (synthetic)."""

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import relational_faults as rf  # noqa: E402
import relational_units as ru  # noqa: E402


def _relation(child, parent, checked, orphans):
    return {"child": child, "parent": parent, "checked": checked, "orphans": orphans}


MANIFEST = {
    "v": {
        "files": {},
        "relations": [
            _relation("orders.cid", "customers.cid", 1200, 0),
            _relation("orders.note where a=1", "customers.cid", 3, 0),
            _relation("pas2.OTHER_ID", "cm.id", 5, 1),
        ],
    },
    "w": {"files": {}},
    "fec_federal_campaign_finance_2024": {
        "relations": [
            _relation("pas2.OTHER_ID", "cm.CMTE_ID", 9, 4),
            _relation("cm.a", "cn.a", 1, 0),
        ]
    },
}


def test_only_plain_table_column_references_become_keys_and_the_rest_are_listed():
    keys = ru.declared_keys(MANIFEST)
    assert sorted(keys) == ["fec_federal_campaign_finance_2024", "v"]
    (fk, recorded), *others = keys["v"]
    assert [k.child for k, _ in others] == ["pas2"]
    assert (fk.child, fk.columns, fk.parent, fk.parent_columns) == (
        "orders", ("cid",), "customers", ("cid",),
    )  # fmt: skip
    assert recorded["checked"] == 1200
    assert [k.child for k, _ in keys["fec_federal_campaign_finance_2024"]] == ["cm"]  # OTHER_ID out


def _tables(n=1200):
    customers = pd.DataFrame({"cid": [str(i) for i in range(50)]})
    orders = pd.DataFrame({"oid": range(n), "cid": [str(i % 50) for i in range(n)]})
    return {"customers": customers, "orders": orders}


FK = rf.ForeignKey("orders", ("cid",), "customers", ("cid",))


def test_verify_compares_recorded_and_recomputed_counts():
    tables = _tables()
    ok = ru.verify([(FK, _relation("orders.cid", "customers.cid", 1200, 0))], tables)
    assert ok == [
        {
            "key": "orders.cid -> customers.cid",
            "recorded": {"checked": 1200, "orphans": 0},
            "found": {"checked": 1200, "orphans": 0},
            "match": True,
        }
    ]
    tables["orders"].loc[0, "cid"] = "zzz"
    bad = ru.verify([(FK, _relation("orders.cid", "customers.cid", 1200, 0))], tables)
    assert not bad[0]["match"] and bad[0]["found"]["orphans"] == 1


def test_tables_are_read_as_text_and_only_an_empty_field_is_missing(tmp_path):
    folder = tmp_path / "v"
    folder.mkdir()
    (folder / "t.csv").write_text("a,b\n007,NA\n,x\n")
    table = ru.read_tables(tmp_path, "v", {"t"})["t"]
    assert table["a"].tolist()[0] == "007" and pd.isna(table["a"].iloc[1])
    assert table["b"].tolist() == ["NA", "x"]  # Namibia is not a missing value


def test_a_load_with_broken_references_alerts_and_the_rule_is_deterministic():
    tables = _tables(2400)
    high = ru.relational_cells(tables, FK, 2, 5)
    assert high["recall"] == 1.0 and high["false_alert_rate"] == 0.0
    assert high == ru.relational_cells(tables, FK, 2, 5)


def test_natural_orphans_raise_the_threshold_and_are_never_counted_as_faults():
    tables = _tables(2400)
    tables["orders"].loc[::7, "cid"] = "gone"  # a steady natural orphan share
    low = ru.relational_cells(tables, FK, 0, 1)
    assert low["threshold"] > 0.1  # the clean validation loads already carry orphans
    assert 0.0 <= low["recall"] <= 1.0
    high = ru.relational_cells(tables, FK, 2, 1)
    assert high["recall"] > low["recall"] or high["recall"] == 1.0


def test_main_verifies_every_declared_view_and_names_what_it_did_not_model(tmp_path, capsys):
    views = tmp_path / "views"
    (views / "v").mkdir(parents=True)
    tables = _tables()
    for name, frame in tables.items():
        frame.to_csv(views / "v" / f"{name}.csv", index=False)
    manifest = tmp_path / "m.json"
    wrong = {"relations": [_relation("orders.cid", "customers.cid", 1200, 5)]}
    good = {"relations": MANIFEST["v"]["relations"][:2]}
    manifest.write_text(json.dumps({"v": good, "y": wrong, "x": wrong}))
    (views / "y").mkdir()
    for name, frame in tables.items():
        frame.to_csv(views / "y" / f"{name}.csv", index=False)
    out = tmp_path / "r.json"
    assert ru.main(["--manifest", str(manifest), "--views", str(views), "--output", str(out)]) == 0
    report = json.loads(out.read_text())
    assert report["v"]["status"] == "ok" and report["y"]["status"] == "mismatch"
    assert report["x"] == {"status": "tables not built locally"}
    assert "v:orders.note where a=1" in report["_unmodelled"]


def test_loads_are_consecutive_child_rows_with_the_registered_split_and_fault_share():
    out = ru.relational_cells(_tables(2400), FK, 2, 5)  # 40 loads of 60 rows
    assert out["loads"]["validation"] == 8 and out["loads"]["test"] == 16
    assert len(out["loads"]["faulty"]) == 5 and out["loads"]["faulty"] == sorted(
        out["loads"]["faulty"]
    )
    assert set(out["loads"]["faulty"]) <= set(range(16))
    assert out["loads"]["faulty"] != ru.relational_cells(_tables(2400), FK, 2, 6)["loads"]["faulty"]
    assert out["loads"]["faulty"] != ru.relational_cells(_tables(2400), FK, 1, 5)["loads"]["faulty"]
    small = ru.relational_cells(_tables(600), FK, 2, 1)  # 15 rows would fall below the 24-row floor
    assert small["loads"]["validation"] + small["loads"]["test"] == 25 - 10


def test_the_threshold_is_the_95th_percentile_of_the_validation_loads_only():
    tables = _tables(2400)
    tables["orders"].loc[range(960, 1440, 10), "cid"] = "gone"  # one orphan in ten, validation only
    out = ru.relational_cells(tables, FK, 0, 1)
    assert out["threshold"] == pytest.approx(0.1)
    assert out["false_alert_rate"] == 0.0  # clean test loads carry no orphan, none alerts


def test_the_parser_defaults_and_printed_report_format(capsys):
    args = ru.build_parser().parse_args([])
    assert (args.manifest, args.views, args.output) == (
        ru.MANIFEST,
        ru.ROOT / "data/experimental",
        None,
    )
    assert ru.build_parser().description == ru.__doc__


def test_the_report_is_sorted_indented_json_printed_or_written(tmp_path, capsys):
    manifest = tmp_path / "m.json"
    manifest.write_text(json.dumps({"b": {}, "a": {"relations": []}}))
    argv = ["--manifest", str(manifest), "--views", str(tmp_path)]
    assert ru.main(argv) == 0
    printed = capsys.readouterr().out
    assert (
        printed
        == '{\n "_unmodelled": {\n  "fec_federal_campaign_finance_2024:pas2.OTHER_ID": '
        + json.dumps(ru.UNMODELLED[("fec_federal_campaign_finance_2024", "pas2.OTHER_ID")])
        + "\n }\n}\n"
    )
    out = tmp_path / "o.json"
    ru.main([*argv, "--output", str(out)])
    assert out.read_text() == printed and capsys.readouterr().out == ""


def test_keys_of_a_view_are_reported_under_keys(tmp_path):
    views = tmp_path / "views"
    (views / "v").mkdir(parents=True)
    for name, frame in _tables().items():
        frame.to_csv(views / "v" / f"{name}.csv", index=False)
    manifest = tmp_path / "m.json"
    relation = _relation("orders.cid", "customers.cid", 1200, 0)
    manifest.write_text(json.dumps({"v": {"relations": [relation]}}))
    out = tmp_path / "r.json"
    ru.main(["--manifest", str(manifest), "--views", str(views), "--output", str(out)])
    assert json.loads(out.read_text())["v"]["keys"][0]["match"] is True
    assert ru.read_tables(views, "v", {"orders", "customers"}).keys() == {"orders", "customers"}


def test_a_relation_with_a_conditional_column_is_listed_even_when_the_view_has_plain_ones():
    manifest = {"v": {"relations": [_relation("a.x where y=1", "b.x", 1, 0)]}}
    assert ru.declared_keys(manifest) == {}


def test_subfolder_qualified_keys_and_supplement_relations_verify(tmp_path):
    views = tmp_path / "views"
    site = views / "multi" / "alpha"
    site.mkdir(parents=True)
    pd.DataFrame({"post_id": ["1", "2"]}).to_csv(site / "Posts.csv", index=False)
    pd.DataFrame({"post_id": ["1", "9", ""]}).to_csv(site / "Votes.csv", index=False)
    supplement = {
        "multi": [
            {
                "child": "alpha/Votes.post_id",
                "parent": "alpha/Posts.post_id",
                "checked": 2,
                "orphans": 1,
                "share": 0.5,
            }
        ]
    }
    manifest = {"multi": {"files": {"alpha/Posts.csv": {}, "alpha/Votes.csv": {}}}}
    keys = ru.declared_keys(manifest, supplement=supplement)
    assert list(keys) == ["multi"]
    fk, rec = keys["multi"][0]
    assert (fk.child, fk.parent) == ("alpha/Votes", "alpha/Posts")
    tables = ru.read_tables(views, "multi", {"alpha/Votes", "alpha/Posts"})
    checks = ru.verify([(fk, rec)], tables)
    assert checks[0]["match"] is True and checks[0]["found"] == {"checked": 2, "orphans": 1}


def test_compute_relations_reads_existing_tables_and_handles_sampling_relations(tmp_path):
    views = tmp_path / "views"
    folder = views / "zen_pbdb_relational"
    folder.mkdir(parents=True)
    pd.DataFrame({"taxon_no": ["10", "20"], "parent_no": ["", "10"]}).to_csv(
        folder / "taxa.csv", index=False
    )
    pd.DataFrame({"accepted_no": ["10", "99", ""]}).to_csv(folder / "occurrences.csv", index=False)
    manifest = {
        "zen_pbdb_relational": {
            "files": {"occurrences.csv": {}, "taxa.csv": {}},
            "sampling": {"relations": [["occurrences", "accepted_no", "taxa", "taxon_no"]]},
        },
        "string_sampling_view": {"files": {}, "sampling": "full_snapshot"},
    }
    sup = ru.build_supplement(views, manifest)
    assert "string_sampling_view" not in sup
    assert sup["zen_pbdb_relational"] == [
        {
            "child": "occurrences.accepted_no",
            "parent": "taxa.taxon_no",
            "checked": 2,
            "orphans": 1,
            "share": 0.5,
        }
    ]


def test_build_supplement_covers_wave1_views_stackexchange_and_cli_flags(tmp_path):
    views = tmp_path / "views"
    # ocds_georgia (zero asserted -> share 0.0) & ocds_zambia
    for name in ("ocds_georgia", "ocds_zambia"):
        d = views / name
        d.mkdir(parents=True)
        pd.DataFrame({"award_id": ["a1", "a2"]}).to_csv(d / "awards.csv", index=False)
        vals = ["", ""] if name == "ocds_georgia" else ["a1", "missing"]
        pd.DataFrame({"award_id": vals}).to_csv(d / "contracts.csv", index=False)
    # openalex
    oa = views / "openalex"
    oa.mkdir(parents=True)
    pd.DataFrame({"author_id": ["u1"]}).to_csv(oa / "authors.csv", index=False)
    pd.DataFrame({"work_id": ["w1"], "source_id": ["s1"]}).to_csv(oa / "works.csv", index=False)
    pd.DataFrame({"institution_id": ["i1"]}).to_csv(oa / "institutions.csv", index=False)
    pd.DataFrame({"source_id": ["s1"]}).to_csv(oa / "sources.csv", index=False)
    pd.DataFrame({"author_id": ["u1"], "work_id": ["w1"], "institution_id": ["i1"]}).to_csv(
        oa / "authorships.csv", index=False
    )
    # stackexchange with one site subfolder
    st = views / "stackexchange" / "stats"
    st.mkdir(parents=True)
    pd.DataFrame({"post_id": ["p1"]}).to_csv(st / "Posts.csv", index=False)
    pd.DataFrame({"user_id": ["u1"]}).to_csv(st / "Users.csv", index=False)
    pd.DataFrame({"post_id": ["p1"]}).to_csv(st / "Votes.csv", index=False)
    pd.DataFrame({"post_id": ["p1"]}).to_csv(st / "Comments.csv", index=False)
    pd.DataFrame({"user_id": ["u1"]}).to_csv(st / "Badges.csv", index=False)
    pd.DataFrame({"post_id": ["p1"]}).to_csv(st / "PostLinks.csv", index=False)

    manifest = {
        "already_declared": {"relations": [_relation("a.x", "b.x", 1, 0)]},
        "ocds_georgia": {"files": {}},
        "ocds_zambia": {"files": {}},
        "openalex": {"files": {}},
        "stackexchange": {
            "files": {
                "stats/Posts.csv": {},
                "stats/Users.csv": {},
                "stats/Votes.csv": {},
                "stats/Comments.csv": {},
                "stats/Badges.csv": {},
                "stats/PostLinks.csv": {},
                "readme.txt": {},
            }
        },
    }
    sup = ru.build_supplement(views, manifest)
    assert "already_declared" not in sup
    assert sup["ocds_georgia"][0]["share"] == 0.0 and sup["ocds_georgia"][0]["checked"] == 0
    assert sup["ocds_zambia"][0]["orphans"] == 1 and sup["ocds_zambia"][0]["share"] == 0.5
    assert len(sup["openalex"]) == 4
    assert len(sup["stackexchange"]) == 4

    mpath = tmp_path / "manifest.json"
    spath = tmp_path / "sup.json"
    opath = tmp_path / "out.json"
    mpath.write_text(json.dumps(manifest))
    assert (
        ru.main(
            [
                "--manifest",
                str(mpath),
                "--views",
                str(views),
                "--write-supplement",
                str(spath),
                "--output",
                str(opath),
            ]
        )
        == 0
    )
    assert spath.is_file()
    written_text = spath.read_text()
    written = json.loads(written_text)
    assert written_text == json.dumps(written, indent=1, sort_keys=True) + "\n"
    assert set(written) == {"ocds_georgia", "ocds_zambia", "openalex", "stackexchange"}
    assert [r["child"] for r in written["openalex"]] == [
        "authorships.author_id",
        "authorships.work_id",
        "authorships.institution_id",
        "works.source_id",
    ]
    assert [r["child"] for r in written["stackexchange"]] == [
        "stats/Votes.post_id",
        "stats/Comments.post_id",
        "stats/Badges.user_id",
        "stats/PostLinks.post_id",
    ]
    assert (
        ru.main(
            [
                "--manifest",
                str(mpath),
                "--views",
                str(views),
                "--supplement",
                str(spath),
                "--output",
                str(opath),
            ]
        )
        == 0
    )
    report = json.loads(opath.read_text())
    for v in ("ocds_georgia", "ocds_zambia", "openalex", "stackexchange"):
        assert report[v]["status"] == "ok"

    # Missing --supplement file is ignored cleanly
    opath2 = tmp_path / "out2.json"
    assert (
        ru.main(
            [
                "--manifest",
                str(mpath),
                "--views",
                str(views),
                "--supplement",
                str(tmp_path / "absent.json"),
                "--output",
                str(opath2),
            ]
        )
        == 0
    )
    assert "ocds_georgia" not in json.loads(opath2.read_text())

    # build_supplement skips malformed sampling relation (len != 4) and missing CSV files
    bad_sup = ru.build_supplement(
        views,
        {
            "bad_rel": {"sampling": {"relations": [["a", "id", "b"]]}},
            "missing_csv": {"sampling": {"relations": [["no_child", "id", "no_parent", "id"]]}},
        },
    )
    assert bad_sup == {}


def test_main_auto_loads_default_supplement_when_manifest_matches_default(tmp_path, monkeypatch):
    views = tmp_path / "views"
    d = views / "ocds_georgia"
    d.mkdir(parents=True)
    pd.DataFrame({"award_id": ["a1"]}).to_csv(d / "awards.csv", index=False)
    pd.DataFrame({"award_id": ["a1"]}).to_csv(d / "contracts.csv", index=False)
    mpath = tmp_path / "experimental_views.json"
    mpath.write_text(json.dumps({"ocds_georgia": {"files": {}}}))
    spath = tmp_path / "wave1_relational_relations.json"
    spath.write_text(
        json.dumps(
            {
                "ocds_georgia": [
                    {
                        "child": "contracts.award_id",
                        "parent": "awards.award_id",
                        "checked": 1,
                        "orphans": 0,
                        "share": 0.0,
                    }
                ]
            }
        )
    )
    monkeypatch.setattr(ru, "MANIFEST", mpath)
    monkeypatch.setattr(ru, "SUPPLEMENT", spath)
    opath = tmp_path / "out.json"
    assert ru.main(["--views", str(views), "--output", str(opath)]) == 0
    assert json.loads(opath.read_text())["ocds_georgia"]["status"] == "ok"


def test_a_rejected_injection_is_reported_per_faulty_load_and_omitted_otherwise(monkeypatch):
    tables = _tables(2400)
    assert "injection_validation_failed" not in ru.relational_cells(tables, FK, 2, 5)

    class Refused:
        passed, failed = False, ["a check"]

    monkeypatch.setattr(ru.uv, "validate_orphans", lambda *a: Refused())
    out = ru.relational_cells(tables, FK, 2, 5)
    assert out["injection_validation_failed"] == [
        {"load": position, "failed": ["a check"]} for position in out["loads"]["faulty"]
    ]


def test_the_load_floor_is_24_rows_and_at_least_one_load_is_faulty():
    assert ru.relational_cells(_tables(984), FK, 2, 1)["loads"]["test"] == 17  # 41 loads of 24
    few = ru.relational_cells(_tables(240), FK, 2, 1)["loads"]  # 30 % of 4 test loads rounds to 1
    assert few["test"] == 4 and len(few["faulty"]) == 1


def test_a_polymorphic_key_resolves_against_the_last_column_of_every_target():
    class Poly:
        type_column = "kind"
        targets = {"a": ("p", ("x", "id")), "b": ("q", ("y", "key"))}

    tables = {
        "p": pd.DataFrame({"x": ["no"], "id": ["1"]}),
        "q": pd.DataFrame({"y": ["no"], "key": ["2"]}),
    }
    assert ru._parent_keys(Poly(), tables).tolist() == ["1", "2"]


def test_a_supplement_skips_declared_views_and_relations_with_a_missing_table(tmp_path):
    folder = tmp_path / "v"
    folder.mkdir()
    pd.DataFrame({"k": ["1"]}).to_csv(folder / "t.csv", index=False)
    specs = {"sampling": {"relations": [["t", "k", "t", "k"]]}}
    assert ru.build_supplement(tmp_path, {"v": {**specs, "relations": [{"child": "t.k"}]}}) == {}
    for half in (["t", "k", "gone", "k"], ["gone", "k", "t", "k"]):
        assert ru.build_supplement(tmp_path, {"v": {"sampling": {"relations": [half]}}}) == {}
    assert list(ru.build_supplement(tmp_path, {"v": specs})) == ["v"]


def test_the_report_keys_are_sorted_whatever_the_order_of_their_insertion(tmp_path):
    manifest = tmp_path / "m.json"
    manifest.write_text(json.dumps({"a": {"relations": [_relation("t.k", "t.k", 0, 0)]}}))
    out = tmp_path / "o.json"
    ru.main(["--manifest", str(manifest), "--views", str(tmp_path), "--output", str(out)])
    assert list(json.loads(out.read_text())) == ["_unmodelled", "a"]
