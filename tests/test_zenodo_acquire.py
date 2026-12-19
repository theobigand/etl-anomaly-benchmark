"""Admission rules and provenance clusters of the Zenodo acquisition (no network)."""

import json

import pytest

from tools import zenodo_acquire as za


def _hit(
    rid=1,
    licence="cc-by-4.0",
    files=None,
    title="Sensor readings",
    text="Hourly readings",
    creators=("A. Ng",),
):
    files = [{"key": "d.csv", "size": 200_000, "links": {"self": "u"}}] if files is None else files
    return {
        "id": rid,
        "files": files,
        "metadata": {
            "title": title,
            "description": text,
            "license": {"id": licence},
            "creators": [{"name": c} for c in creators],
            "publication_date": "2020-01-01",
        },
    }


def test_an_open_single_table_record_with_a_stated_author_is_a_candidate():
    row = za.admission(_hit())
    assert row["decision"] == "candidate" and row["file"] == "d.csv" and row["url"] == "u"


@pytest.mark.parametrize(
    ("hit", "reason"),
    [
        (_hit(licence="all-rights-reserved"), "licence"),
        (_hit(files=[]), "0 tabular"),
        (
            _hit(files=[{"key": "a.csv", "size": 200_000}, {"key": "b.csv", "size": 200_000}]),
            "2 tabular",
        ),
        (_hit(files=[{"key": "a.csv", "size": 10}]), "size"),
        (_hit(files=[{"key": "a.csv", "size": 90_000_000}]), "size"),
        (_hit(text="a synthetic data set"), "generated"),
        (_hit(title="OpenML mirror"), "generated"),
        (_hit(creators=()), "author"),
    ],
)
def test_each_fixed_rule_removes_a_record_with_its_reason(hit, reason):
    row = za.admission(hit)
    assert row["decision"] == "removed" and reason in row["reason"]
    assert json.dumps(row)  # the logged row is serialisable


def test_the_zero_licence_id_is_open():
    assert za.admission(_hit(licence="cc-zero"))["decision"] == "candidate"


def test_size_window_includes_its_limits():
    low = [{"key": "a.csv", "size": za.SIZE[0]}]
    high = [{"key": "a.csv.gz", "size": za.SIZE[1]}]
    assert za.admission(_hit(files=low))["decision"] == "candidate"
    assert za.admission(_hit(files=high))["decision"] == "candidate"


def test_records_that_share_an_author_form_one_cluster_even_through_a_chain():
    rows = [
        {"id": "1", "creators": ["Ann Lee", "Bo Chen"]},
        {"id": "2", "creators": ["bo  chen"]},
        {"id": "3", "creators": ["Cy Park", "ann lee"]},
        {"id": "4", "creators": ["Dee Roy"]},
    ]
    c = za.clusters(rows)
    assert c["1"] == c["2"] == c["3"] != c["4"]


def test_records_with_the_same_title_opening_are_one_cluster():
    rows = [
        {"id": "1", "creators": ["A"], "title": "Natural history specimens collected by Smith"},
        {"id": "2", "creators": ["B"], "title": "Natural history specimens collected by Jones"},
        {
            "id": "3",
            "creators": ["C"],
            "title": "Data from: Natural history specimens collected by X",
        },
        {"id": "4", "creators": ["D"], "title": "River flow records"},
    ]
    c = za.clusters(rows)
    assert c["1"] == c["2"] == c["3"] != c["4"]


def test_selection_keeps_one_record_per_cluster_and_is_seeded(tmp_path):
    rows = [
        {
            **za.admission(_hit(i, title=f"Series {i} of a site", creators=(f"P{i // 2}",))),
            "id": str(i),
        }
        for i in range(10)
    ]
    (tmp_path / "discovery_log.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    out = za.select(tmp_path, 7, 3)
    assert out == {"candidates": 10, "clusters": 5, "selected": 3}
    first = json.loads((tmp_path / "selection.json").read_text())["candidates"]
    za.select(tmp_path, 7, 3)
    assert first == json.loads((tmp_path / "selection.json").read_text())["candidates"]
    assert len({r["creators"][0] for r in first}) == 3


def test_a_latin1_file_is_read(tmp_path):
    body = "a,b,c,d\n1,caf\xe9,3,4\n".encode("latin-1")
    frame = za._read(body, "d.csv")
    assert frame.shape == (1, 4) and frame["b"][0] == "caf\xe9"
