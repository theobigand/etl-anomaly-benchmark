"""Tests for the registry-driven protocol execution engine (P-TAB..P-NEST, synthetic only)."""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import obs_failures as of  # noqa: E402
import protocol_engine as pe  # noqa: E402
import rule_baselines as rb  # noqa: E402

from etl_benchmark.quality.ml import IsolationForestDetector  # noqa: E402
from etl_benchmark.quality.rules import ZScoreDetector  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("protocol", pe.PROTOCOLS)
def test_partition_units_produces_non_empty_disjoint_splits_for_every_protocol(protocol):
    data = pe.synthetic_fixture(protocol, seed=7)
    parts, summary = pe.partition_units(protocol, data)
    assert summary.protocol == protocol
    assert summary.unit == pe.PROTOCOL_UNITS[protocol]
    assert summary.train_units > 0 and summary.validation_units > 0 and summary.test_units > 0
    assert (
        summary.train_units + summary.validation_units + summary.test_units <= summary.total_units
    )
    if protocol == "P-TAB":
        assert set(parts["train"].index).isdisjoint(parts["test"].index)
    elif protocol == "P-SEQ":
        assert set(parts["train"]).isdisjoint(parts["test"])
        assert set(parts["train"]).isdisjoint(parts["validation"])
    elif protocol == "P-TS":
        assert summary.dropped_boundary_units >= 0
    elif protocol == "P-REL":
        assert parts["train"]["parent"].equals(parts["test"]["parent"])
        assert set(parts["train"]["child"].index).isdisjoint(parts["test"]["child"].index)


def test_partition_units_rejects_invalid_protocol_and_fractions():
    with pytest.raises(of.InapplicableFailure, match="unsupported protocol"):
        pe.partition_units("P-BAD", [])
    with pytest.raises(ValueError, match="sum to 1.0"):
        pe.partition_units("P-TAB", pd.DataFrame({"a": [1, 2]}), fractions=(0.5, 0.5, 0.5))
    with pytest.raises(ValueError, match="positive"):
        pe.partition_units("P-TAB", pd.DataFrame({"a": [1, 2]}), fractions=(1.0, 0.0, 0.0))


def test_typed_tab_featurizer_and_constraints_handle_categorical_only_tables():
    train = pd.DataFrame(
        {
            "num": [10.0, 20.0, 30.0, 40.0] * 5,
            "all_nan": [float("nan")] * 20,
            "flag": [True, False] * 10,
            "c": ["a", "b", "a", "b"] * 5,
        }
    )
    test = pd.DataFrame(
        {
            "num": [25.0, float("nan"), 999.0, 25.0],
            "all_nan": [float("nan")] * 4,
            "flag": [True, True, False, True],
            "c": ["a", "UNSEEN", None, "a"],
        }
    )
    ft = pe.TypedTabFeaturizer().fit(train)
    assert ft.numeric_cols == ["num", "all_nan"]
    assert ft.cat_cols == ["flag", "c"]
    assert ft.medians == {"num": 25.0, "all_nan": 0.0}
    assert ft.cat_freqs["c"] == {"a": 0.5, "b": 0.5}
    tx = ft.transform(test)
    assert list(tx.columns) == [
        "num__num",
        "num__all_nan",
        "cat_freq__flag",
        "cat_unseen__flag",
        "cat_freq__c",
        "cat_unseen__c",
        "meta__missing_count",
        "meta__duplicate_multiplicity",
    ]
    assert tx.loc["0", "num__num"] == 25.0 and tx.loc["1", "num__num"] == 25.0
    assert tx.loc["0", "num__all_nan"] == 0.0
    assert tx.loc["0", "cat_freq__c"] == 0.5 and tx.loc["0", "cat_unseen__c"] == 0.0
    assert tx.loc["1", "cat_freq__c"] == 0.0 and tx.loc["1", "cat_unseen__c"] == 1.0
    assert tx.loc["2", "cat_freq__c"] == 0.0 and tx.loc["2", "cat_unseen__c"] == 0.0
    assert tx.loc["2", "meta__missing_count"] == 2.0
    assert tx.loc["0", "meta__duplicate_multiplicity"] == 1.0
    assert tx.loc["1", "meta__duplicate_multiplicity"] == 0.0

    rules = pe.TabularConstraints(bounds_quantiles=(0.05, 0.95)).fit(train)
    assert rules.fitted is True
    assert "num" in rules.bounds and "all_nan" not in rules.bounds
    assert rules.non_null_cols == {"num", "flag", "c"}
    assert rules.allowed_cats["c"] == {"a", "b"}
    scores = rules.score(test)
    # Row 0&3: dup(+1); Row 1: null+unseen(2); Row 2: bounds+null(2)
    assert scores.to_dict() == {"0": 1.0, "1": 2.0, "2": 2.0, "3": 1.0}

    with pytest.raises(of.DataQualityFailure, match="at least one row"):
        pe.TypedTabFeaturizer().fit(pd.DataFrame())
    with pytest.raises(rb.RuleError, match="non-empty"):
        pe.TabularConstraints().fit(pd.DataFrame())
    with pytest.raises(rb.RuleError, match="must be fitted"):
        pe.TabularConstraints().score(test)


def test_relational_featurizer_handles_string_only_link_tables_and_quarantines_oracle_fk():
    data = pe.synthetic_fixture("P-REL", seed=3, variant="string_keys_only")
    ft_default = pe.RelationalFeaturizer().fit(data)
    df_default = ft_default.transform(data)
    assert list(df_default.columns) == [
        "rel__train_key_freq",
        "rel__batch_key_degree",
        "rel__key_missing",
    ]
    assert df_default.shape == (100, 3)

    ft_oracle = pe.RelationalFeaturizer(include_oracle_fk=True).fit(data)
    df_oracle = ft_oracle.transform(data)
    assert list(df_oracle.columns) == [
        "rel__train_key_freq",
        "rel__batch_key_degree",
        "rel__key_missing",
        "reference_present",
    ]
    assert df_oracle.loc["0", "reference_present"] == 0.0
    assert df_oracle.loc["5", "reference_present"] == 1.0

    # Numeric parent/child columns with NaN medians & duplicate parent keys
    num_tables = {
        "parent": pd.DataFrame(
            {
                "parent_id": ["p1", "p1", "p2"],
                "pw": [10.0, 99.0, 20.0],
                "p_nan": [float("nan")] * 3,
                "p_flag": [True, False, True],
            }
        ),
        "child": pd.DataFrame(
            {
                "parent_id": ["p1", "p2", None],
                "qty": [2.0, float("nan"), 6.0],
                "c_nan": [float("nan")] * 3,
                "c_flag": [True, False, True],
            }
        ),
    }
    ft_num = pe.RelationalFeaturizer().fit(num_tables)
    assert ft_num.child_num_cols == ["qty", "c_nan"]
    assert ft_num.parent_num_cols == ["pw", "p_nan"]
    assert ft_num.child_medians == {"qty": 4.0, "c_nan": 0.0}
    assert ft_num.parent_medians == {"pw": 20.0, "p_nan": 0.0}
    out = ft_num.transform(num_tables)
    assert list(out.columns) == [
        "child__qty",
        "child__c_nan",
        "rel__train_key_freq",
        "rel__batch_key_degree",
        "rel__key_missing",
        "parent__pw",
        "parent__p_nan",
    ]
    assert out.loc["0", "parent__pw"] == 10.0
    assert out.loc["1", "child__qty"] == 4.0
    assert out.loc["2", "rel__key_missing"] == 1.0 and out.loc["2", "parent__pw"] == 20.0

    with pytest.raises(of.DataQualityFailure, match="key column"):
        pe.RelationalFeaturizer(key="missing").fit(data)
    with pytest.raises(of.DataQualityFailure, match="key column"):
        pe.RelationalFeaturizer().fit(
            {"parent": pd.DataFrame({"other": [1]}), "child": data["child"]}
        )


@pytest.mark.parametrize("protocol", pe.PROTOCOLS)
def test_evaluate_synthetic_runs_learned_detector_end_to_end(protocol):
    res = pe.evaluate_synthetic(
        protocol, lambda: IsolationForestDetector(random_state=0), seed=4, faults=2, budget=0.20
    )
    assert res["synthetic"] is True
    assert all(res["checks"].values())
    assert 0.0 <= res["recall_at_k"] <= res["max_recall"]


@pytest.mark.parametrize("protocol", ("P-TAB", "P-SEQ", "P-REL", "P-NEST"))
def test_evaluate_synthetic_runs_constraint_baselines_and_edge_variants(protocol):
    res = pe.evaluate_synthetic(protocol, seed=2, faults=2, budget=0.25, use_rule_baseline=True)
    assert all(res["checks"].values())
    assert res["recall_at_k"] > 0.0


def test_evaluate_synthetic_supports_categorical_c2a_and_string_link_c5_variants():
    cat = pe.evaluate_synthetic(
        "P-TAB",
        lambda: IsolationForestDetector(random_state=0),
        seed=5,
        faults=2,
        budget=0.25,
        variant="categorical_only",
    )
    assert all(cat["checks"].values())
    rel_s = pe.evaluate_synthetic(
        "P-REL",
        lambda: IsolationForestDetector(random_state=0),
        seed=5,
        faults=2,
        budget=0.25,
        variant="string_keys_only",
    )
    assert all(rel_s["checks"].values())
    cat_rule = pe.evaluate_synthetic(
        "P-TAB", seed=5, faults=2, budget=0.25, variant="categorical_only", use_rule_baseline=True
    )
    assert cat_rule["recall_at_k"] > 0.0


def test_evaluate_synthetic_validates_preconditions_and_refuses_bad_arguments():
    with pytest.raises(of.DataQualityFailure):
        pe.evaluate_synthetic("P-TAB", ZScoreDetector, faults=0)
    with pytest.raises(ValueError, match="make_detector"):
        pe.evaluate_synthetic("P-TAB")
    with pytest.raises(of.InapplicableFailure, match="constraint rule"):
        pe.evaluate_synthetic("P-TS", use_rule_baseline=True)


def test_plan_partitions_and_authorization_gate_fail_closed(tmp_path):
    assert pe.plan_partitions("P-NEST", 1000) == {
        "non_empty": True,
        "protocol": "P-NEST",
        "test": 150,
        "total_units": 1000,
        "train": 700,
        "unit": "nested_path",
        "validation": 150,
    }
    assert pe.plan_partitions("P-TS", 1000, window=10) == {
        "non_empty": True,
        "protocol": "P-TS",
        "test": 13,
        "total_units": 1000,
        "train": 70,
        "unit": "time_window",
        "validation": 15,
    }
    assert pe.plan_partitions("P-TS", 15, window=10) == {
        "non_empty": False,
        "protocol": "P-TS",
        "test": 0,
        "total_units": 15,
        "train": 0,
        "unit": "time_window",
        "validation": 0,
    }
    assert pe.plan_partitions("P-TAB", 0) == {
        "non_empty": False,
        "protocol": "P-TAB",
        "test": 0,
        "total_units": 0,
        "train": 0,
        "unit": "row",
        "validation": 0,
    }
    with pytest.raises(of.InapplicableFailure, match="unsupported protocol"):
        pe.plan_partitions("P-NOPE", 100)
    with pytest.raises(of.InapplicableFailure, match="unsupported protocol"):
        pe.check_unit_authorization(None, "P-NOPE", ["g1"])

    # Default scientific freeze blocks real-view execution
    with pytest.raises(PermissionError, match="scientific freeze is active"):
        pe.check_unit_authorization(None, "P-TAB", ["g1"])
    # Unapproved unit blocked even if freeze is lifted
    with pytest.raises(PermissionError, match="S03 amendment approval"):
        pe.check_unit_authorization(None, "P-NEST", ["g1"], freeze_active=False)
    # Missing authorization file blocked
    with pytest.raises(PermissionError, match="--authorization"):
        pe.check_unit_authorization(
            None, "P-NEST", ["g1"], approved_units=frozenset({"nested_path"}), freeze_active=False
        )
    with pytest.raises(PermissionError, match="--authorization"):
        pe.check_unit_authorization(
            tmp_path / "absent.json",
            "P-NEST",
            ["g1"],
            approved_units=frozenset({"nested_path"}),
            freeze_active=False,
        )
    auth = tmp_path / "auth.json"
    auth.write_text(json.dumps({"protocol": "P-TAB", "unit": "row", "groups": ["g1"]}))
    with pytest.raises(PermissionError, match="authorization covers P-TAB/row"):
        pe.check_unit_authorization(
            auth, "P-NEST", ["g1"], approved_units=frozenset({"nested_path"}), freeze_active=False
        )
    with pytest.raises(PermissionError, match="not covered by authorization: \\['g2'\\]"):
        pe.check_unit_authorization(
            auth, "P-TAB", ["g1", "g2"], approved_units=frozenset({"row"}), freeze_active=False
        )
    # Matching authorization + approved unit + lifted freeze succeeds
    pe.check_unit_authorization(
        auth, "P-TAB", ["g1"], approved_units=frozenset({"row"}), freeze_active=False
    )


def test_cli_plan_synthetic_check_and_run_refusal_and_parser_defaults(capsys):
    args = pe.build_parser().parse_args(["plan"])
    assert (
        args.command,
        args.protocol,
        args.units,
        args.seed,
        args.authorization,
        args.groups,
    ) == (
        "plan",
        "P-TAB",
        1000,
        0,
        None,
        [],
    )
    assert pe.main(["plan", "--protocol", "P-REL", "--units", "2000"]) == 0
    raw_plan = capsys.readouterr().out
    out = json.loads(raw_plan)
    assert raw_plan == json.dumps(out, indent=1, sort_keys=True) + "\n"
    assert out == {
        "non_empty": True,
        "protocol": "P-REL",
        "test": 300,
        "total_units": 2000,
        "train": 1400,
        "unit": "relationship",
        "validation": 300,
    }
    assert pe.main(["synthetic-check", "--seed", "1"]) == 0
    raw_syn = capsys.readouterr().out
    syn = json.loads(raw_syn)
    assert raw_syn == json.dumps(syn, indent=1, sort_keys=True) + "\n"
    assert syn["synthetic"] is True
    assert [r["protocol"] for r in syn["results"]] == list(pe.PROTOCOLS)
    for r in syn["results"]:
        assert r["synthetic"] is True and r["positives"] == 2 and r["units_scored"] > 0
        assert r["checks"] == {
            "deterministic": True,
            "fault_count": True,
            "injection_effective": True,
            "input_unmodified": True,
            "non_empty_partitions": True,
            "truth_inside_test_units": True,
        }
    assert pe.main(["run", "--protocol", "P-TAB", "--groups", "g1"]) == 2
    with pytest.raises(of.InapplicableFailure, match="unsupported protocol"):
        pe._featurize_protocol("P-NOPE", None, None)
    with pytest.raises(of.InapplicableFailure, match="unsupported protocol"):
        pe._inject_test("P-NOPE", None, 1, 0)


def test_protocol_engine_contains_no_registry_dataset_names():
    registry = ROOT / "verification/evidence/dataset_registry_v2"
    facts = json.loads((registry / "readiness_facts.json").read_text())["facts"]
    names = {
        n
        for f in facts.values()
        for n in (f.get("independent_group"), f.get("view"))
        if n and len(n) > 6
    }
    tree = ast.parse((ROOT / "research/protocol_engine.py").read_text())
    literals = {
        n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
    }
    assert sorted(literals & names) == []


def test_synthetic_fixture_schemas_shapes_and_determinism():
    tab_def = pe.synthetic_fixture("P-TAB", seed=3)
    assert list(tab_def.columns) == ["amount", "category"] and len(tab_def) == 100
    assert set(tab_def["category"]) <= {"A", "B"}
    assert tab_def["amount"].between(1.0, 100.0).all()
    assert tab_def.equals(pe.synthetic_fixture("P-TAB", seed=3))
    assert not tab_def.equals(pe.synthetic_fixture("P-TAB", seed=4))

    tab_cat = pe.synthetic_fixture("P-TAB", seed=3, variant="categorical_only")
    assert list(tab_cat.columns) == ["country", "tier", "channel"] and len(tab_cat) == 100
    assert set(tab_cat["country"]) <= {"FR", "DE", "ES", "IT"}
    assert set(tab_cat["tier"]) <= {"basic", "plus", "pro"}
    assert set(tab_cat["channel"]) <= {"web", "api", "batch", "cli"}

    ts = pe.synthetic_fixture("P-TS", seed=3)
    assert list(ts.columns) == ["s0", "s1"] and len(ts) == 24 * pe.ur.WINDOW
    assert ts["s1"].mean() > ts["s0"].mean() + 2.0

    rel = pe.synthetic_fixture("P-REL", seed=3)
    assert (
        list(rel["parent"].columns) == ["parent_id", "parent_weight"] and len(rel["parent"]) == 20
    )
    assert list(rel["child"].columns) == ["parent_id", "qty"] and len(rel["child"]) == 100
    assert rel["child"]["parent_id"].iloc[:2].tolist() == [90, 91]
    assert rel["parent"]["parent_weight"].between(1.0, 50.0).all()
    assert rel["child"]["qty"].between(1.0, 10.0).all()

    rel_s = pe.synthetic_fixture("P-REL", seed=3, variant="string_keys_only")
    assert list(rel_s["parent"].columns) == ["parent_id"] and len(rel_s["parent"]) == 20
    assert rel_s["parent"]["parent_id"].iloc[0] == "P01"
    assert rel_s["parent"]["parent_id"].iloc[-1] == "P20"
    assert rel_s["child"]["parent_id"].iloc[:2].tolist() == ["P98", "P99"]
    assert set(rel_s["child"]["role"]) <= {"a", "b"}


def test_partition_units_exact_counts_copies_and_boundary_dropping():
    # P-TS boundary dropping on 250 rows (25 windows, window=10)
    ts = pd.DataFrame({"s0": range(250), "s1": range(250)})
    parts, summary = pe.partition_units("P-TS", ts, fractions=(0.70, 0.15, 0.15), window=10)
    assert summary == pe.PartitionSummary(
        protocol="P-TS",
        unit="time_window",
        total_units=50,
        train_units=34,
        validation_units=6,
        test_units=6,
        dropped_boundary_units=4,
    )
    assert (
        len(parts["train"]) == 170 and len(parts["validation"]) == 30 and len(parts["test"]) == 30
    )

    # P-TAB, P-SEQ, P-REL, P-NEST copy isolation & exact unit conservation
    tab = pd.DataFrame({"a": range(40)})
    p_tab, s_tab = pe.partition_units("P-TAB", tab)
    assert s_tab.train_units + s_tab.validation_units + s_tab.test_units == 40
    p_tab["train"].iloc[0, 0] = -999
    assert tab.iloc[0, 0] == 0

    seq = {f"c{i}": ["a", "b"] for i in range(40)}
    p_seq, s_seq = pe.partition_units("P-SEQ", seq)
    assert s_seq.train_units + s_seq.validation_units + s_seq.test_units == 40
    next(iter(p_seq["train"].values())).append("mut")
    assert all(len(v) == 2 for v in seq.values())

    nest = [{"id": i, "x": {"y": i}} for i in range(40)]
    p_nest, s_nest = pe.partition_units("P-NEST", nest)
    assert s_nest.train_units + s_nest.validation_units + s_nest.test_units == 40
    p_nest["train"][0]["x"]["y"] = -1
    assert all(d["x"]["y"] >= 0 for d in nest)


def test_tabular_constraints_lower_bound_missing_columns_and_evaluate_failure_path(monkeypatch):
    train = pd.DataFrame({"x": [10.0, 20.0, 30.0, 40.0] * 5, "const": [5.0] * 20, "c": ["a"] * 20})
    rules = pe.TabularConstraints().fit(train)
    assert "x" in rules.bounds and "const" not in rules.bounds
    # Lower-bound violation + subset of columns present in test
    test = pd.DataFrame({"x": [-5.0, 25.0]})
    scores = rules.score(test)
    assert scores.to_dict() == {"0": 1.0, "1": 0.0}

    # Verify evaluate_synthetic raises ProcessingFailure when any contract check fails
    monkeypatch.setattr(pe.us, "recall_at_k", lambda _a, _t: 0.5)
    res = pe.evaluate_synthetic("P-TAB", ZScoreDetector, seed=1, faults=2, budget=0.2)
    assert set(res) == {
        "protocol",
        "unit",
        "variant",
        "synthetic",
        "partitions",
        "units_scored",
        "positives",
        "k",
        "recall_at_k",
        "max_recall",
        "checks",
        "metrics",
        "detector_audit",
    }
    assert res["protocol"] == "P-TAB" and res["unit"] == "row" and res["variant"] == "default"
    assert res["recall_at_k"] == 0.5 and res["positives"] == 2
    assert pe.plan_partitions("P-TAB", 1)["non_empty"] is False

    # Force a failing check (wrong truth count) -> ProcessingFailure
    monkeypatch.setattr(pe, "_inject_test", lambda _p, td, _f, _s, _path=None, *_extra: (td, ["0"]))
    with pytest.raises(of.ProcessingFailure, match="fault_count"):
        pe.evaluate_synthetic("P-TAB", ZScoreDetector, seed=1, faults=2, budget=0.2)


def test_featurizer_numeric_coercion_degrees_plan_boundaries_and_cli_parsing(tmp_path):
    # TypedTabFeaturizer numeric coercion + bool category frequency
    train = pd.DataFrame({"x": [1.0, 3.0, 5.0, 7.0], "b": [True, True, False, False]})
    test = pd.DataFrame({"x": ["not_num", "3.0"], "b": [True, False]})
    ft = pe.TypedTabFeaturizer().fit(train)
    tx = ft.transform(test)
    assert tx.loc["0", "num__x"] == 4.0 and tx.loc["1", "num__x"] == 3.0
    assert tx.loc["0", "cat_freq__b"] == 0.5 and tx.loc["0", "cat_unseen__b"] == 0.0

    # TabularConstraints: coerced non-numeric ignored for bounds, missing cols skipped, None dup
    rules = pe.TabularConstraints().fit(train)
    assert rules.bounds_quantiles == (0.001, 0.999)
    assert rules.score(pd.DataFrame({"x": ["bad", 4.0]})).to_dict() == {"0": 0.0, "1": 0.0}
    none_dup = pd.DataFrame({"x": [None, None], "b": [True, True]})
    # Both rows have null x (+1) and are identical duplicates (+1) -> 2.0
    assert rules.score(none_dup).to_dict() == {"0": 2.0, "1": 2.0}

    # RelationalFeaturizer: exact train_key_freq, batch_key_degree, unseen key median, empty child
    rf_init = pe.RelationalFeaturizer(key="k", include_oracle_fk=True)
    assert rf_init.key == "k" and rf_init.include_oracle_fk is True
    parent = pd.DataFrame({"k": ["a", "b"], "pw": [10.0, 30.0]})
    child_train = pd.DataFrame({"k": ["a", "a", "b", "missing"], "qty": [2.0, 2.0, 4.0, 6.0]})
    child_test = pd.DataFrame({"k": ["a", "a", "b", "missing"], "qty": ["bad", 2.0, 4.0, 6.0]})
    rf_fit = pe.RelationalFeaturizer(key="k", include_oracle_fk=True).fit(
        {"parent": parent, "child": child_train}
    )
    out = rf_fit.transform({"parent": parent, "child": child_test})
    assert out["rel__train_key_freq"].tolist() == [0.5, 0.5, 0.25, 0.25]
    assert out["rel__batch_key_degree"].tolist() == [2.0, 2.0, 1.0, 1.0]
    assert out["parent__pw"].tolist() == [10.0, 10.0, 30.0, 20.0]
    assert out["child__qty"].tolist() == [3.0, 2.0, 4.0, 6.0]
    assert out["reference_present"].tolist() == [1.0, 1.0, 1.0, 0.0]
    empty_fit = pe.RelationalFeaturizer(key="k").fit(
        {"parent": parent, "child": pd.DataFrame({"k": pd.Series([], dtype=str)})}
    )
    assert empty_fit.train_key_freq == {}

    # plan_partitions exact P-TS boundary cases & negative units
    assert pe.plan_partitions("P-TS", 100, window=10) == {
        "non_empty": False,
        "protocol": "P-TS",
        "test": 0,
        "total_units": 100,
        "train": 7,
        "unit": "time_window",
        "validation": 1,
    }
    assert pe.plan_partitions("P-TS", 200, window=10) == {
        "non_empty": True,
        "protocol": "P-TS",
        "test": 1,
        "total_units": 200,
        "train": 14,
        "unit": "time_window",
        "validation": 3,
    }
    assert pe.plan_partitions("P-TAB", -5)["non_empty"] is False

    # _inject_test categorical_only sets exact "__INVALID_CODE__" token
    cat_df = pd.DataFrame({"country": ["FR", "DE", "ES", "IT"], "tier": ["a", "b", "c", "d"]})
    inj, truth = pe._inject_test("P-TAB", cat_df, faults=1, seed=0)
    assert len(truth) == 1
    assert inj.loc[int(truth[0]), "country"] == "__INVALID_CODE__"

    # synthetic_fixture P-SEQ & P-NEST determinism and shapes
    seq1 = pe.synthetic_fixture("P-SEQ", seed=2)
    assert seq1 == pe.synthetic_fixture("P-SEQ", seed=2) and len(seq1) > 10
    nest1 = pe.synthetic_fixture("P-NEST", seed=2)
    assert nest1 == pe.synthetic_fixture("P-NEST", seed=2) and len(nest1) > 10

    # evaluate_synthetic with faults=1 boundary and exact k / max_recall
    one = pe.evaluate_synthetic("P-TAB", ZScoreDetector, seed=0, faults=1, budget=0.2)
    assert one["positives"] == 1 and one["k"] == pe.us.alert_count(one["units_scored"], 0.2)
    assert one["max_recall"] == pe.us.max_recall(one["k"], 1)

    # build_parser explicit CLI flags
    auth = tmp_path / "a.json"
    parsed = pe.build_parser().parse_args(
        [
            "run",
            "--protocol",
            "P-TS",
            "--units",
            "500",
            "--seed",
            "9",
            "--authorization",
            str(auth),
            "--groups",
            "g1",
            "g2",
        ]
    )
    assert (
        parsed.command,
        parsed.protocol,
        parsed.units,
        parsed.seed,
        parsed.authorization,
        parsed.groups,
    ) == ("run", "P-TS", 500, 9, auth, ["g1", "g2"])


def test_init_defaults_delimiter_boundaries_index_preservation_and_inject_mechanics():
    # Exact __init__ defaults
    tf = pe.TypedTabFeaturizer()
    assert (tf.numeric_cols, tf.cat_cols, tf.medians, tf.cat_freqs) == ([], [], {}, {})
    tc = pe.TabularConstraints()
    assert (tc.bounds, tc.allowed_cats, tc.non_null_cols, tc.fitted) == ({}, {}, set(), False)
    rf = pe.RelationalFeaturizer()
    assert (
        rf.key,
        rf.include_oracle_fk,
        rf.child_num_cols,
        rf.parent_num_cols,
        rf.train_key_freq,
        rf.child_medians,
        rf.parent_medians,
    ) == ("parent_id", False, [], [], {}, {}, {})

    # Delimiter isolation ("ab","c") vs ("a","bc") must not collide, and index is preserved
    df_sep = pd.DataFrame({"a": ["ab", "a"], "b": ["c", "bc"]}, index=["row_x", "row_y"])
    tf_sep = pe.TypedTabFeaturizer().fit(df_sep)
    tx_sep = tf_sep.transform(df_sep)
    assert list(tx_sep.index) == ["row_x", "row_y"]
    assert tx_sep["meta__duplicate_multiplicity"].tolist() == [0.0, 0.0]

    tc_sep = pe.TabularConstraints().fit(df_sep)
    sc_sep = tc_sep.score(df_sep)
    assert list(sc_sep.index) == ["row_x", "row_y"] and sc_sep.tolist() == [0.0, 0.0]

    # Exact bound equality (val == lo and val == hi are NOT violations; < lo and > hi ARE)
    train_b = pd.DataFrame({"x": [0.0, 10.0]})
    tc_b = pe.TabularConstraints(bounds_quantiles=(0.0, 1.0)).fit(train_b)
    assert tc_b.bounds["x"] == (0.0, 10.0)
    sc_b = tc_b.score(pd.DataFrame({"x": [-0.01, 0.0, 5.0, 10.0, 10.01]}))
    assert sc_b.tolist() == [1.0, 0.0, 0.0, 0.0, 1.0]

    # Exact _inject_test mechanics (scale 10x, level shift +6.0, sequence swap)
    tab = pd.DataFrame({"amount": [2.0, 3.0, 4.0, 5.0]}, index=[10, 20, 30, 40])
    tab_inj, tab_truth = pe._inject_test("P-TAB", tab, faults=1, seed=0)
    assert list(tab_inj.index) == [10, 20, 30, 40]
    t_idx = int(tab_truth[0])
    assert tab_inj.loc[t_idx, "amount"] == pytest.approx(tab.loc[t_idx, "amount"] * 10.0)

    ts = pd.DataFrame({"s0": [0.0] * 30, "s1": [1.0] * 30})
    ts_inj, ts_truth = pe._inject_test("P-TS", ts, faults=1, seed=0)
    hit = ts_truth[0].split("'")[1]
    other = "s1" if hit == "s0" else "s0"
    assert len(ts_truth) == 1
    assert (ts_inj[hit] - ts[hit]).max() == pytest.approx(
        6.0
    )  # constant series: spread falls back to 1
    assert (ts_inj[other] == ts[other]).all()

    seq = {"c0": ["a", "b", "c", "d"], "c1": ["a", "b", "c", "d"]}
    seq_inj, seq_truth = pe._inject_test("P-SEQ", seq, faults=1, seed=1)
    assert seq_truth == ["c0"] or seq_truth == ["c1"]
    assert seq_inj[seq_truth[0]] != seq[seq_truth[0]]

    # Partition index ordering and non-overlap in P-TS (chronological boundaries)
    ts_chron = pd.DataFrame({"s0": range(250)})
    p_ts, _ = pe.partition_units("P-TS", ts_chron, window=10)
    assert p_ts["train"]["s0"].max() < p_ts["validation"]["s0"].min()
    assert p_ts["validation"]["s0"].max() < p_ts["test"]["s0"].min()

    # Exact default budget / seed / faults in evaluate_synthetic
    default_res = pe.evaluate_synthetic("P-TAB", ZScoreDetector)
    assert default_res["positives"] == 2 and default_res["variant"] == "default"
    assert default_res["k"] == pe.us.alert_count(default_res["units_scored"], 0.15)


def test_parser_choices_unit_mismatch_partition_rel_val_and_main_run_ok(tmp_path, monkeypatch):
    # Invalid choices rejected by build_parser
    with pytest.raises(SystemExit):
        pe.build_parser().parse_args(["bad-cmd"])
    with pytest.raises(SystemExit):
        pe.build_parser().parse_args(["plan", "--protocol", "P-BAD"])

    # Authorization unit mismatch when protocol matches (kills or -> and)
    auth = tmp_path / "auth.json"
    auth.write_text(json.dumps({"protocol": "P-TAB", "unit": "wrong_unit", "groups": ["g1"]}))
    with pytest.raises(PermissionError, match="authorization covers P-TAB/wrong_unit"):
        pe.check_unit_authorization(
            auth, "P-TAB", ["g1"], approved_units=frozenset({"row"}), freeze_active=False
        )

    # P-REL partition_units validation split disjoint from train & test and parent copied
    rel = pe.synthetic_fixture("P-REL", seed=2)
    p_rel, s_rel = pe.partition_units("P-REL", rel)
    assert s_rel == pe.PartitionSummary(
        protocol="P-REL",
        unit="relationship",
        total_units=100,
        train_units=len(p_rel["train"]["child"]),
        validation_units=len(p_rel["validation"]["child"]),
        test_units=len(p_rel["test"]["child"]),
        dropped_boundary_units=0,
    )
    assert s_rel.train_units + s_rel.validation_units + s_rel.test_units == 100
    val_idx = set(p_rel["validation"]["child"].index)
    assert val_idx.isdisjoint(p_rel["train"]["child"].index)
    assert val_idx.isdisjoint(p_rel["test"]["child"].index)
    assert p_rel["validation"]["parent"].equals(rel["parent"])

    # Exact partitions dict on evaluate_synthetic & main(["run", ...]) == 0 when authorized
    res = pe.evaluate_synthetic("P-TAB", ZScoreDetector, seed=1, faults=2, budget=0.2)
    _, expected_summary = pe.partition_units("P-TAB", pe.synthetic_fixture("P-TAB", seed=1))
    assert res["partitions"] == {
        "dropped_boundary_units": 0,
        "protocol": "P-TAB",
        "test_units": expected_summary.test_units,
        "total_units": 100,
        "train_units": expected_summary.train_units,
        "unit": "row",
        "validation_units": expected_summary.validation_units,
    }
    assert res["units_scored"] == expected_summary.test_units
    # run is a real execution request: with the freeze active it is refused, never a silent success
    assert pe.main(["run", "--protocol", "P-REL", "--groups", "g1", "g2"]) == 2

    # fit() returns self, validation disjointness, copy isolation on P-REL parent, and nullable col
    t_df = pd.DataFrame({"x": [1.0, 2.0, None, 4.0], "c": ["a", "b", "a", "b"]})
    tf_obj = pe.TypedTabFeaturizer()
    assert tf_obj.fit(t_df) is tf_obj
    tc_obj = pe.TabularConstraints()
    assert tc_obj.fit(t_df) is tc_obj
    assert "x" not in tc_obj.non_null_cols and "c" in tc_obj.non_null_cols
    # Missing trained columns in test frame are safely skipped
    assert tc_obj.score(pd.DataFrame({"unrelated": [1, 2]})).tolist() == [0.0, 0.0]

    rf_obj = pe.RelationalFeaturizer()
    assert rf_obj.fit(rel) is rf_obj
    p_rel["train"]["parent"].iloc[0, 1] = -999.0
    assert rel["parent"].iloc[0, 1] >= 1.0

    # P-TAB and P-NEST validation disjointness
    p_tab, _ = pe.partition_units("P-TAB", pe.synthetic_fixture("P-TAB", seed=0))
    assert set(p_tab["validation"].index).isdisjoint(p_tab["train"].index)
    assert set(p_tab["validation"].index).isdisjoint(p_tab["test"].index)
    assert p_tab["train"].shape[1] == 2 and p_tab["validation"].shape[1] == 2

    # Exact RNG contract for synthetic_fixture (kills parameter/range/size mutations)
    import numpy as np

    r0 = np.random.default_rng(3)
    exp_cat = pd.DataFrame(
        {
            "country": r0.choice(["FR", "DE", "ES", "IT"], size=100),
            "tier": r0.choice(["basic", "plus", "pro"], size=100),
            "channel": r0.choice(["web", "api", "batch", "cli"], size=100),
        }
    )
    assert pe.synthetic_fixture("P-TAB", seed=3, variant="categorical_only").equals(exp_cat)

    r1 = np.random.default_rng(3)
    exp_tab = pd.DataFrame(
        {"amount": r1.uniform(1, 100, size=100), "category": r1.choice(["A", "B"], size=100)}
    )
    assert pe.synthetic_fixture("P-TAB", seed=3).equals(exp_tab)

    r2 = np.random.default_rng(3)
    exp_ts = pd.DataFrame(
        {"s0": r2.normal(0, 1, 24 * pe.ur.WINDOW), "s1": r2.normal(5, 1, 24 * pe.ur.WINDOW)}
    )
    assert pe.synthetic_fixture("P-TS", seed=3).equals(exp_ts)

    r3 = np.random.default_rng(3)
    exp_pw = r3.uniform(1, 50, size=20)
    exp_refs = r3.integers(1, 21, size=100)
    exp_refs[:2] = [90, 91]
    exp_qty = r3.uniform(1, 10, size=100)
    got_rel = pe.synthetic_fixture("P-REL", seed=3)
    assert np.allclose(got_rel["parent"]["parent_weight"].to_numpy(), exp_pw)
    assert np.array_equal(got_rel["child"]["parent_id"].to_numpy(), exp_refs)
    assert np.allclose(got_rel["child"]["qty"].to_numpy(), exp_qty)

    r4 = np.random.default_rng(3)
    exp_srefs = [f"P{int(i):02d}" for i in r4.integers(1, 21, size=100)]
    exp_srefs[:2] = ["P98", "P99"]
    exp_roles = r4.choice(["a", "b"], 100)
    got_rels = pe.synthetic_fixture("P-REL", seed=3, variant="string_keys_only")
    assert got_rels["child"]["parent_id"].tolist() == exp_srefs
    assert got_rels["child"]["role"].tolist() == exp_roles.tolist()

    # Non-deterministic injection & truth outside test units fail evaluate_synthetic
    calls = {"n": 0}

    def nondet(_p, td, _f, _s, _path=None, *_extra):
        calls["n"] += 1
        return td.copy(), [str(td.index[0]), str(td.index[calls["n"]])]

    monkeypatch.setattr(pe, "_inject_test", nondet)
    with pytest.raises(of.ProcessingFailure, match="deterministic"):
        pe.evaluate_synthetic("P-TAB", ZScoreDetector, seed=1, faults=2, budget=0.2)

    def mutating_inject(_p, td, _f, _s, _path=None, *_extra):
        td.iloc[0, 0] = -999.0
        return td, [str(td.index[0]), str(td.index[1])]

    monkeypatch.setattr(pe, "_inject_test", mutating_inject)
    with pytest.raises(of.ProcessingFailure, match="input_unmodified"):
        pe.evaluate_synthetic("P-TAB", ZScoreDetector, seed=1, faults=2, budget=0.2)

    monkeypatch.setattr(
        pe,
        "_inject_test",
        lambda _p, td, _f, _s, _path=None, *_extra: (td.copy(), ["bad1", "bad2"]),
    )
    with pytest.raises(of.ProcessingFailure, match="truth_inside_test_units"):
        pe.evaluate_synthetic("P-TAB", ZScoreDetector, seed=1, faults=2, budget=0.2)


def test_rule_sets_dispatch_to_their_own_scorer_with_the_fit_part_and_injected_rows():
    fit = pd.DataFrame({"a": [1.0, 2.0, 3.0, 4.0], "b": ["x", "y", "x", "y"]})
    injected = pd.DataFrame({"a": [2.0, 2.0, 900.0], "b": ["y", "y", "zz"]}, index=[5, 6, 7])
    # duplicate_batch compares within the scored rows, duplicate_history with the fit rows
    batch = pe._tabular_rule_scores("duplicate_batch", fit, injected, None)
    history = pe._tabular_rule_scores("duplicate_history", fit, injected, None)
    assert batch["5"] == batch["6"] > batch["7"]
    assert history["5"] == history["6"] > history["7"] and batch.tolist() != history.tolist()
    rules = pe._tabular_rule_scores("train_constraints", fit, injected, None)
    assert rules.tolist() == pe.TabularConstraints().fit(fit).score(injected).tolist()
    generic = pe._tabular_rule_scores("ge_generic", fit, injected, None)
    assert generic.index.tolist() == ["5", "6", "7"] and generic["7"] > generic["5"]


def test_wrong_parent_points_each_chosen_row_at_the_next_existing_parent():
    data = {
        "parent": pd.DataFrame({"parent_id": [30, 10, 20, 10]}),
        "child": pd.DataFrame({"parent_id": [10, 20, 30, 99], "v": [1, 2, 3, 4]}),
    }
    out, rows = pe._inject_wrong_parent(data, 3, 0)
    assert out["child"]["parent_id"].tolist() == [20, 30, 10, 99]
    assert rows == ["0", "1", "2"] and out["child"]["v"].tolist() == [1, 2, 3, 4]
    assert data["child"]["parent_id"].tolist() == [10, 20, 30, 99]
    assert out["parent"] is not data["parent"] and out["parent"].equals(data["parent"])
    one, picked = pe._inject_wrong_parent(data, 1, 0)
    assert len(picked) == 1 and (one["child"]["parent_id"] != data["child"]["parent_id"]).sum() == 1
    for bad, faults in ((data, 4), ({**data, "parent": data["parent"].iloc[[1, 3]]}, 1)):
        with pytest.raises(of.InapplicableFailure, match="two parents and enough resolving rows"):
            pe._inject_wrong_parent(bad, faults, 0)
    two = {**data, "parent": pd.DataFrame({"parent_id": [10, 20]})}
    assert pe._inject_wrong_parent(two, 2, 0)[0]["child"]["parent_id"].tolist() == [20, 10, 30, 99]
