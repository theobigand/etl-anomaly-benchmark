"""Frozen unit-level pilot panel: metadata-only, seeded, exposure-excluding, reproducible."""

from __future__ import annotations

import json

import pilot_panel_freeze as ppf
import pytest


def _row(cluster, category, domain, family, curator, *, floor=True, exposed=False):
    return {
        "categories": [category],
        "units": 5000,
        "split": [True],
        "floor": floor,
        "domain": domain,
        "schema_family": family,
        "curator": curator,
        "cluster": cluster,
        "exposed": exposed,
    }


def _evidence(tmp_path, n=12):
    table = {}
    for i in range(n):
        category = ("C1", "C3", "C5")[i % 3]
        table[f"g{i}"] = _row(f"g{i}", category, f"d{i}", f"f{i}", f"c{i % 5}")
    table["bad"] = _row("bad", "C1", "dx", "fx", "cx", floor=False)
    table["hit"] = _row("hit", "C3", "dy", "fy", "cy")
    (tmp_path / "unit_pilot_panel.json").write_text(json.dumps({"table": table}))
    exposure = {"inventory": {"outcome_exposed_groups": ["hit"]}}
    (tmp_path / "exposure_inventory.json").write_text(json.dumps(exposure))
    return tmp_path


def test_freeze_is_deterministic_and_records_seed_and_input_digests(tmp_path):
    ev = _evidence(tmp_path)
    a = ppf.freeze(ev, seed=207645263, size=6)
    b = ppf.freeze(ev, seed=207645263, size=6)
    assert a == b
    assert a["seed"] == 207645263 and a["size"] == 6
    assert len(a["input_sha256"]["unit_pilot_panel.json"]) == 64
    assert len(a["panel_sha256"]) == 64
    assert len(a["clusters"]) == 6


def test_freeze_excludes_exposed_and_below_floor_clusters(tmp_path):
    panel = ppf.freeze(_evidence(tmp_path), seed=1, size=9)
    assert "hit" not in panel["clusters"] and "bad" not in panel["clusters"]
    assert panel["metadata_only"] is True


def test_digest_binds_the_seed_and_the_inputs(tmp_path):
    ev = _evidence(tmp_path)
    a = ppf.freeze(ev, seed=1, size=6)
    assert a["panel_sha256"] != ppf.freeze(ev, seed=2, size=6)["panel_sha256"]
    table = json.loads((ev / "unit_pilot_panel.json").read_text())
    table["table"]["g0"]["units"] = 1
    (ev / "unit_pilot_panel.json").write_text(json.dumps(table))
    assert a["panel_sha256"] != ppf.freeze(ev, seed=1, size=6)["panel_sha256"]


def test_freeze_refuses_a_size_the_pool_cannot_supply(tmp_path):
    with pytest.raises(ValueError, match="exceeds the capacity"):
        ppf.freeze(_evidence(tmp_path), seed=1, size=40)


def test_cli_writes_panel_and_refuses_overwrite(tmp_path, capsys):
    ev = _evidence(tmp_path)
    out = tmp_path / "panel.json"
    assert (
        ppf.main(["--evidence", str(ev), "--seed", "5", "--size", "6", "--output", str(out)]) == 0
    )
    assert json.loads(out.read_text())["seed"] == 5
    with pytest.raises(FileExistsError):
        ppf.main(["--evidence", str(ev), "--seed", "5", "--size", "6", "--output", str(out)])


def test_technical_exclusions_are_removed_and_recorded(tmp_path):
    ev = _evidence(tmp_path)
    first = ppf.freeze(ev, seed=3, size=6)
    victim = first["clusters"][0]
    again = ppf.freeze(ev, seed=3, size=6, technical_exclusions={victim: "below unit floor"})
    assert victim not in again["clusters"] and len(again["clusters"]) == 6
    assert again["technical_exclusions"] == {victim: "below unit floor"}
    assert again["panel_sha256"] != first["panel_sha256"]
    with pytest.raises(ValueError, match="unknown cluster"):
        ppf.freeze(ev, seed=3, size=6, technical_exclusions={"nope": "x"})


def test_panel_record_fields_and_digest_are_exact(tmp_path):
    import hashlib

    ev = _evidence(tmp_path)
    panel = ppf.freeze(ev, seed=5, size=6)
    body = {k: v for k, v in panel.items() if k != "panel_sha256"}
    assert (
        panel["panel_sha256"]
        == hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    )
    assert set(body) >= {"quotas", "groups", "profile", "clusters", "seed", "size", "input_sha256"}
    assert body["groups"] and body["quotas"] and body["profile"]


def test_cli_parses_exclusions_writes_exact_json_and_has_defaults(tmp_path, monkeypatch):
    ev = _evidence(tmp_path)
    out = tmp_path / "panel.json"
    seen = {}
    real = ppf.freeze

    def spy(evidence, seed, size, exclusions=None):
        seen.update(evidence=evidence, seed=seed, size=size, exclusions=exclusions)
        return real(evidence, seed, size, exclusions)

    monkeypatch.setattr(ppf, "freeze", spy)
    argv = ["--evidence", str(ev), "--seed", "7", "--size", "6", "--output", str(out)]
    assert ppf.main([*argv, "--exclude", "g1=floor: a=b", "--exclude", "g2=other"]) == 0
    assert seen == {
        "evidence": ev,
        "seed": 7,
        "size": 6,
        "exclusions": {"g1": "floor: a=b", "g2": "other"},
    }
    panel = json.loads(out.read_text())
    assert out.read_text() == json.dumps(panel, indent=1, sort_keys=True) + "\n"
    assert panel["technical_exclusions"] == {"g1": "floor: a=b", "g2": "other"}


def test_cli_default_size_exclusions_and_evidence_directory(tmp_path, monkeypatch):
    seen = {}

    def spy(evidence, seed, size, exclusions=None):
        seen.update(evidence=evidence, size=size, exclusions=exclusions)
        return {"groups": []}

    monkeypatch.setattr(ppf, "freeze", spy)
    ppf.main(["--seed", "1", "--output", str(tmp_path / "p.json")])
    assert seen == {"evidence": ppf.EVIDENCE, "size": 24, "exclusions": {}}


def test_cli_requires_seed_and_output_documents_itself_and_names_the_existing_file(
    tmp_path, capsys
):
    for argv in (["--output", "o"], ["--seed", "1"]):
        with pytest.raises(SystemExit) as stopped:
            ppf.main(argv)
        assert stopped.value.code == 2
    with pytest.raises(SystemExit):
        ppf.main(["--help"])
    text = " ".join(capsys.readouterr().out.split())
    assert ppf.__doc__.splitlines()[0] in text
    assert "CLUSTER=REASON" in text
    assert "technical exclusion decided before any detector ran (repeatable)" in text
    existing = tmp_path / "x.json"
    existing.write_text("{}")
    with pytest.raises(FileExistsError) as stopped:
        ppf.main(["--seed", "1", "--output", str(existing)])
    assert str(stopped.value) == f"{existing} exists: a frozen panel is never redrawn"
