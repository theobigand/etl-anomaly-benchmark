"""The inventory classifies keys by natural orphan share and size."""

import json

from tools import relational_orphan_inventory as ri


def test_regimes_and_usable_families(tmp_path):
    d = tmp_path / ri.REGISTRY
    d.mkdir(parents=True)
    rel = lambda c, p, n, o: {"child": c, "parent": p, "checked": n, "orphans": o}  # noqa: E731
    manifest = {
        "a": {"relations": [rel("t.x", "u.x", 5000, 0), rel("t.y", "u.y", 5000, 500)]},
        "stackexchange": {"relations": []},
        "b": {"relations": [rel("t.x", "u.x", 100, 20), rel("t.z", "u.z", 9000, 1)]},
    }
    supplement = {"stackexchange": [rel("site1/Votes.p", "site1/Posts.p", 4000, 400)]}
    (d / "experimental_views.json").write_text(json.dumps(manifest))
    (d / "wave1_relational_relations.json").write_text(json.dumps(supplement))
    out = ri.build(tmp_path)
    assert out["keys"] == 5 and out["zero_orphan_keys"] == 1
    assert out["regimes"] == {"none": 1, "usable": 3, "low": 1}
    assert out["usable_keys"] == 2 and out["usable_families"] == ["a", "stackexchange"]
