"""The four conditions of the rules-versus-models comparison: operators, representations, rules."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import campaign_runner as cr  # noqa: E402
import domain_rules as dru  # noqa: E402
import injection_rows as ir  # noqa: E402
import obs_failures as of  # noqa: E402
import protocol_engine as pe  # noqa: E402
import representations as rep  # noqa: E402
import unit_executor as ue  # noqa: E402


def table(rows=600, seed=0):
    rng = np.random.default_rng(seed)
    low = rng.uniform(0, 50, rows)
    return pd.DataFrame(
        {
            "id": [f"K{i:05d}" for i in range(rows)],
            "country": rng.choice(["FR", "DE", "ES", "IT"], rows),
            "low": low,
            "high": low + rng.uniform(1, 20, rows),
            "amount": rng.uniform(1, 100, rows),
        }
    )


# ---- fault operators on text cells -------------------------------------------------------------


@pytest.mark.parametrize("operator", [ir.invalid_category, ir.malformed_format])
def test_a_text_operator_changes_only_the_named_rows_and_is_deterministic(operator):
    data = table()
    before = data.copy()
    out, rows = operator(data, 5, 12)
    assert data.equals(before)
    assert len(set(rows)) == 12
    changed = (out.ne(data)).any(axis=1)
    assert set(data.index[changed]) == set(rows)
    out2, rows2 = operator(data, 5, 12)
    assert out.equals(out2) and rows == rows2
    assert not out.equals(operator(data, 6, 12)[0])


def test_an_invalid_category_is_a_code_the_column_never_held():
    data = table()
    out, rows = ir.invalid_category(data, 1, 20)
    for row in rows:
        column = [c for c in data.columns if out.loc[row, c] != data.loc[row, c]]
        assert len(column) == 1 and str(out.loc[row, column[0]]).startswith("ERR_")
        assert out.loc[row, column[0]] not in set(data[column[0]])


def test_a_malformed_format_keeps_the_length_and_breaks_the_pattern():
    data = table()
    out, rows = ir.malformed_format(data, 2, 20)
    for row in rows:
        column = [c for c in data.columns if out.loc[row, c] != data.loc[row, c]]
        old, new = str(data.loc[row, column[0]]), str(out.loc[row, column[0]])
        assert len(old) == len(new) and "#" in new and rep.pattern(old) != rep.pattern(new)


def test_text_operators_refuse_a_table_without_text_and_too_many_faults():
    numeric = pd.DataFrame({"a": [1.0, 2.0, 3.0], "b": [3.0, 2.0, 1.0]})
    with pytest.raises(ValueError, match="no text"):
        ir.invalid_category(numeric, 0, 1)
    with pytest.raises(ValueError, match="count"):
        ir.malformed_format(table(rows=10), 0, 11)
    with pytest.raises(of.InapplicableFailure, match="no text"):
        pe._inject_test("P-TAB", numeric, 1, 0, operator="invalid_category")


def test_the_engine_lists_the_two_text_operators_without_a_severity():
    for name in ("invalid_category", "malformed_format"):
        assert name in pe.OPERATORS["P-TAB"] and name in pe.SEVERITYLESS


# ---- representations ---------------------------------------------------------------------------


def test_numeric_only_keeps_numeric_columns_and_training_medians():
    train = table()
    train.loc[0, "amount"] = np.nan
    ft = rep.NumericOnly().fit(train)
    out = ft.transform(train)
    assert list(out.columns) == ["num__low", "num__high", "num__amount"]
    assert out.loc["0", "num__amount"] == pytest.approx(train["amount"].median())
    with pytest.raises(ValueError, match="numeric column"):
        rep.NumericOnly().fit(train[["id", "country"]])


def test_the_encoded_representation_flags_unseen_values_formats_and_missing_cells():
    train = table()
    test = table(rows=5, seed=1)
    test.loc[0, "country"] = "ERR_0"
    test.loc[1, "id"] = "K00#33"
    test.loc[2, "amount"] = np.nan
    ft = rep.Encoded().fit(train)
    out = ft.transform(test)
    assert out.loc["0", "cat_unseen__country"] == 1.0 and out.loc["3", "cat_unseen__country"] == 0.0
    assert out.loc["1", "fmt_unseen__id"] == 1.0 and out.loc["3", "fmt_unseen__id"] == 0.0
    assert out.loc["1", "nonalnum_share__id"] > 0 and out.loc["3", "nonalnum_share__id"] == 0
    assert out.loc["2", "missing__amount"] == 1.0 and out.loc["3", "missing__amount"] == 0.0
    assert out.loc["0", "meta__missing_count"] == 0 and out.loc["2", "meta__missing_count"] == 1


def test_the_encoded_representation_is_fitted_on_the_training_rows_only():
    train = table()
    odd = table(rows=50, seed=3)
    odd["country"] = "ZZ"
    first = rep.Encoded().fit(train)
    second = rep.Encoded().fit(train)
    a, b = first.transform(odd), second.transform(pd.concat([odd, odd]))
    assert (a["cat_freq__country"] == 0).all() and (a["cat_unseen__country"] == 1).all()
    assert b.shape[1] == a.shape[1]
    assert first.medians == second.medians and first.freq == second.freq


def test_one_hot_indicators_exist_only_for_columns_with_few_levels():
    ft = rep.Encoded().fit(table())
    out = ft.transform(table(rows=20))
    assert {c for c in out.columns if c.startswith("is__country")} == {
        f"is__country__{v}" for v in ("DE", "ES", "FR", "IT")
    }
    assert not any(c.startswith("is__id") for c in out.columns)
    assert out.shape[1] > rep.NumericOnly().fit(table()).transform(table(rows=20)).shape[1]


def test_make_names_the_two_representations_and_refuses_others():
    assert isinstance(rep.make("numeric_only"), rep.NumericOnly)
    assert isinstance(rep.make("encoded"), rep.Encoded)
    with pytest.raises(ValueError):
        rep.make("typed")


# ---- domain oracle rules ---------------------------------------------------------------------


def test_the_oracle_states_every_constraint_class_from_the_complete_clean_table():
    oracle = dru.DomainOracleRules(table()).fit()
    counts = oracle.counts()
    assert counts["allowed_values"] == 1 and counts["uniqueness"] == 1
    assert counts["consistency"] == 1 and oracle.ordered == [("low", "high")]
    assert counts["range"] == 3 and counts["nullability"] == 5


def test_each_constraint_class_fires_on_its_own_violation():
    data = table()
    oracle = dru.DomainOracleRules(data).fit()
    broken = data.head(8).copy()
    broken.loc[0, "country"] = "XX"  # allowed values, format
    broken.loc[1, "id"] = "K1#345"  # format
    broken.loc[2, "amount"] = 1e6  # range
    broken.loc[3, "amount"] = np.nan  # nullability
    broken.loc[4, "id"] = broken.loc[5, "id"]  # uniqueness (both rows)
    broken.loc[6, ["low", "high"]] = [60.0, 10.0]  # consistency (and range)
    broken["low"] = broken["low"].astype(object)
    broken.loc[7, "low"] = "text"  # schema
    v = oracle.violations(broken)
    assert v["allowed_values"][0] == 1 and v["format"][1] == 1 and v["range"][2] == 1
    assert v["nullability"][3] == 1 and v["uniqueness"][4] == v["uniqueness"][5] == 1
    assert v["consistency"][6] == 1 and v["schema"][7] == 1
    assert dru.DomainOracleRules(data).fit().violations(data.head(8))["range"].sum() == 0
    clean = oracle.score(data.head(8))
    assert (clean == 0).all() and list(clean.index) == [str(i) for i in range(8)]


def test_the_oracle_ignores_the_training_rows_and_must_be_fitted():
    data = table()
    with pytest.raises(RuntimeError):
        dru.DomainOracleRules(data).score(data)
    a = dru.DomainOracleRules(data).fit()
    b = dru.DomainOracleRules(data).fit(data.head(3))
    assert a.counts() == b.counts() and a.ranges == b.ranges


def test_the_oracle_range_includes_values_a_training_sample_would_not_hold():
    data = table()
    data.loc[599, "amount"] = (
        1000.0  # a rare legitimate extreme, in the domain, not in the training rows
    )
    oracle = dru.DomainOracleRules(data).fit()
    assert oracle.ranges["amount"][1] == 1000.0
    assert oracle.violations(data.tail(1))["range"][0] == 0


# ---- the engine with the conditions ---------------------------------------------------------


def run(detector=None, **kwargs):
    raw = table(rows=9000, seed=2)
    return pe.evaluate_data(
        "P-TAB",
        raw,
        detector,
        seed=1,
        faults=0,
        budget=0.01,
        use_rule_baseline=detector is None,
        **kwargs,
    )


class Sum:
    def fit(self, df):
        self.width = df.shape[1]
        return self

    def score(self, df):
        return df.abs().sum(axis=1).astype(float)


@pytest.mark.parametrize("rule_set", pe.RULE_SETS)
@pytest.mark.parametrize("operator", ["invalid_category", "malformed_format"])
def test_every_rule_set_runs_on_the_text_operators(rule_set, operator):
    result = run(rule_set=rule_set, operator=operator)
    assert all(result["checks"].values()) and result["positives"] > 0


def test_the_oracle_catches_the_faults_a_generic_suite_cannot():
    generic = run(rule_set="ge_generic", operator="invalid_category")
    oracle = run(rule_set="domain_oracle", operator="invalid_category")
    assert oracle["recall_at_k"] > generic["recall_at_k"]


@pytest.mark.parametrize("representation", ["numeric_only", "encoded"])
def test_a_learned_detector_runs_on_each_representation(representation):
    seen = {}

    def make():
        seen["detector"] = Sum()
        return seen["detector"]

    result = run(make, representation=representation, operator="invalid_category")
    assert all(result["checks"].values())
    assert seen["detector"].width == (3 if representation == "numeric_only" else 26)


class Indicators:
    """Scores a row by the text-error indicators of its features; zero without any."""

    def fit(self, df):
        return self

    def score(self, df):
        keys = ("cat_unseen", "fmt_unseen", "nonalnum_share")
        use = [c for c in df.columns if c.startswith(keys)]
        return df[use].sum(axis=1).astype(float) if use else pd.Series(0.0, index=df.index)


def test_a_numeric_view_cannot_see_a_text_fault_but_the_encoded_view_can():
    numeric = run(Indicators, representation="numeric_only", operator="invalid_category")
    encoded = run(Indicators, representation="encoded", operator="invalid_category")
    assert numeric["recall_at_k"] < 0.3 * numeric["max_recall"]
    assert encoded["recall_at_k"] >= 0.9 * encoded["max_recall"]


def test_conditions_are_refused_where_they_do_not_apply():
    raw = pe.synthetic_fixture("P-SEQ", 1)
    with pytest.raises(of.InapplicableFailure):
        pe.evaluate_data("P-SEQ", raw, Sum, representation="encoded")
    with pytest.raises(of.InapplicableFailure):
        run(Sum, rule_set="domain_oracle")
    with pytest.raises(of.InapplicableFailure):
        pe.evaluate_data("P-TAB", table(), None, use_rule_baseline=True, representation="encoded")
    with pytest.raises(ValueError):
        run(Sum, representation="wide")


# ---- executor and campaign plumbing ------------------------------------------------------------


def config(**kwargs):
    base = {"protocol": "P-TAB", "detector": "iforest", "mode": "synthetic"}
    return ue.ExecutionConfig(**{**base, **kwargs})


def test_the_default_conditions_keep_the_digest_of_earlier_runs_and_new_ones_change_it():
    base = config().digest()
    assert config(representation="typed", rule_set="train_constraints").digest() == base
    assert config(representation="encoded").digest() != base
    assert (
        config(detector="rule_baseline", rule_set="domain_oracle").digest()
        != config(detector="rule_baseline").digest()
    )
    record = ue._config_record(config())
    assert "representation" not in record and "rule_set" not in record
    assert ue._config_record(config(representation="encoded"))["representation"] == "encoded"


def test_the_executor_refuses_inconsistent_conditions():
    for bad in (
        config(representation="wide"),
        config(rule_set="oracle"),
        config(rule_set="domain_oracle"),
        config(detector="rule_baseline", representation="encoded"),
        config(protocol="P-SEQ", representation="encoded"),
    ):
        with pytest.raises((ValueError, of.InapplicableFailure)):
            ue.validate_config(bad)
    ue.validate_config(config(detector="rule_baseline", rule_set="ge_generic"))
    ue.validate_config(config(representation="numeric_only", operator="invalid_category"))


def test_the_campaign_expands_an_arm_with_its_condition():
    spec = {
        "owner_seed": 1,
        "detectors": ["rule_baseline", "iforest"],
        "participations": [{"group": "g", "category": "C2a", "protocol": "P-TAB"}],
        "arms": [
            {"protocol": "P-TAB", "operator": "invalid_category", "severity": 0,
             "detectors": ["rule_baseline"], "rule_set": "domain_oracle"},
            {"protocol": "P-TAB", "operator": "invalid_category", "severity": 0,
             "detectors": ["iforest"], "representation": "encoded"},
            {"protocol": "P-TAB", "operator": "invalid_category", "severity": 0,
             "detectors": ["iforest"]},
        ],
    }  # fmt: skip
    rows = cr.expand(spec)
    assert [(r["detector"], r.get("rule_set"), r.get("representation")) for r in rows] == [
        ("rule_baseline", "domain_oracle", None),
        ("iforest", None, "encoded"),
        ("iforest", None, None),
    ]
    configs = [cr.config_for(r, {**spec, "purpose": "exploratory", "study": "s"}) for r in rows]
    assert configs[0].rule_set == "domain_oracle" and configs[1].representation == "encoded"
    assert configs[2].representation == "typed" and configs[2].rule_set == "train_constraints"


def test_the_child_command_carries_every_condition_so_the_authorized_digest_matches(
    tmp_path, monkeypatch
):
    """The subprocess rebuilds the config from its command line; the digest must not change."""
    import pilot_runner as pr

    seen = {}

    class Outcome:
        timed_out = False
        returncode = 0
        over_budget = False
        peak_bytes = 0
        kept = False

    def fake(cmd, *args, **kwargs):
        seen["cmd"] = cmd
        return Outcome()

    monkeypatch.setattr(pr.scratch, "run_bounded", fake)
    monkeypatch.setattr(pr.scratch, "create", lambda *a, **k: tmp_path)
    for kwargs in (
        {"representation": "encoded"},
        {"detector": "rule_baseline", "rule_set": "domain_oracle", "fit_cap": 5000},
        {"representation": "numeric_only", "operator": "invalid_category"},
    ):
        original = config(mode="real", groups=("g",), category="C2a", faults=0, **kwargs)
        out = tmp_path / str(len(seen))
        pr.run_one(original, out, tmp_path, tmp_path, out / "log.jsonl", 10)
        args = ue.build_parser().parse_args(seen["cmd"][2:])
        rebuilt = ue.ExecutionConfig(
            protocol=args.protocol, detector=args.detector, mode=args.mode, purpose=args.purpose,
            study=args.study, seed=args.seed, faults=args.faults, budget=args.budget,
            variant=args.variant, groups=tuple(args.groups), category=args.category,
            operator=args.operator, severity=args.severity, preprocessing=args.preprocessing,
            profile=args.profile, fit_cap=args.fit_cap, representation=args.representation,
            rule_set=args.rule_set,
        )  # fmt: skip
        assert rebuilt.digest() == original.digest()
