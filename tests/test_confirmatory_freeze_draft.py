"""The draft is unsigned, counts clusters under both readings and binds the executor's fields."""

import json

from tools import confirmatory_freeze_draft as fd


def listing():
    records = [
        {
            "group": f"g{i}",
            "cluster_cautious": f"c{i // 2}",
            "cluster_best": f"b{i}",
            "view_sha256": {"v": "0" * 64},
        }
        for i in range(6)
    ]
    return {"frozen": False, "records": records, "summary": {"records_by_source": {"openml": 6}}}


def test_draft_is_unsigned_and_counts_clusters_and_margins():
    raw = json.dumps(listing()).encode()
    out = fd.draft(json.loads(raw), raw)
    assert (
        out["status"] == "draft_unsigned_not_in_force"
        and out["candidate_list_frozen_flag"] is False
    )
    assert out["clusters"] == {"cautious": 3, "best": 6}
    assert out["margin_at_effect_0.10"] == {"cautious": 3 - 107, "best": 6 - 107}
    assert len(out["candidate_list_sha256"]) == 64 and sorted(out["view_digests"]) == sorted(
        f"g{i}" for i in range(6)
    )


def test_authorization_template_has_every_field_the_executor_binds():
    out = fd.draft(listing(), b"{}")
    assert set(out["authorization_template"]) == set(fd.AUTHORIZATION_FIELDS)
    assert all(
        v.startswith("<bound at authorization") for v in out["authorization_template"].values()
    )
