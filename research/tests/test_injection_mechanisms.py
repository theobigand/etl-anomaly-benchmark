"""The additional injection mechanisms, their independent validators and their pairing."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import injection_mechanisms as im  # noqa: E402
import injection_rows as ir  # noqa: E402
import injection_validation as iv  # noqa: E402
import obs_failures as of  # noqa: E402
import protocol_engine as pe  # noqa: E402

COUNT = 20
SEVERITY = {"shift_correlated": 4.0, "collective_shift": 4.0, "near_duplicate_row": 0.05}
NEW = tuple(im.MECHANISMS)


def table(rows: int = 600, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    a = rng.normal(scale=5.0, size=rows)
    low = rng.uniform(1, 10, rows)
    df = pd.DataFrame(
        {
            "a": a,
            "b": 0.8 * a + rng.normal(scale=0.5, size=rows),
            "low": low,
            "high": low + rng.uniform(0.1, 3, rows),
            "id": [f"K{i:04d}" for i in range(rows)],
            "country": rng.choice(["fr", "de", "es", "it"], rows),
        }
    )
    df.index = [f"r{i}" for i in range(rows)]
    return df


def apply(operator: str, data: pd.DataFrame, seed: int = 3, count: int = COUNT):
    function = {**{n: getattr(im, n) for n in NEW}, **vars(ir)}[operator]
    if operator in SEVERITY:
        out, rows = function(data, seed, count, SEVERITY[operator])
    else:
        out, rows = function(data, seed, count)
    return out, sorted(str(r) for r in rows)


def check(operator: str, before, after, truth, count: int = COUNT):
    return iv.validate(operator, before, after, truth, SEVERITY.get(operator, 0.0), count)


def test_every_mechanism_has_an_identity_a_version_a_pair_and_a_validator():
    assert set(NEW) == set(pe.MECHANISM_OPERATORS) <= set(iv.VALIDATED)
    identities = [m.identity for m in im.MECHANISMS.values()]
    assert len(set(identities)) == len(identities) and all(
        m.version for m in im.MECHANISMS.values()
    )
    assert set(pe.OPERATORS["P-TAB"]) - {"registered"} == set(iv.VALIDATED)
    for name, mechanism in im.MECHANISMS.items():
        assert mechanism.name == name and mechanism.pair in set(iv.VALIDATED)
    assert pe.OPERATORS["P-TAB"][:7] == (
        "registered",
        "scale",
        "shift",
        "disguised_missing",
        "misaligned_fields",
        "invalid_category",
        "malformed_format",
    )


@pytest.mark.parametrize("operator", NEW)
def test_a_mechanism_passes_its_validator_and_is_deterministic_and_pure(operator):
    data, before = table(), table()
    out, truth = apply(operator, data)
    assert data.equals(before)
    assert apply(operator, data)[1] == truth and apply(operator, data)[0].equals(out)
    assert apply(operator, data, seed=4)[1] != truth or operator == "duplicate_row"
    result = check(operator, data, out, truth)
    assert result.passed, result.failed
    assert len(truth) == COUNT


@pytest.mark.parametrize("operator", NEW)
def test_the_validator_rejects_a_stray_change_a_missing_label_and_a_wrong_label(operator):
    data = table()
    out, truth = apply(operator, data)
    stray = out.copy()
    other = next(r for r in data.index if str(r) not in truth)
    stray.loc[other, "id"] = "TAMPERED"
    assert "no_unlabelled_row_changed" in check(operator, data, stray, truth).failed
    assert not check(operator, data, out, truth[:-1]).passed
    unchanged = next(str(r) for r in data.index if str(r) not in truth)
    assert not check(operator, data, out, [*truth[:-1], unchanged]).passed
    assert not check(operator, data, out, truth + truth[:1]).passed
    assert not check(operator, data, out.iloc[:-1], truth).passed
    assert not check(operator, data, data, truth).passed


def test_the_validator_rejects_a_wrong_magnitude_and_a_wrong_process():
    data = table()
    shifted, truth = apply("shift_correlated", data)
    assert not iv.validate("shift_correlated", data, shifted, truth, 2.0, COUNT).passed
    joint = check("shift", data, shifted, truth)
    assert "one_numeric_column_changed" in joint.failed
    random_rows, truth = ir.disguised_missing(data[["a", "b"]], 1, COUNT)
    random_group, truth = apply("collective_shift", data)
    far = random_group.copy()
    assert check("collective_shift", data, far, truth).passed
    spread, spread_truth = pe._inject_test("P-TAB", data, COUNT, 3, operator="shift", severity=4.0)
    assert (
        "rows_are_closer_than_random_groups"
        in iv.validate("collective_shift", data, spread, spread_truth, 4.0, COUNT).failed
    )
    exact, exact_truth = apply("duplicate_row", data)
    assert not iv.validate("near_duplicate_row", data, exact, exact_truth, 0.05, COUNT).passed
    near, near_truth = apply("near_duplicate_row", data)
    assert not check("duplicate_row", data, near, near_truth).passed
    random_missing, rows = apply("missing_random", data)
    conditional = check("missing_conditional", data, random_missing, rows)
    assert "rows_in_upper_quartile_of_condition" in conditional.failed
    with pytest.raises(KeyError):
        iv.validate("nothing", data, data, [])


def test_the_validator_checks_the_historical_operators_from_their_definitions():
    data = table()
    for operator, severity in (("shift", 4.0), ("scale", 30.0)):
        out, truth = pe._inject_test("P-TAB", data, COUNT, 3, operator=operator, severity=severity)
        assert iv.validate(operator, data, out, truth, severity, COUNT).passed
        assert not iv.validate(operator, data, out, truth, severity * 2, COUNT).passed
    for operator in (
        "disguised_missing",
        "misaligned_fields",
        "invalid_category",
        "malformed_format",
    ):
        out, truth = pe._inject_test("P-TAB", data, COUNT, 3, operator=operator)
        result = iv.validate(operator, data, out, truth, 0.0, COUNT)
        assert result.passed, (operator, result.failed)
    swapped, truth = pe._inject_test("P-TAB", data, COUNT, 3, operator="misaligned_fields")
    assert iv.validate("misaligned_fields", data, swapped, truth).notes["exchange_exact"] is True


def test_a_swap_of_two_missing_values_is_an_ineffective_injection_the_validator_reports():
    data = table()
    data.loc[data.index[:3], ["a", "b"]] = np.nan
    out = data.copy()
    result = iv.validate("misaligned_fields", data, out, [str(data.index[0])], 0.0, 1)
    assert "every_labelled_row_changed" in result.failed


def test_a_swap_between_a_whole_number_column_and_a_decimal_column_truncates_the_decimal():
    data = pd.DataFrame({"count": [1, 2, 3, 4], "ratio": [0.5, 1.5, 2.5, 3.5]}, index=list("wxyz"))
    out = data.copy()
    out["count"] = out["count"].astype(float)
    out.loc["w", ["count", "ratio"]] = [0.0, 1.0]
    result = iv.validate("misaligned_fields", data, out, ["w"], 0.0, 1)
    assert result.passed and result.notes["exchange_exact"] is False


def test_invalid_category_may_overwrite_a_missing_cell_and_the_validator_reports_it():
    data = table()
    data.loc[data.index[:300], "country"] = None
    out, truth = pe._inject_test("P-TAB", data, 60, 3, operator="invalid_category")
    result = iv.validate("invalid_category", data, out, truth, 0.0, 60)
    assert result.passed and result.notes["replaced_missing_cells"] > 0


def test_applicability_refusals_name_what_the_table_lacks():
    numeric_only = table()[["a", "b"]]
    text_only = table()[["id", "country"]]
    one_numeric = table()[["a", "country"]]
    for operator, data in (
        ("shift_correlated", one_numeric),
        ("collective_shift", text_only),
        ("missing_random", text_only),
        ("missing_conditional", text_only),
        ("near_duplicate_row", text_only),
        ("order_violation", numeric_only),
        ("representation_variant", numeric_only),
        ("text_typo", numeric_only),
    ):
        with pytest.raises(ValueError):
            apply(operator, data)
        with pytest.raises(of.InapplicableFailure):
            pe._inject_test(
                "P-TAB", data, COUNT, 1, operator=operator, severity=SEVERITY.get(operator, 0.0)
            )
    with pytest.raises(ValueError, match="needs at least"):
        apply("duplicate_row", table(rows=30), count=20)
    with pytest.raises(ValueError, match="exceeds"):
        apply("missing_conditional", table(rows=60), count=40)
    with pytest.raises(ValueError, match="at least 1"):
        im.missing_random(table(), 1, 0)


def test_paired_mechanisms_differ_in_one_property_only():
    data = table()
    shift, shift_rows = pe._inject_test("P-TAB", data, COUNT, 3, operator="shift", severity=4.0)
    group, group_rows = apply("collective_shift", data)
    changed = lambda a, b: [c for c in a.columns if not a[c].equals(b[c])]  # noqa: E731
    assert changed(data, shift) == changed(data, group) == ["a"]
    step = lambda a, rows: (a.loc[rows, "a"] - data.loc[rows, "a"]).round(9).unique()  # noqa: E731
    assert step(shift, shift_rows).tolist() == step(group, group_rows).tolist()
    assert set(shift_rows) != set(group_rows)
    random_missing, random_rows = apply("missing_random", data)
    cond_missing, cond_rows = apply("missing_conditional", data)
    for out in (random_missing, cond_missing):
        assert "a" not in [c for c in out.columns if out[c].isna().any()]
    cut = data["a"].quantile(0.75)
    assert (data.loc[cond_rows, "a"] >= cut).all()
    assert (data.loc[random_rows, "a"] >= cut).mean() < 1.0
    exact, exact_rows = apply("duplicate_row", data)
    near, near_rows = apply("near_duplicate_row", data)
    assert exact_rows == near_rows
    assert ((exact.loc[exact_rows] != near.loc[near_rows]).sum(axis=1) <= 1).all()


def test_a_group_shift_is_a_local_anomaly_in_the_standardised_space():
    data = table(rows=1000)
    out, truth = apply("collective_shift", data, count=30)
    rows = [data.index[i] for i, r in enumerate(data.index) if str(r) in set(truth)]
    space = data[["a", "b", "low", "high"]]
    space = ((space - space.mean()) / space.std()).to_numpy()
    positions = [data.index.get_loc(r) for r in rows]
    group = space[positions]
    dist = np.sqrt(((group[:, None] - group[None]) ** 2).sum(axis=2)).mean()
    rng = np.random.default_rng(0)
    random = [
        (lambda p: np.sqrt(((p[:, None] - p[None]) ** 2).sum(axis=2)).mean())(
            space[rng.choice(len(space), 30, replace=False)]
        )
        for _ in range(50)
    ]
    assert dist < min(random)


def test_the_order_violation_needs_an_ordered_pair_and_breaks_it():
    data = table()
    assert im.ordered_pair(data) == ("low", "high")
    out, truth = apply("order_violation", data)
    assert (out.loc[truth, "low"] > out.loc[truth, "high"]).all()
    rest = out.drop(index=truth)
    assert (rest["low"] <= rest["high"]).all()
    broken = data.copy()
    broken.loc["r0", ["low", "high"]] = [9.0, 1.0]
    assert im.ordered_pair(broken) is None


def test_the_text_mechanisms_keep_the_text_meaning_and_make_a_pure_transposition():
    data = table()
    out, truth = apply("text_typo", data)
    changed = [
        (data.loc[t, c], out.loc[t, c])
        for t in truth
        for c in ("id", "country")
        if data.loc[t, c] != out.loc[t, c]
    ]
    assert len(changed) == COUNT and all(sorted(a) == sorted(b) for a, b in changed)
    out, truth = apply("representation_variant", data)
    changed = [
        (data.loc[t, c], out.loc[t, c])
        for t in truth
        for c in ("id", "country")
        if data.loc[t, c] != out.loc[t, c]
    ]
    assert all(a.lower().strip() == b.lower().strip() for a, b in changed)
    assert im._variant("123") == "123 " and im._variant("aB") == "Ab" and im._typo("aa") is None
    assert im._typo("ab") == "ba"


@pytest.mark.parametrize("operator", NEW)
def test_the_engine_runs_each_mechanism_and_records_the_validation(operator):
    raw = table(rows=9000, seed=2)
    result = pe.evaluate_data(
        "P-TAB",
        raw,
        None,
        seed=1,
        faults=0,
        budget=0.01,
        use_rule_baseline=True,
        operator=operator,
        severity=SEVERITY.get(operator, 0.0),
    )
    assert result["checks"]["injection_validated"] is True and result["positives"] > 0


def test_a_historical_operator_adds_no_key_to_the_checks_when_its_validation_passes():
    raw = table(rows=9000, seed=2)
    result = pe.evaluate_data(
        "P-TAB",
        raw,
        None,
        seed=1,
        faults=0,
        budget=0.01,
        use_rule_baseline=True,
        operator="shift",
        severity=4.0,
    )
    assert "injection_validated" not in result["checks"]


def test_a_defective_injection_is_refused_by_the_engine(monkeypatch):
    raw = table(rows=9000, seed=2)
    good = pe.MECHANISM_OPERATORS["duplicate_row"]

    def defective(data, seed, count):
        out, rows = good(data, seed, count)
        out.loc[out.index[0], "id"] = "TAMPERED"  # a stray change outside the labelled rows
        return out, rows

    monkeypatch.setitem(pe.MECHANISM_OPERATORS, "duplicate_row", defective)
    with pytest.raises(of.ProcessingFailure, match="injection_validated"):
        pe.evaluate_data(
            "P-TAB",
            raw,
            None,
            seed=1,
            faults=0,
            budget=0.01,
            use_rule_baseline=True,
            operator="duplicate_row",
        )


def test_a_historical_operator_that_fails_validation_is_reported_and_not_refused(monkeypatch):
    raw = table(rows=9000, seed=2)
    failing = iv.Validation("shift", {"shift_equals_severity_in_spreads": False})
    monkeypatch.setattr(pe, "_validate_injection", lambda *args: failing)
    result = pe.evaluate_data(
        "P-TAB",
        raw,
        None,
        seed=1,
        faults=0,
        budget=0.01,
        use_rule_baseline=True,
        operator="shift",
        severity=4.0,
    )
    assert result["injection_validation_failed"] == ["shift_equals_severity_in_spreads"]
    assert "injection_validated" not in result["checks"]
