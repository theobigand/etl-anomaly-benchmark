"""Loadability check records every group, loadable or not (the loader is replaced)."""

import json

from tools import registry_loadability as rl


def test_each_group_is_recorded_with_rows_or_with_the_failure(tmp_path, monkeypatch):
    facts = {f"f{i}": {"independent_group": f"g{i}"} for i in range(3)}
    (tmp_path / "readiness_facts.json").write_text(json.dumps({"facts": facts}))
    datasets = [{"id": f"f{i}", "stratum": "C1"} for i in range(3)]
    (tmp_path / "readiness.json").write_text(json.dumps({"datasets": datasets}))

    def fake(protocol, group, category, evidence, views):
        assert protocol == "P-TAB" and category == "C1"
        if group == "g1":
            raise ValueError("bad digest")
        return None, {"rows": 7}

    monkeypatch.setattr(rl.ue, "load_real", fake)
    out = rl.check(tmp_path, tmp_path)
    assert out["g0"] == {"loadable": True, "rows": 7}
    assert out["g1"] == {"loadable": False, "reason": "ValueError: bad digest"}
    assert set(rl.check(tmp_path, tmp_path, {"g2"})) == {"g2"}
