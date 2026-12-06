"""Invariants of the source-level utilization audit, checked against the committed evidence."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import utilization_audit as ua

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def inventory():
    return ua.build(ROOT)


def test_units_are_counted_separately(inventory):
    counts = inventory["counts"]
    assert (counts["records"], counts["groups"], counts["clusters"]) == (338, 235, 231)
    assert counts["records_in_groups"] + counts["records_ungrouped"] == 338
    assert sum(counts["reason_codes"].values()) == 235


def test_every_group_has_a_concrete_coded_reason(inventory):
    vague = {"profile-only", "not selected", "out of scope", "closed"}
    for group in inventory["groups"]:
        assert group["reason_code"] in ua.REASON_CODES
        assert len(group["reason"]) > 15 and group["reason"].lower() not in vague


def test_reserved_groups_are_never_selected_for_a_study(inventory):
    for group in inventory["groups"]:
        if group["reason_code"].startswith("reserved"):
            assert group["e4_probe"] is None and group["e4_runs"] is None


def test_the_latest_attempt_per_digest_decides(tmp_path):
    log = tmp_path / "attempts.jsonl"
    rows = [
        {"digest": "a", "status": "failed", "config": {"groups": ["g"]}},
        {"digest": "a", "status": "completed", "config": {"groups": ["g"]}},
        {"digest": "b", "status": "timeout", "config": {"groups": ["g"]}},
    ]
    log.write_text("\n".join(json.dumps(r) for r in rows))
    assert ua.completed_groups(log) == {
        "g": {"completed": 1, "failed": 1, "reasons": {"timeout": 1}}
    }
    assert ua.completed_groups(None) == {}


def test_a_group_with_a_completed_extension_run_counts_as_evaluated():
    code, _ = ua.reason(
        "g", "descriptive_profile_only", {}, {"g": {"completed": 3, "failed": 0, "reasons": {}}}
    )
    assert code == "evaluated"
    code, _ = ua.reason("g", "reserved_holdout", {}, {})
    assert code == "reserved_confirmatory"


def test_the_matrix_lists_every_group(inventory):
    markdown = ua.matrix_markdown(inventory)
    assert markdown.count("\n| ") >= 235


def test_a_directory_of_logs_is_merged(tmp_path):
    for name, status in (("attempts.a.jsonl", "completed"), ("attempts.b.jsonl", "failed")):
        row = {"digest": name, "status": status, "config": {"groups": ["g"]}}
        (tmp_path / name).write_text(json.dumps(row))
    assert ua.completed_groups(tmp_path) == {
        "g": {"completed": 1, "failed": 1, "reasons": {"other_failure": 1}}
    }


def _log(tmp_path, rows):
    for name, status, group, stderr in rows:
        entry = {"digest": name, "status": status, "stderr": stderr, "config": {"groups": [group]}}
        (tmp_path / f"attempts.{name}.jsonl").write_text(json.dumps(entry))
    return ua.completed_groups(tmp_path)


def test_failed_runs_carry_a_reason_per_group(tmp_path):
    runs = _log(
        tmp_path,
        [
            ("a", "failed", "g", "refused: below_floor: 91 units"),
            ("b", "failed", "g", "refused: below_floor: 91 units"),
            ("c", "timeout", "h", ""),
            ("d", "failed", "k", "x choose_within y"),
        ],
    )
    assert runs["g"]["reasons"] == {"refused_below_floor": 2}
    selection = {"selected": [{"group": g} for g in ("g", "h", "k", "m")], "blocked": []}
    expected = {
        "g": "refused_below_floor",
        "h": "timeout_only",
        "k": "injection_not_possible",
        "m": "not_run",
    }
    for group, code in expected.items():
        assert ua.reason(group, "descriptive_profile_only", selection, runs)[0] == code


def test_a_group_with_one_completed_run_is_evaluated_even_if_other_runs_failed(tmp_path):
    runs = _log(
        tmp_path, [("a", "completed", "g", ""), ("b", "failed", "g", "refused: below_floor")]
    )
    selection = {"selected": [{"group": "g"}], "blocked": []}
    assert ua.reason("g", "descriptive_profile_only", selection, runs)[0] == "evaluated"


GROUP_SPECS = {
    # group: (disposition, cluster, units)
    "g_e1": ("exploratory_evaluation_e1", "c1", 5000),
    "g_e4": ("descriptive_profile_only", "c2", 300),
    "g_res": ("reserved_holdout", "c3", 2000),
    "g_exp": ("reserved_outcome_exposed", "c4", 2100),
    "g_small": ("descriptive_profile_only", "c5", 60),
    "g_fail": ("excluded_with_evidence", "c6", 70),
    "g_odd": ("excluded_with_evidence", "c7", 80),
    "g_sib": ("represented_by_cluster_sibling", "c1", 90),
    "g_floor": ("descriptive_profile_only", "c8", 95),
    "g_ref": ("descriptive_profile_only", "c9", 400),
    "g_nr": ("descriptive_profile_only", "c9", 410),
}


def _write(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload))


def _fixture(root):
    ev = root / "verification/evidence"
    _write(
        ev / "coverage/group_coverage_matrix_2026-12-05.json",
        {
            "rows": [
                {"group": g, "disposition": d, "cluster": c, "units": u}
                for g, (d, c, u) in GROUP_SPECS.items()
            ]
        },
    )
    audit, attributes, ledger = {}, {}, {}
    for i, g in enumerate(GROUP_SPECS):
        audit[g] = {
            "categories": [f"C{i}", "Cx"],
            "data_structure": f"struct{i}",
            "execution_pathways": {"protocols": ["P-TAB", "P-TS"]},
            "data_modalities": [f"mod{i}"],
            "temporal_characteristics": {"time_axes": [f"axis{i}"]},
            "native_labels": f"labels{i}",
            "exposure_restrictions": {"exposure_class": f"exp{i}"},
            "applicable_mechanisms": [f"mech{i}"],
            "applicable_detectors": {"unit_level_technical": [f"det{i}"], "other": ["x"]},
        }
        attributes[g] = {
            "curator": f"cur{i}",
            "producer": f"prod{i}",
            "generating_system": f"sys{i}",
            "domain": f"dom{i}",
            "schema_family": f"fam{i}",
            **({"note": f"note{i}"} if i % 2 else {}),
        }
        ledger[g] = {"evidence_level": f"lvl{i}", "limitations": [f"lim{i}"]}
    reg = ev / "dataset_registry_v2"
    _write(reg / "corpus_technical_audit.json", {"groups": audit})
    _write(reg / "source_attributes.json", attributes)
    _write(reg / "utilization_ledger.json", {"groups": ledger})
    _write(
        reg / "stratum_gap.json", {"strata": {"C0": {"stratum": "Zero"}, "C1": {"stratum": "One"}}}
    )
    records = [
        {
            "id": "r1",
            "groups": ["g_e1", "g_sib"],
            "licence_class": "open",
            "family": "f",
            "stratum": "s",
            "upstream_status": "u",
            "disposition": "d",
        },
        {
            "id": "r0",
            "groups": ["g_e1"],
            "licence_class": "cc",
            "family": "f",
            "stratum": "s",
            "upstream_status": "u",
            "disposition": "d",
        },
        {
            "id": "rx",
            "groups": [],
            "licence_class": "closed",
            "family": "fx",
            "stratum": "sx",
            "upstream_status": "ux",
            "disposition": "dx",
        },
    ]
    _write(
        root
        / "docs/thesis-remediation/evidence/dataset-record-reconciliation-2026-12-04/records.json",
        records,
    )
    selected = [{"group": g, "protocol": "P-TAB"} for g in ("g_e4", "g_ref", "g_nr")]
    blocked = [
        {
            "group": "g_small",
            "protocol": "P-TAB",
            "reason": "below_small_source_floor: 40 test units, need 100",
        },
        {"group": "g_fail", "protocol": "P-TAB", "reason": "load_failed: zz"},
        {"group": "g_fail", "protocol": "P-TS", "reason": "load_failed: aa"},
        {"group": "g_odd", "protocol": "P-TAB", "reason": "weird: x"},
    ]
    _write(
        ev / "exploratory-e4-small-sources-2026-12-06/selection.json",
        {"selected": selected, "blocked": blocked},
    )
    attempts = root / "attempts"
    attempts.mkdir()
    entries = [
        {"digest": "1", "status": "completed", "config": {"groups": ["g_e4"]}},
        {
            "digest": "2",
            "status": "failed",
            "stderr": "refused: below_floor",
            "config": {"groups": ["g_ref"]},
        },
    ]
    (attempts / "attempts.jsonl").write_text("\n".join(json.dumps(e) for e in entries))
    return attempts


def test_build_pins_every_reason_and_the_record_of_a_group(tmp_path):
    attempts = _fixture(tmp_path)
    out = ua.build(tmp_path, attempts)
    by = {g["group"]: g for g in out["groups"]}
    assert {g: (v["reason_code"], v["reason"]) for g, v in by.items()} == {
        "g_e1": ("evaluated", "evaluated exploratorily in E1"),
        "g_e4": ("evaluated", "evaluated exploratorily in E4 (small-source profile)"),
        "g_res": (
            "reserved_confirmatory",
            "confirmatory reserve, unexposed; the lock stays active",
        ),
        "g_exp": (
            "reserved_outcome_exposed",
            "reserved cluster that is outcome-exposed; excluded by D-02",
        ),
        "g_small": (
            "below_small_source_floor",
            "below_small_source_floor: 40 test units, need 100",
        ),
        "g_fail": ("load_failed", "load_failed: aa; load_failed: zz"),
        "g_odd": ("load_failed", "weird: x"),
        "g_sib": (
            "represented_by_cluster_sibling",
            "a sibling group of the same cluster is evaluated",
        ),
        "g_floor": ("below_registered_floor", "below the registered unit floor"),
        "g_ref": (
            "refused_below_floor",
            "every run was refused: the injected positives or alerts fall below the profile floor",
        ),
        "g_nr": ("not_run", "selected for E4 but no run has been attempted"),
    }
    assert by["g_e4"] == {
        "group": "g_e4",
        "cluster": "c2",
        "records": [],
        "provider": "cur1",
        "producer": "prod1",
        "generating_system": "sys1",
        "domain": "dom1",
        "schema_family": "fam1",
        "data_structure": "struct1",
        "categories": ["C1", "Cx"],
        "protocols": ["P-TAB", "P-TS"],
        "modalities": ["mod1"],
        "recorded_units": 300,
        "temporal_axes": ["axis1"],
        "labels": "labels1",
        "licence_classes": [],
        "acquisition_purpose": "stratum C1 (One): note1",
        "profile_evidence_level": "lvl1",
        "profile_limitations": ["lim1"],
        "exposure_class": "exp1",
        "applicable_mechanisms": ["mech1"],
        "applicable_detectors": ["det1"],
        "disposition_before": "descriptive_profile_only",
        "e4_probe": {"group": "g_e4", "protocol": "P-TAB"},
        "e4_runs": {"completed": 1, "failed": 0, "reasons": {}},
        "reason_code": "evaluated",
        "reason": "evaluated exploratorily in E4 (small-source profile)",
    }
    assert by["g_e1"]["records"] == ["r0", "r1"]
    assert by["g_e1"]["licence_classes"] == ["cc", "open"]
    assert by["g_e1"]["e4_probe"] is None and by["g_e1"]["e4_runs"] is None
    assert by["g_e1"]["acquisition_purpose"] == "stratum C0 (Zero): source of the registered corpus"
    assert by["g_small"]["acquisition_purpose"].startswith("stratum C4 (?): ")
    assert out["ungrouped_records"] == [
        {
            "record": "rx",
            "family": "fx",
            "stratum": "sx",
            "licence_class": "closed",
            "upstream_status": "ux",
            "reason": "dx",
        }
    ]
    assert out["counts"] == {
        "records": 3,
        "records_in_groups": 2,
        "records_ungrouped": 1,
        "groups": 11,
        "clusters": 9,
        "groups_evaluated": 2,
        "reason_codes": {
            "below_registered_floor": 1,
            "below_small_source_floor": 1,
            "evaluated": 2,
            "load_failed": 2,
            "not_run": 1,
            "refused_below_floor": 1,
            "represented_by_cluster_sibling": 1,
            "reserved_confirmatory": 1,
            "reserved_outcome_exposed": 1,
        },
    }


def test_build_without_a_selection_file_or_attempts(tmp_path):
    _fixture(tmp_path)
    (
        tmp_path / "verification/evidence/exploratory-e4-small-sources-2026-12-06/selection.json"
    ).unlink()
    out = ua.build(tmp_path)
    by = {g["group"]: g for g in out["groups"]}
    assert by["g_small"]["reason_code"] == "below_registered_floor"
    assert by["g_small"]["e4_probe"] is None and by["g_small"]["e4_runs"] is None


def test_matrix_markdown_pins_header_counts_and_row_order():
    inventory = {
        "counts": {
            "records": 5,
            "records_in_groups": 4,
            "records_ungrouped": 1,
            "groups": 2,
            "clusters": 2,
            "groups_evaluated": 1,
            "reason_codes": {"evaluated": 1, "not_run": 1},
        },
        "groups": [
            {
                "group": "b",
                "cluster": "cb",
                "domain": "d2",
                "protocols": ["P-TAB"],
                "recorded_units": 20,
                "exposure_class": "x2",
                "reason_code": "not_run",
                "reason": "t2",
            },
            {
                "group": "a",
                "cluster": "ca",
                "domain": "d1",
                "protocols": ["P-TAB", "P-TS"],
                "recorded_units": 10,
                "exposure_class": "x1",
                "reason_code": "evaluated",
                "reason": "t1",
            },
        ],
    }
    assert ua.matrix_markdown(inventory) == (
        "# Corpus utilization matrix\n\n"
        "Records 5 (4 in groups, 1 ungrouped); groups 2; clusters 2; groups evaluated 1.\n\n"
        "| Reason code | Groups |\n|---|---:|\n| `evaluated` | 1 |\n| `not_run` | 1 |\n\n"
        "| Group | Cluster | Domain | Protocols | Units | Exposure | Reason |\n"
        "|---|---|---|---|---:|---|---|\n"
        "| a | ca | d1 | P-TAB, P-TS | 10 | x1 | `evaluated`: t1 |\n"
        "| b | cb | d2 | P-TAB | 20 | x2 | `not_run`: t2 |\n"
    )


def test_main_writes_both_files_prints_the_counts_and_defaults_to_the_repository(
    tmp_path, capsys, monkeypatch
):
    attempts = _fixture(tmp_path)
    out = tmp_path / "out" / "nested"
    code = ua.main(["--root", str(tmp_path), "--attempts", str(attempts), "--output", str(out)])
    assert code == 0
    inventory = json.loads((out / "inventory.json").read_text())
    assert (out / "inventory.json").read_text() == json.dumps(
        inventory, indent=1, sort_keys=True
    ) + "\n"
    assert (out / "utilization_matrix.md").read_text() == ua.matrix_markdown(inventory)
    assert capsys.readouterr().out == json.dumps(inventory["counts"], sort_keys=True) + "\n"
    assert inventory["counts"]["groups_evaluated"] == 2
    ua.main(["--root", str(tmp_path), "--attempts", str(attempts), "--output", str(out)])
    seen = {}
    monkeypatch.setattr(
        ua, "build", lambda root, attempts: seen.update(root=root, attempts=attempts) or inventory
    )
    ua.main(["--output", str(tmp_path / "again")])
    assert seen == {"root": Path(ua.__file__).resolve().parents[1], "attempts": None}
    with pytest.raises(SystemExit) as exit_info:
        ua.main([])
    assert exit_info.value.code == 2


def test_counts_every_attempt_and_picks_the_most_frequent_failure_reason(tmp_path):
    entries = [
        {"digest": "1", "status": "completed", "config": {"groups": ["g"]}},
        {"digest": "2", "status": "completed", "config": {"groups": ["g"]}},
        {"digest": "3", "status": "failed", "stderr": "x", "config": {"groups": ["g"]}},
        {"digest": "4", "status": "failed", "stderr": "x", "config": {"groups": ["g"]}},
        {"digest": "5", "status": "failed", "stderr": "x", "config": {"groups": ["h"]}},
        {"digest": "6", "status": "timeout", "config": {"groups": ["h"]}},
        {"digest": "7", "status": "timeout", "config": {"groups": ["h"]}},
    ]
    (tmp_path / "attempts.jsonl").write_text("\n".join(json.dumps(e) for e in entries))
    runs = ua.completed_groups(tmp_path)
    assert runs["g"] == {"completed": 2, "failed": 2, "reasons": {"other_failure": 2}}
    assert runs["h"]["failed"] == 3
    assert ua._selected_reason(runs["h"]) == (
        "timeout_only",
        "every run reached the 900 s limit",
    )
