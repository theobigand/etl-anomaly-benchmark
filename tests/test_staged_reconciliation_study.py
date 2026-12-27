"""The staged pipeline: what a perfect reference must see, and what it cannot."""

from __future__ import annotations

import numpy as np
import pytest

from tools import staged_reconciliation_study as st

GROUP = np.arange(10) % 3


def load(n: int = 40) -> st.Load:
    rng = np.random.default_rng(0)
    keep = np.ones(n, dtype=bool)
    keep[:2] = False
    return st.Load(np.arange(n), rng.integers(0, 10, n), rng.uniform(1, 100, n), keep)


def scores(kind: str, condition: str = "exact") -> tuple[float, float, float]:
    source, out = st.faulted(load(), GROUP, kind, 0.2, np.random.default_rng(1))
    want = st.expected(source, GROUP, condition, np.random.default_rng(2))
    return st.reconcile(out, want)


def test_clean_output_reconciles_exactly_and_shuffled_sums_leave_no_residue() -> None:
    out = st.pipeline(load(), GROUP)
    back = st.Out(*(c[::-1] for c in out))
    assert st.reconcile(back, out) == (0.0, 0.0, 0.0)


@pytest.mark.parametrize("kind", ["missing_random", "missing_tail", "duplicates"])
def test_lost_or_repeated_records_move_all_three_checks(kind: str) -> None:
    assert min(scores(kind)) > 0


@pytest.mark.parametrize("kind", ["swapped_amounts", "wrong_group", "scaled"])
def test_wrong_values_keep_the_keys(kind: str) -> None:
    key, _, record = scores(kind)
    assert key == 0 and record > 0


def test_upstream_error_is_copied_faithfully() -> None:
    assert scores("upstream_scaled") == (0.0, 0.0, 0.0)


@pytest.mark.parametrize(
    "name", ["late_arrivals", "corrections", "incomplete_copy", "outdated_mapping", "burst"]
)
def test_an_imperfect_copy_disagrees_with_a_clean_output(name: str) -> None:
    source = load()
    want = st.expected(source, GROUP, f"{name}:0.05", np.random.default_rng(3))
    assert st.reconcile(st.pipeline(source, GROUP), want)[2] > 0


def test_unknown_business_rule_expects_the_excluded_records() -> None:
    source = load()
    want = st.expected(source, GROUP, "unknown_rule", np.random.default_rng(3))
    assert len(want.key) == 40


def test_rank_cutoff_abstains_on_too_few_loads() -> None:
    assert st.cutoff(np.arange(18.0)) == float("inf")
    assert st.cutoff(np.arange(19.0)) == 18.0
