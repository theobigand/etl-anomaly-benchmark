"""Linkage tiers merge candidate clusters by public metadata only."""

from tools import zenodo_linkage as zl


def meta(zid, concept="", owners=(), orcid=None, related=(), name="A B", grants=()):
    return {
        "id": zid,
        "conceptrecid": concept,
        "doi": f"10.5281/zenodo.{zid}",
        "owners": list(owners),
        "creators": [{"name": name, "orcid": orcid, "affiliation": None}],
        "related": [{"relation": r, "identifier": i} for r, i in related],
        "grants": list(grants),
        "communities": [],
    }


def records(*ids):
    return [
        {"group": f"zenodo_{i}", "cluster_best": f"zenodo_{i}", "cluster_cautious": f"zenodo_{i}"}
        for i in ids
    ]


def test_tiers_are_cumulative_and_use_the_right_keys():
    md = {
        "1": meta("1", concept="9"),
        "2": meta("2", concept="9", name="C D"),  # same concept: tier 1
        "3": meta("3", owners=["u"], name="E F"),
        "4": meta("4", owners=["u"], name="G H"),  # same uploader: tier 2
        "5": meta("5", related=[("isSupplementTo", "https://doi.org/10.1/x")], name="I J"),
        "6": meta("6", related=[("isSupplementTo", "10.1/X")], name="K L"),  # same target: tier 3
        "7": meta("7", name="M N"),
    }
    out = zl.link(records(*md), md)
    after = out["clusters_after_cumulative_tier"]
    assert out["clusters_before"]["cautious"] == 7
    assert [after[t]["cautious"] for t in "123"] == [6, 5, 4]


def test_metadata_slim_keeps_no_file_information():
    kept = zl.slim({"id": 1, "files": [{"size": 5}], "metadata": {"creators": [], "title": "t"}})
    assert "files" not in kept and set(kept) >= {"id", "owners", "related"}


def test_zenodo_id_only_for_zenodo_groups():
    assert zl.zenodo_id("zenodo_123") == "123" and zl.zenodo_id("openml_1") is None


def test_a_key_shared_by_many_records_is_a_platform_not_a_link():
    md = {str(i): meta(str(i), owners=["bulk"], name=f"N{i}x") for i in range(5)}
    md["9"] = meta("9", owners=["solo"], name="Zed")
    uncapped = zl.link(records(*md), md)["clusters_after_cumulative_tier"]["2"]["cautious"]
    capped = zl.link(records(*md), md, max_group=3)
    assert uncapped == 2 and capped["clusters_after_cumulative_tier"]["2"]["cautious"] == 6
    assert capped["platform_keys_not_linked"]["2"][0]["records"] == 5
