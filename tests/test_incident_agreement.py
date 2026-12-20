"""Agreement statistics on hand-made codings."""

import pytest

from tools import incident_agreement as ia


def coding(labels, nearest=None):
    nearest = nearest or {}
    return {
        f"I{n + 1}": {"primary": p, "nearest": nearest.get(n), "silent": n % 2 == 0}
        for n, p in enumerate(labels)
    }


def test_kappa_values_on_known_tables():
    assert ia.kappa(list("aabb"), list("aabb")) == pytest.approx(1.0)
    assert ia.kappa(list("aabb"), list("bbaa")) == pytest.approx(-1.0)
    assert ia.kappa(list("aaaa"), list("aaaa")) is None  # one label: chance agreement is 1
    assert ia.kappa(list("aabb"), list("abab")) == pytest.approx(0.0)


def test_best_fit_uses_the_nearest_leaf_only_for_none():
    assert ia.best_fit({"primary": "NONE", "nearest": "T3"}) == "T3"
    assert ia.best_fit({"primary": "NONE", "nearest": None}) == "NONE"
    assert ia.best_fit({"primary": "B1", "nearest": "T3"}) == "B1"


def test_compare_reports_each_statistic():
    a = coding(["B1", "NONE", "S5", "D3"], {1: "T3"})
    b = coding(["B1", "T3", "S5", "D4"])
    out = ia.compare(a, b)
    assert out["incidents"] == 4 and out["exact_agreement"] == 0.5
    assert out["best_fit_agreement"] == 0.75
    assert out["none_rate"] == {"a": 0.25, "b": 0.0}
    assert [d["id"] for d in out["disagreements"]] == ["I2", "I4"]
    assert out["silent_true"] == {"a": 2, "b": 2}
    assert len(out["kappa_bootstrap_95"]) == 2 and out == ia.compare(a, b)
