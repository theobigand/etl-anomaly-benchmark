"""Every provenance group gets exactly one scientific disposition, by a fixed priority."""

from __future__ import annotations

import corpus_disposition as cd
import pytest

CTX = {
    "pilot": {"p"},
    "exploratory": {"e"},
    "reserved_clusters": {"cr"},
    "eligible": {"p", "e", "r1", "sib", "s1", "x"},
    "floor_failed_load": {"bad"},
}


def _entry(cluster, floor=True, exposed=False):
    return {"cluster": cluster, "floor": floor, "exposed": exposed}


def _cls(value):
    return {"exposure_restrictions": {"exposure_class": value}}


def _unexposed_audit(tmp_path, groups):
    import json

    audit = tmp_path / "unexposed_audit.json"
    audit.write_text(json.dumps({"groups": {g: _cls("unexposed") for g in groups}}))
    return audit


@pytest.mark.parametrize(
    ("group", "entry", "protocols", "expected"),
    [
        ("p", _entry("c1"), ["P-TAB"], "pilot_evidence"),
        ("e", _entry("c2"), ["P-TAB"], "exploratory_evaluation_e1"),
        ("r1", _entry("cr"), ["P-TAB"], "reserved_holdout"),
        ("h", _entry("c3", exposed=True), ["P-TAB"], "prior_evidence_exposed"),
        ("sib", _entry("c2"), ["P-TAB"], "represented_by_cluster_sibling"),
        ("s1", _entry("c9"), ["P-SEQ"], "planned_exploratory_structural"),
        ("bad", _entry("c5"), ["P-TAB"], "excluded_with_evidence"),
        ("x", _entry("c6"), ["P-TAB"], "pending_selection"),
        ("new", _entry("c8"), ["P-TS"], "pending_executor_probe"),
        ("small", _entry("c7", floor=False), ["P-TAB"], "descriptive_profile_only"),
    ],
)
def test_disposition_priority(group, entry, protocols, expected):
    siblings = {"c1": {"p"}, "c2": {"e", "sib"}, "cr": {"r1"}}
    assert cd.classify(group, entry, protocols, CTX, siblings) == expected


def test_a_cluster_without_a_selected_sibling_keeps_a_selectable_group():
    assert cd.classify("x", _entry("c6"), ["P-TS"], CTX, {"c6": {"x"}}) == "pending_selection"


def test_a_group_with_every_structural_protocol_is_planned_for_the_structural_study():
    entry = _entry("c9")
    protocols = ["P-SEQ", "P-REL", "P-NEST"]
    assert cd.classify("s1", entry, protocols, CTX, {}) == "planned_exploratory_structural"
    assert cd.classify("s1", entry, [*protocols, "P-TAB"], CTX, {}) == "pending_selection"


def test_build_reads_the_records_and_counts_each_disposition(tmp_path):
    import json

    ledger = {
        g: {"protocols": p}
        for g, p in {
            "pil": ["P-TAB"],
            "exp": ["P-TS"],
            "res": ["P-TAB"],
            "old": ["P-TAB"],
            "sib": ["P-TAB"],
            "bad": ["P-TAB"],
            "str": ["P-SEQ"],
            "sml": ["P-TAB"],
            "tec": ["P-TAB"],
            "unp": ["P-TAB"],
        }.items()
    }
    table = {
        "pil": {"cluster": "c1", "floor": True, "exposed": False},
        "exp": {"cluster": "c2", "floor": True, "exposed": False},
        "res": {"cluster": "c3", "floor": True, "exposed": False},
        "old": {"cluster": "c4", "floor": True, "exposed": True},
        "sib": {"cluster": "c2", "floor": True, "exposed": False},
        "bad": {"cluster": "c5", "floor": True, "exposed": False},
        "str": {"cluster": "c6", "floor": True, "exposed": False},
        "sml": {"cluster": "c7", "floor": False, "exposed": False},
        "tec": {"cluster": "c8", "floor": True, "exposed": False},
        "unp": {"cluster": "c9", "floor": True, "exposed": False},
    }
    (tmp_path / "utilization_ledger.json").write_text(json.dumps({"groups": ledger}))
    (tmp_path / "unit_pilot_panel.json").write_text(json.dumps({"table": table}))
    pilot = tmp_path / "pilot.json"
    pilot.write_text(json.dumps({"groups": ["pil"], "technical_exclusions": {"c8": "structural"}}))
    e1 = tmp_path / "e1.json"
    e1.write_text(json.dumps({"groups": ["exp"]}))
    reserved = tmp_path / "reserved.json"
    reserved.write_text(json.dumps({"clusters": {"c3": "P-TAB"}}))
    pool = tmp_path / "pool.json"
    rows = [
        {"group": "str", "status": "ok", "test_units": 1000},
        {"group": "bad", "status": "fail", "test_units": 0},
    ]
    pool.write_text(json.dumps(rows))
    out = cd.build(tmp_path, pilot, e1, reserved, pool, audit=_unexposed_audit(tmp_path, ledger))
    assert out["dispositions"] == {
        "bad": "excluded_with_evidence",
        "exp": "exploratory_evaluation_e1",
        "old": "prior_evidence_exposed",
        "pil": "pilot_evidence",
        "res": "reserved_holdout",
        "sib": "represented_by_cluster_sibling",
        "sml": "descriptive_profile_only",
        "str": "planned_exploratory_structural",
        "tec": "excluded_with_evidence",
        "unp": "pending_executor_probe",
    }
    assert out["counts"] == {
        "descriptive_profile_only": 1,
        "excluded_with_evidence": 2,
        "exploratory_evaluation_e1": 1,
        "pending_executor_probe": 1,
        "pilot_evidence": 1,
        "planned_exploratory_structural": 1,
        "prior_evidence_exposed": 1,
        "represented_by_cluster_sibling": 1,
        "reserved_holdout": 1,
    }
    assert list(out["dispositions"]) == sorted(out["dispositions"])


def test_an_extension_study_claims_its_groups_and_makes_their_cluster_siblings_represented():
    context = {**CTX, "extensions": {"exploratory_evaluation_e3": {"g3"}}}
    siblings = {"c3": {"g3", "sib3"}}
    assert cd.classify("g3", _entry("c3"), ["P-TAB"], context, siblings) == (
        "exploratory_evaluation_e3"
    )
    assert cd.classify("sib3", _entry("c3"), ["P-TAB"], context, siblings) == (
        "represented_by_cluster_sibling"
    )
    assert cd.classify("g3", _entry("c3"), ["P-TAB"], CTX, siblings) == "pending_executor_probe"


def test_build_adds_the_groups_and_reserved_clusters_of_an_extension_study(tmp_path):
    import json

    table = {
        "a": {"cluster": "c1", "floor": True, "exposed": False},
        "b": {"cluster": "c2", "floor": True, "exposed": False},
        "r": {"cluster": "c3", "floor": True, "exposed": False},
        "f": {"cluster": "c4", "floor": True, "exposed": False},
    }
    ledger = {g: {"protocols": ["P-TAB"]} for g in table}
    (tmp_path / "utilization_ledger.json").write_text(json.dumps({"groups": ledger}))
    (tmp_path / "unit_pilot_panel.json").write_text(json.dumps({"table": table}))
    pilot, e1, reserved = (tmp_path / n for n in ("pilot.json", "e1.json", "reserved.json"))
    pilot.write_text(json.dumps({"groups": [], "technical_exclusions": {}}))
    e1.write_text(json.dumps({"groups": []}))
    reserved.write_text(json.dumps({"clusters": []}))
    panel, extra_reserved = tmp_path / "e3_panel.json", tmp_path / "e3_reserved.json"
    panel.write_text(json.dumps({"groups": ["a"]}))
    extra_reserved.write_text(json.dumps({"clusters": ["c3"]}))
    pool = tmp_path / "pool.json"
    rows = [{"group": g, "status": "ok", "test_units": 1000} for g in ("a", "b", "r")]
    rows.append({"group": "f", "status": "fail", "test_units": 5000})  # large but did not load
    pool.write_text(json.dumps(rows))
    out = cd.build(
        tmp_path,
        pilot,
        e1,
        reserved,
        pool,
        {"exploratory_evaluation_e3": (panel, extra_reserved)},
        audit=_unexposed_audit(tmp_path, ("a", "b", "f", "r")),
    )
    assert out["dispositions"] == {
        "a": "exploratory_evaluation_e3",
        "b": "pending_selection",
        "f": "excluded_with_evidence",
        "r": "reserved_holdout",
    }
    assert out["counts"] == {
        "excluded_with_evidence": 1,
        "exploratory_evaluation_e3": 1,
        "pending_selection": 1,
        "reserved_holdout": 1,
    }


def test_a_reserved_group_with_outcome_exposure_is_not_confirmatory_capacity():
    context = {**CTX, "outcome_exposed": {"r1"}}
    siblings = {"cr": {"r1", "r2"}}
    assert cd.classify("r1", _entry("cr"), ["P-TAB"], context, siblings) == (
        "reserved_outcome_exposed"
    )
    assert cd.classify("r2", _entry("cr"), ["P-TAB"], context, siblings) == (
        "reserved_outcome_exposed"
    )
    assert cd.classify("r1", _entry("cr"), ["P-TAB"], CTX, siblings) == "reserved_holdout"


def test_an_outcome_exposed_group_outside_a_reserved_cluster_keeps_its_other_disposition():
    context = {**CTX, "outcome_exposed": {"x"}}
    assert cd.classify("x", _entry("c6"), ["P-TAB"], context, {}) == "pending_selection"


def test_build_reads_the_outcome_class_of_the_audit(tmp_path):
    import json

    table = {
        "r": {"cluster": "c3", "floor": True, "exposed": False},
        "u": {"cluster": "c4", "floor": True, "exposed": False},
    }
    ledger = {g: {"protocols": ["P-TAB"]} for g in table}
    (tmp_path / "utilization_ledger.json").write_text(json.dumps({"groups": ledger}))
    (tmp_path / "unit_pilot_panel.json").write_text(json.dumps({"table": table}))
    pilot, e1, reserved = (tmp_path / n for n in ("pilot.json", "e1.json", "reserved.json"))
    pilot.write_text(json.dumps({"groups": [], "technical_exclusions": {}}))
    e1.write_text(json.dumps({"groups": []}))
    reserved.write_text(json.dumps({"clusters": ["c3", "c4"]}))
    pool = tmp_path / "pool.json"
    pool.write_text(json.dumps([]))
    audit = tmp_path / "audit.json"
    classes = {"r": "outcome", "u": "unexposed"}
    audit.write_text(
        json.dumps(
            {
                "groups": {
                    g: {"exposure_restrictions": {"exposure_class": c}} for g, c in classes.items()
                }
            }
        )
    )
    out = cd.build(tmp_path, pilot, e1, reserved, pool, audit=audit)
    assert out["dispositions"] == {"r": "reserved_outcome_exposed", "u": "reserved_holdout"}
    assert out["counts"] == {"reserved_holdout": 1, "reserved_outcome_exposed": 1}
    without = cd.build(tmp_path, pilot, e1, reserved, pool)
    assert without["dispositions"] == {
        "r": "reserved_exposure_unknown",
        "u": "reserved_exposure_unknown",
    }


def test_an_extension_study_without_a_reserve_claims_its_groups_and_represents_siblings(tmp_path):
    import json

    table = {
        "a": {"cluster": "c1", "floor": True, "exposed": False},
        "sib": {"cluster": "c1", "floor": True, "exposed": False},
        "b": {"cluster": "c2", "floor": True, "exposed": False},
    }
    ledger = {g: {"protocols": ["P-SEQ"]} for g in table}
    (tmp_path / "utilization_ledger.json").write_text(json.dumps({"groups": ledger}))
    (tmp_path / "unit_pilot_panel.json").write_text(json.dumps({"table": table}))
    pilot, e1, reserved = (tmp_path / n for n in ("pilot.json", "e1.json", "reserved.json"))
    pilot.write_text(json.dumps({"groups": [], "technical_exclusions": {}}))
    e1.write_text(json.dumps({"groups": []}))
    reserved.write_text(json.dumps({"clusters": []}))
    panel = tmp_path / "e2_panel.json"
    panel.write_text(json.dumps({"groups": ["a"]}))
    pool = tmp_path / "pool.json"
    rows = [{"group": g, "status": "ok", "test_units": 1000} for g in table]
    pool.write_text(json.dumps(rows))
    out = cd.build(
        tmp_path, pilot, e1, reserved, pool, {"exploratory_evaluation_e2": (panel, None)}
    )
    assert out["dispositions"] == {
        "a": "exploratory_evaluation_e2",
        "b": "planned_exploratory_structural",
        "sib": "represented_by_cluster_sibling",
    }


def test_a_reserved_group_is_exposed_when_a_sibling_in_its_cluster_was_evaluated():
    siblings = {"cr": {"r1", "p"}}
    assert cd.classify("r1", _entry("cr"), ["P-TAB"], CTX, siblings) == "reserved_outcome_exposed"


def test_a_reserved_group_is_exposed_when_a_sibling_carries_prior_exposure():
    context = {**CTX, "exposed_clusters": {"cr"}}
    assert cd.classify("r1", _entry("cr"), ["P-TAB"], context, {"cr": {"r1"}}) == (
        "reserved_outcome_exposed"
    )


def test_a_reserved_cluster_with_unknown_exposure_is_not_confirmatory_capacity():
    context = {**CTX, "exposure_unknown": {"r2"}}
    siblings = {"cr": {"r1", "r2"}}
    assert cd.classify("r1", _entry("cr"), ["P-TAB"], context, siblings) == (
        "reserved_exposure_unknown"
    )


def test_exposure_wins_over_unknown_exposure():
    context = {**CTX, "exposure_unknown": {"r2"}, "outcome_exposed": {"r1"}}
    siblings = {"cr": {"r1", "r2"}}
    assert cd.classify("r2", _entry("cr"), ["P-TAB"], context, siblings) == (
        "reserved_outcome_exposed"
    )


def _corpus(tmp_path, groups, reserved_clusters, audit_groups):
    """Synthetic corpus: ``groups`` maps a group to (cluster, ledger exposed flag)."""
    import json

    table = {g: {"cluster": c, "floor": True, "exposed": x} for g, (c, x) in groups.items()}
    ledger = {g: {"protocols": ["P-TAB"]} for g in table}
    (tmp_path / "utilization_ledger.json").write_text(json.dumps({"groups": ledger}))
    (tmp_path / "unit_pilot_panel.json").write_text(json.dumps({"table": table}))
    pilot, e1, reserved, pool, audit = (
        tmp_path / n for n in ("pilot.json", "e1.json", "reserved.json", "pool.json", "audit.json")
    )
    pilot.write_text(json.dumps({"groups": [], "technical_exclusions": {}}))
    e1.write_text(json.dumps({"groups": []}))
    reserved.write_text(json.dumps({"clusters": reserved_clusters}))
    pool.write_text(json.dumps([]))
    audit.write_text(json.dumps({"groups": audit_groups}))
    return pilot, e1, reserved, pool, audit


def test_build_rejects_confirmatory_capacity_for_groups_the_audit_does_not_describe(tmp_path):
    args = _corpus(
        tmp_path,
        {"known": ("c1", False), "silent": ("c2", False), "blank": ("c3", False)},
        ["c1", "c2", "c3"],
        {"known": _cls("unexposed"), "blank": {"exposure_restrictions": {}}},
    )
    out = cd.build(tmp_path, *args[:4], audit=args[4])["dispositions"]
    assert out == {
        "known": "reserved_holdout",
        "silent": "reserved_exposure_unknown",
        "blank": "reserved_exposure_unknown",
    }


def test_build_treats_a_ledger_exposure_flag_as_exposure_even_if_the_audit_says_unexposed(
    tmp_path,
):
    args = _corpus(
        tmp_path,
        {"a": ("c1", True), "b": ("c1", False)},
        ["c1"],
        {"a": _cls("unexposed"), "b": _cls("unexposed")},
    )
    out = cd.build(tmp_path, *args[:4], audit=args[4])["dispositions"]
    assert out == {"a": "reserved_outcome_exposed", "b": "reserved_outcome_exposed"}


def test_build_propagates_one_siblings_exposure_to_the_whole_reserved_cluster(tmp_path):
    args = _corpus(
        tmp_path,
        {"a": ("c1", False), "b": ("c1", False), "c": ("c2", False)},
        ["c1", "c2"],
        {"a": _cls("outcome"), "b": _cls("unexposed"), "c": _cls("unexposed")},
    )
    out = cd.build(tmp_path, *args[:4], audit=args[4])["dispositions"]
    assert out == {
        "a": "reserved_outcome_exposed",
        "b": "reserved_outcome_exposed",
        "c": "reserved_holdout",
    }


def test_a_reserved_cluster_missing_from_the_sibling_table_is_judged_on_its_own_group():
    assert cd.classify("r1", _entry("cr"), ["P-TAB"], CTX, {}) == "reserved_holdout"
    exposed = {**CTX, "outcome_exposed": {"r1"}}
    assert cd.classify("r1", _entry("cr"), ["P-TAB"], exposed, {}) == "reserved_outcome_exposed"


@pytest.mark.parametrize(
    "context",
    [
        {**CTX, "exploratory": {"e", "r2"}},
        {**CTX, "extensions": {"exploratory_evaluation_e3": {"r2"}}},
    ],
)
def test_a_reserved_group_is_exposed_by_a_sibling_evaluated_in_any_study(context):
    siblings = {"cr": {"r1", "r2"}}
    assert cd.classify("r1", _entry("cr"), ["P-TAB"], context, siblings) == (
        "reserved_outcome_exposed"
    )


def test_an_empty_exposure_class_is_unknown_not_exposed(tmp_path):
    import json

    audit = tmp_path / "audit.json"
    audit.write_text(
        json.dumps(
            {"groups": {"a": _cls(""), "b": _cls(7), "c": _cls("outcome"), "d": _cls("unexposed")}}
        )
    )
    exposed, unknown = cd._exposure_classes(audit, {"a", "b", "c", "d"})
    assert exposed == {"c"} and unknown == {"a", "b"}


def test_build_treats_a_table_sibling_missing_from_the_ledger_and_audit_as_unknown_exposure(
    tmp_path,
):
    import json

    args = _corpus(
        tmp_path,
        {"a": ("c1", False), "s": ("c1", False)},
        ["c1"],
        {"a": _cls("unexposed")},
    )
    ledger = tmp_path / "utilization_ledger.json"
    ledger.write_text(json.dumps({"groups": {"a": {"protocols": ["P-TAB"]}}}))
    out = cd.build(tmp_path, *args[:4], audit=args[4])["dispositions"]
    assert out == {"a": "reserved_exposure_unknown"}


def test_with_extension_relabels_only_evaluated_groups_and_keeps_the_reserve():
    previous = {
        "a": "descriptive_profile_only",
        "b": "excluded_with_evidence",
        "c": "pilot_evidence",
        "d": "reserved_outcome_exposed",
        "e": "prior_evidence_exposed",
    }
    out = cd.with_extension(previous, {"a", "b", "e"}, "exploratory_evaluation_e4")
    assert out["dispositions"] == {
        "a": "exploratory_evaluation_e4",
        "b": "exploratory_evaluation_e4",
        "c": "pilot_evidence",
        "d": "reserved_outcome_exposed",
        "e": "exploratory_evaluation_e4",
    }
    assert out["counts"] == {
        "exploratory_evaluation_e4": 3,
        "pilot_evidence": 1,
        "reserved_outcome_exposed": 1,
    }


@pytest.mark.parametrize("protected", ["reserved_holdout", "reserved_exposure_unknown"])
def test_with_extension_refuses_to_touch_the_confirmatory_reserve(protected):
    with pytest.raises(ValueError, match="^reserved group evaluated: r$"):
        cd.with_extension({"r": protected}, {"r"}, "x")


def test_with_extension_refuses_an_unknown_group():
    with pytest.raises(ValueError, match="^unknown group: z$"):
        cd.with_extension({"a": "pilot_evidence"}, {"z"}, "x")


def test_main_relabels_from_the_attempt_logs_and_writes_the_counts(tmp_path):
    import json

    previous = tmp_path / "previous.json"
    previous.write_text(
        json.dumps(
            {
                "dispositions": {
                    "a": "descriptive_profile_only",
                    "b": "pilot_evidence",
                    "r": "reserved_holdout",
                }
            }
        )
    )
    logs = tmp_path / "logs"
    logs.mkdir()
    entries = [
        {"digest": "1", "status": "completed", "config": {"groups": ["a"]}},
        {"digest": "2", "status": "failed", "stderr": "", "config": {"groups": ["r"]}},
    ]
    (logs / "attempts.jsonl").write_text("\n".join(json.dumps(e) for e in entries))
    out = tmp_path / "out.json"
    code = cd.main(
        [
            "--previous",
            str(previous),
            "--attempts",
            str(logs),
            "--label",
            "study_x",
            "--output",
            str(out),
        ]
    )
    assert code == 0
    assert (
        out.read_text()
        == json.dumps(
            {
                "counts": {"pilot_evidence": 1, "reserved_holdout": 1, "study_x": 1},
                "dispositions": {"a": "study_x", "b": "pilot_evidence", "r": "reserved_holdout"},
            },
            indent=1,
            sort_keys=True,
        )
        + "\n"
    )


@pytest.mark.parametrize("missing", ["--previous", "--attempts", "--label", "--output"])
def test_main_requires_every_option(tmp_path, missing):
    given = {"--previous": "p", "--attempts": "a", "--label": "l", "--output": "o"}
    argv = [x for k, v in given.items() if k != missing for x in (k, v)]
    with pytest.raises(SystemExit) as stopped:
        cd.main(argv)
    assert stopped.value.code == 2


def test_main_refuses_to_relabel_a_reserved_group_that_has_a_completed_run(tmp_path):
    import json

    previous = tmp_path / "p.json"
    previous.write_text(json.dumps({"dispositions": {"r": "reserved_holdout"}}))
    logs = tmp_path / "logs"
    logs.mkdir()
    (logs / "attempts.jsonl").write_text(
        json.dumps({"digest": "1", "status": "completed", "config": {"groups": ["r"]}})
    )
    with pytest.raises(ValueError, match="^reserved group evaluated: r$"):
        cd.main(
            [
                "--previous",
                str(previous),
                "--attempts",
                str(logs),
                "--label",
                "x",
                "--output",
                str(tmp_path / "o"),
            ]
        )
