"""Unit executor: operators, preprocessing, the real-run rule, relational cut, view resolution."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import obs_failures as of  # noqa: E402
import protocol_engine as pe  # noqa: E402
import unit_dry_run as ud  # noqa: E402
import unit_executor as ex  # noqa: E402
import utilization_ledger as ul  # noqa: E402


@pytest.fixture(autouse=True)
def _real_budget(monkeypatch):
    monkeypatch.setattr(ex, "REAL_BUDGET", 0.15)


def cfg(protocol: str, detector: str = "zscore", **kw) -> ex.ExecutionConfig:
    return ex.ExecutionConfig(protocol=protocol, detector=detector, **kw)


# ---- operator, severity and preprocessing validation ----------------------------------------


def test_an_operator_defined_for_the_protocol_is_accepted():
    ex.validate_config(cfg("P-TAB", operator="scale", severity=3.0))
    ex.validate_config(
        cfg("P-TS", operator="level_shift", severity=2.0, preprocessing="series_scaled")
    )


def test_an_operator_of_another_protocol_is_refused_with_its_name():
    with pytest.raises(
        of.InapplicableFailure, match=r"^operator 'level_shift' not defined for P-TAB$"
    ):
        ex.validate_config(cfg("P-TAB", operator="level_shift", severity=2.0))


@pytest.mark.parametrize(
    ("operator", "severity"), [("registered", 1.0), ("scale", 0.0), ("scale", -1.0)]
)
def test_severity_must_match_the_operator_kind(operator, severity):
    message = (
        "^an operator without a severity has severity 0 .*; any other needs a positive severity$"
    )
    with pytest.raises(ValueError, match=message):
        ex.validate_config(cfg("P-TAB", operator=operator, severity=severity))


def test_only_the_registered_preprocessing_of_the_protocol_is_accepted():
    ex.validate_config(cfg("P-TS", preprocessing="series_scaled"))
    ex.validate_config(cfg("P-NEST", preprocessing="path_scoped"))
    ex.validate_config(cfg("P-TAB", preprocessing="pooled"))
    for protocol, preprocessing in (
        ("P-TAB", "series_scaled"),
        ("P-TS", "path_scoped"),
        ("P-NEST", "series_scaled"),
    ):
        match = f"^preprocessing '{preprocessing}' for {protocol}$"
        with pytest.raises(of.InapplicableFailure, match=match):
            ex.validate_config(cfg(protocol, preprocessing=preprocessing))


def test_a_real_run_must_use_the_registered_positive_rule_and_budget():
    ok = cfg("P-TAB", mode="real", groups=("g",), faults=0, budget=0.15)
    ex.validate_config(ok)
    message = (
        "^"
        + re.escape("a real run uses the registered positive rule (faults=0) and budget 0.15")
        + "$"
    )
    for faults, budget in ((1, 0.15), (0, 0.5), (2, 0.5)):
        bad = cfg("P-TAB", mode="real", groups=("g",), faults=faults, budget=budget)
        with pytest.raises(ValueError, match=message):
            ex.validate_config(bad)
    ex.validate_config(cfg("P-TAB", mode="synthetic", faults=1, budget=0.5))


# ---- forwarding of the operator, severity and preprocessing ----------------------------------


def test_evaluate_forwards_operator_severity_and_preprocessing(monkeypatch):
    seen = {}

    def fake(protocol, raw, make, **kw):
        seen.update(kw)
        return {}

    monkeypatch.setattr(pe, "evaluate_data", fake)
    config = cfg("P-TS", operator="spike", severity=4.0, preprocessing="series_scaled")
    ex._evaluate(config, "RAW", "p.q")
    assert (seen["operator"], seen["severity"], seen["preprocessing"]) == (
        "spike",
        4.0,
        "series_scaled",
    )


def test_the_severity_option_is_a_float():
    parser = ex.build_parser()
    for text, value in (("2.5", 2.5), ("3", 3.0)):
        parsed = parser.parse_args(["--protocol", "P-TAB", "--severity", text]).severity
        assert parsed == value and isinstance(parsed, float)


def test_main_forwards_operator_severity_and_preprocessing(monkeypatch, capsys):
    seen = {}

    def fake(config, **kw):
        seen["config"] = config
        return {}

    monkeypatch.setattr(ex, "execute", fake)
    argv = ["--protocol", "P-TS", "--operator", "level_shift", "--severity", "6"]
    assert ex.main([*argv, "--preprocessing", "series_scaled"]) == 0
    config = seen["config"]
    assert (config.operator, config.severity, config.preprocessing) == (
        "level_shift",
        6.0,
        "series_scaled",
    )
    capsys.readouterr()


# ---- relational loader: a parent table cut by the row cap -------------------------------------


class FK:
    def __init__(self, child, parent, columns, parent_columns):
        self.child, self.parent = child, parent
        self.columns, self.parent_columns = columns, parent_columns


def _rel_tables(tmp_path, monkeypatch, parent_ids, child_refs, cap):
    import pandas as pd
    import relational_units as rel

    parent, child = tmp_path / "parent.csv", tmp_path / "child.csv"
    pd.DataFrame({"pid": parent_ids, "w": [1.0] * len(parent_ids)}).to_csv(parent, index=False)
    pd.DataFrame({"ref": child_refs, "q": [1.0] * len(child_refs)}).to_csv(child, index=False)
    key = FK("child", "parent", ("ref",), ("pid",))
    monkeypatch.setattr(rel, "declared_keys", lambda m: {"v": [(key, 1)]})
    monkeypatch.setattr(ex, "MAX_REAL_ROWS", cap)
    return ex._load_rel([parent, child], {}, {"view": "v"}, tmp_path)


def test_a_parent_table_at_the_row_cap_is_truncated_and_orphans_are_dropped(tmp_path, monkeypatch):
    tables, meta = _rel_tables(tmp_path, monkeypatch, [1, 2, 3], [1, 2, 9], cap=3)
    assert tables["child"]["parent_id"].tolist() == [1, 2]
    assert tables["parent"]["parent_id"].tolist() == [1, 2, 3]
    assert meta["parent_truncated"] is True
    assert meta["orphans_dropped"] == 1
    assert meta["child_rows"] == 2


def test_a_parent_table_below_the_row_cap_keeps_every_child_row(tmp_path, monkeypatch):
    tables, meta = _rel_tables(tmp_path, monkeypatch, [1, 2, 3], [1, 2, 9], cap=4)
    assert tables["child"]["parent_id"].tolist() == [1, 2, 9]
    assert (meta["parent_truncated"], meta["orphans_dropped"], meta["child_rows"]) == (False, 0, 3)


def test_orphans_dropped_counts_every_child_row_without_a_parent(tmp_path, monkeypatch):
    _, meta = _rel_tables(tmp_path, monkeypatch, [1, 2, 3], [1, 7, 8], cap=3)
    assert meta["orphans_dropped"] == 2 and meta["child_rows"] == 1


# ---- view resolution (load_real) ----------------------------------------------------------------


def _evidence(tmp_path, facts, datasets, manifest):
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    (evidence / "readiness_facts.json").write_text(json.dumps({"facts": facts}))
    (evidence / "readiness.json").write_text(json.dumps({"datasets": datasets}))
    (evidence / "experimental_views.json").write_text(json.dumps(manifest))
    return evidence


@pytest.fixture
def resolution(tmp_path, monkeypatch):
    calls: dict = {}

    def select(protocol, fact_id, view, root, shared, flat):
        calls["select"] = (protocol, fact_id, view, root, shared, flat)
        return [root / "a.csv", root / "b.csv"]

    def check(paths, entry, root):
        calls["check"] = (paths, entry, root)

    def loader(paths, entry, fact, views):
        calls["load"] = (paths, entry, fact, views)
        return {"data": 1}, {"rows": 3}

    def participations(evidence):
        calls["participations"] = evidence
        return {"g": {"C2a": "P-TAB"}}

    monkeypatch.setattr(ul, "registry_participations", participations)
    monkeypatch.setattr(ud, "select_paths", select)
    monkeypatch.setattr(ud, "check_files", check)
    monkeypatch.setattr(ex, "_LOADERS", {"P-TAB": loader})
    return calls


def _facts():
    return {
        "f2": {"independent_group": "g", "view": "v2"},
        "f1": {"independent_group": "g", "view": "v1"},
        "f3": {"independent_group": "other", "view": "v3"},
    }


_DATASETS = [
    {"id": "f1", "stratum": "C2a"},
    {"id": "f2", "stratum": "C2a"},
    {"id": "f3", "stratum": "C2a"},
]


def test_load_real_picks_the_first_member_by_sorted_fact_and_forwards_everything(
    tmp_path, resolution
):
    entry = {"a.csv": "digest"}
    evidence = _evidence(tmp_path, _facts(), _DATASETS, {"v1": entry, "v2": {"x": 1}})
    views = tmp_path / "views"
    (views / "v1").mkdir(parents=True)
    data, meta = ex.load_real("P-TAB", "g", "C2a", evidence, views)
    root = views / "v1"
    assert resolution["select"] == ("P-TAB", "f1", "v1", root, False, False)
    assert resolution["check"] == ([root / "a.csv", root / "b.csv"], entry, root)
    paths, loaded_entry, fact, passed_views = resolution["load"]
    assert (loaded_entry, fact, passed_views) == (entry, _facts()["f1"], views)
    assert paths == [root / "a.csv", root / "b.csv"]
    assert resolution["participations"] == evidence
    assert data == {"data": 1}
    assert meta == {"rows": 3, "view": "v1", "fact": "f1", "files": ["a.csv", "b.csv"]}


def test_load_real_reads_a_flat_view_from_the_flat_folder(tmp_path, resolution):
    evidence = _evidence(tmp_path, _facts(), _DATASETS, {})
    views = tmp_path / "views"
    (views / "flat").mkdir(parents=True)
    (views / "flat" / "v1.csv").write_text("a\n1\n")
    ex.load_real("P-TAB", "g", "C2a", evidence, views)
    assert resolution["select"] == ("P-TAB", "f1", "v1", views / "flat", False, True)
    assert resolution["check"][1] == {} and resolution["load"][1] == {}
    assert resolution["check"][2] == views / "flat"


def test_load_real_refuses_a_flat_view_that_is_not_built(tmp_path, resolution):
    evidence = _evidence(tmp_path, _facts(), _DATASETS, {})
    views = tmp_path / "views"
    (views / "flat").mkdir(parents=True)
    with pytest.raises(of.DataQualityFailure, match="^view v1 is not built locally$"):
        ex.load_real("P-TAB", "g", "C2a", evidence, views)
    assert "select" not in resolution


def test_load_real_marks_a_view_shared_by_several_facts(tmp_path, resolution):
    facts = _facts()
    facts["f9"] = {"independent_group": "z", "view": "v1"}
    evidence = _evidence(tmp_path, facts, _DATASETS + [{"id": "f9", "stratum": "C2a"}], {})
    views = tmp_path / "views"
    (views / "v1").mkdir(parents=True)
    ex.load_real("P-TAB", "g", "C2a", evidence, views)
    assert resolution["select"][4] is True


def test_load_real_refuses_an_unregistered_group(tmp_path, resolution):
    evidence = _evidence(tmp_path, _facts(), _DATASETS, {})
    with pytest.raises(of.InapplicableFailure, match="^group 'nope' is not a registered group$"):
        ex.load_real("P-TAB", "nope", "C2a", evidence, tmp_path)


def test_load_real_refuses_a_group_without_a_view_in_the_category(tmp_path, resolution):
    evidence = _evidence(tmp_path, _facts(), _DATASETS, {})
    message = "^no registered view for 'g' in 'C4'$"
    with pytest.raises(of.InapplicableFailure, match=message):
        ex.load_real("P-TAB", "g", "C4", evidence, tmp_path)


def test_load_real_turns_a_digest_mismatch_into_a_data_quality_failure(
    tmp_path, resolution, monkeypatch
):
    failure = ud.Failure("digest", "file a.csv differs from the manifest")

    def check(paths, entry, root):
        raise failure

    monkeypatch.setattr(ud, "check_files", check)
    evidence = _evidence(tmp_path, _facts(), _DATASETS, {})
    views = tmp_path / "views"
    (views / "v1").mkdir(parents=True)
    with pytest.raises(
        of.DataQualityFailure, match="^file a.csv differs from the manifest$"
    ) as info:
        ex.load_real("P-TAB", "g", "C2a", evidence, views)
    assert info.value.__cause__ is failure


def test_a_real_run_names_its_profile_when_the_profile_is_not_the_registered_one():
    bad = ex.ExecutionConfig(
        protocol="P-TAB",
        detector="zscore",
        mode="real",
        purpose="exploratory",
        groups=("g",),
        faults=0,
        budget=0.15,
        profile="small_source",
    )
    with pytest.raises(ValueError, match="budget 0.1 of its profile 'small_source'$"):
        ex.validate_config(bad)
