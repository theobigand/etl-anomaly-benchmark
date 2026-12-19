"""The equivalence report pools the two panels' differences and reports both approaches."""

from __future__ import annotations

from tools.equivalence_report import report


def test_report_pools_both_panels_for_tabular_arms_only():
    ext = {
        "arms": {
            "P-TAB|registered|0.0|pooled": {
                "old": {"differences": {"a": 0.0, "b": 0.01}},
                "new": {"differences": {"c": -0.01, "d": 0.0}},
            },
            "P-TS|registered|0.0|series_scaled": {
                "old": {"differences": {"a": 0.0}},
                "new": {"differences": {"c": 0.0}},
            },
        }
    }
    out = report(
        ext,
        {"curators": {"c": "u", "d": "v"}},
        {"curators": {"a": "u", "b": "w"}},
        0.05,
        1,
    )
    assert list(out["arms"]) == ["P-TAB|registered|0.0|pooled"]
    arm = out["arms"]["P-TAB|registered|0.0|pooled"]
    assert arm["frequentist_clusters"]["n"] == 4
    assert arm["frequentist_curator_means"]["n"] == 3
    assert arm["bayesian"]["curators"] == 3 and out["margin"] == 0.05
