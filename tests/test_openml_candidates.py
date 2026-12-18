"""The fixed admission rules of the outcome-blind candidate discovery (no network)."""

from __future__ import annotations

import json

import pytest

from tools import openml_candidates as oc


def _detail(name="demo", licence="CC0", origin="https://example.org/x", description=""):
    return {
        "data_set_description": {
            "name": name,
            "licence": licence,
            "original_data_url": origin,
            "description": description,
        }
    }


def test_a_candidate_meeting_every_rule_is_admitted():
    assert oc.decide(_detail(), 5000, 12, set())[0] == "admitted_candidate"


@pytest.mark.parametrize(
    ("detail", "rows", "features", "reason"),
    [
        (_detail(), 999, 12, "rows"),
        (_detail(), 5000, 4, "features"),
        (_detail(licence=None), 5000, 12, "licence"),
        (_detail(licence="proprietary"), 5000, 12, "licence"),
        (_detail(origin="https://archive.ics.uci.edu/ml/datasets/x"), 5000, 12, "UCI"),
        (_detail(description="**Source**: [UCI](https://x)"), 5000, 12, "UCI"),
    ],
)
def test_each_rule_rejects_with_its_own_reason(detail, rows, features, reason):
    decision, why = oc.decide(detail, rows, features, set())
    assert decision == "rejected"
    assert reason in why


def test_a_name_already_in_the_registry_is_rejected_after_normalisation():
    assert (
        oc.decide(_detail(name="Demo-Set"), 5000, 12, {"demoset"})[1]
        == "name already in the registry"
    )


def test_a_missing_size_is_rejected_not_admitted():
    assert oc.decide(_detail(), None, 12, set())[0] == "rejected"


def test_run_logs_every_candidate_once_and_resumes(tmp_path, monkeypatch):
    entries = [
        {"did": "1", "name": "a", "version": "1", "quality": []},
        {"did": "2", "name": "a", "version": "2", "quality": []},
    ]
    for entry in entries:
        entry["quality"] = [
            {"name": "NumberOfInstances", "value": "5000"},
            {"name": "NumberOfFeatures", "value": "8"},
        ]
    monkeypatch.setattr(oc, "listing", lambda cache, limit: entries)
    monkeypatch.setattr(oc, "_get", lambda url, cache: _detail(name="a"))
    first = oc.run(tmp_path, None, set())
    assert first == {"admitted_candidate": 1, "rejected": 1}
    again = oc.run(tmp_path, None, set())
    assert again == {}
    lines = [json.loads(x) for x in (tmp_path / "discovery_log.jsonl").read_text().splitlines()]
    assert [x["did"] for x in lines] == ["1", "2"]
    assert lines[1]["reason"].startswith("older or later version")


def test_selection_is_seeded_and_removes_generated_data(tmp_path):
    from tools import openml_select as sel

    log = tmp_path / "discovery_log.jsonl"
    rows = []
    for i in range(10):
        rows.append(
            {
                "did": str(i),
                "name": f"t{i}",
                "rows": 5000,
                "features": 8,
                "licence": "CC0",
                "origin_url": None,
                "decision": "admitted_candidate",
                "reason": "",
            }
        )
    log.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    cache = tmp_path / "cache"
    cache.mkdir()
    for i in range(10):
        tag = ["artificial"] if i == 3 else []
        (cache / f"data_{i}.json").write_text(
            json.dumps(
                {"data_set_description": {"tag": tag, "original_data_url": "", "description": ""}}
            )
        )
    first = sel.select(tmp_path, 7, 4, 2)
    assert first == sel.select(tmp_path, 7, 4, 2)
    assert first["pool_after_amendment"] == 9
    names = [e["name"] for e in first["reserve_candidates"] + first["exploratory_candidates"]]
    assert "t3" not in names
    assert len(set(names)) == 6


def test_selection_keeps_one_member_per_family_and_drops_resampled_copies(tmp_path):
    from tools import openml_select as sel

    names = ["FOREX_a", "FOREX_b", "FOREX_c", "iris_seed_3_nrows_2000_x", "solo"]
    rows = [
        {
            "did": str(i),
            "name": n,
            "rows": 5000,
            "features": 8,
            "licence": "CC0",
            "origin_url": None,
            "decision": "admitted_candidate",
            "reason": "",
        }
        for i, n in enumerate(names)
    ]
    (tmp_path / "discovery_log.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    (tmp_path / "cache").mkdir()
    for i in range(len(names)):
        (tmp_path / "cache" / f"data_{i}.json").write_text(
            json.dumps(
                {"data_set_description": {"tag": [], "original_data_url": "", "description": ""}}
            )
        )
    out = sel.select(tmp_path, 1, 5, 0)
    picked = [e["name"] for e in out["reserve_candidates"]]
    assert sorted(n.split("_")[0] for n in picked) == ["FOREX", "solo"]
    assert out["removed_by_amendment"]["resampled copy of a known benchmark"] == 1
