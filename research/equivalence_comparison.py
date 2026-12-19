"""Equivalence of two approaches against one prespecified margin, reported two ways (issue 347).

The input is one difference per source cluster (approach A minus approach B) and the curator of
each cluster. The margin is the half-width of the region of practical equivalence and must be
registered before the data are read; nothing here chooses it. The frequentist report is the
two one-sided tests (TOST) on the clusters and, as the dependence-aware reading, on the curator
means. The Bayesian report is a hierarchical normal model (clusters within curators) sampled by
Gibbs sampling with a seeded generator. Nothing here reads a file or a label.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

import numpy as np
from scipy import stats

ALPHA = 0.05
DRAWS = 20_000
BURN_IN = 2_000
PRIOR_SHAPE = 2.0


def tost(diffs: list[float], margin: float, alpha: float = ALPHA) -> dict[str, Any]:
    """Two one-sided t tests that the mean difference lies inside (-margin, margin)."""
    if margin <= 0:
        raise ValueError("the equivalence margin must be positive")
    values = np.asarray(diffs)
    n = int(values.size)
    if n < 2:
        raise ValueError("at least two units are needed")
    mean = float(values.mean())
    se = float(values.std(ddof=1) / np.sqrt(n))
    if se == 0.0:
        p_lower = 0.0 if mean > -margin else 1.0
        p_upper = 0.0 if mean < margin else 1.0
    else:
        p_lower = float(stats.t.sf((mean + margin) / se, n - 1))
        p_upper = float(stats.t.cdf((mean - margin) / se, n - 1))
    p = max(p_lower, p_upper)
    return {
        "equivalent": bool(p < alpha),
        "margin": margin,
        "mean": mean,
        "n": n,
        "p_lower": p_lower,
        "p_tost": p,
        "p_upper": p_upper,
        "se": se,
    }


def _inverse_gamma(rng: np.random.Generator, shape: float, scale: float) -> float:
    return float(scale / rng.gamma(shape))


def _decide(low: float, high: float, margin: float) -> str:
    """Interval inside the region: equivalent; wholly outside it: different; else undecided."""
    if -margin < low and high < margin:
        return "equivalent"
    if high < -margin or low > margin:
        return "different"
    return "undecided"


def rope_mass(draws: np.ndarray, margin: float) -> float:
    """Share of posterior draws strictly inside the region of practical equivalence."""
    return float(np.mean(np.abs(draws) < margin))


def hierarchical(
    diffs: dict[str, float],
    curator_of: dict[str, str],
    margin: float,
    seed: int,
    draws: int = DRAWS,
    burn_in: int = BURN_IN,
) -> dict[str, Any]:
    """Posterior of the overall mean difference with clusters nested in curators."""
    if margin <= 0:
        raise ValueError("the equivalence margin must be positive")
    if len(diffs) < 2:
        raise ValueError("at least two units are needed")
    members: dict[str, list[float]] = defaultdict(list)
    for cluster, value in diffs.items():
        members[curator_of[cluster]].append(value)
    groups = [np.asarray(v) for _, v in sorted(members.items())]
    counts = np.array([g.size for g in groups])
    sums = np.array([g.sum() for g in groups])
    squares = np.array([(g**2).sum() for g in groups])
    total = int(counts.sum())
    scale = margin**2
    rng = np.random.default_rng(seed)
    mu = float(np.mean([v for g in groups for v in g]))
    sigma2, tau2 = scale, scale
    kept = np.empty(draws)
    for step in range(burn_in + draws):
        precision = counts / sigma2 + 1.0 / tau2
        theta = rng.normal((sums / sigma2 + mu / tau2) / precision, 1.0 / np.sqrt(precision))
        mu = float(rng.normal(theta.mean(), np.sqrt(tau2 / theta.size)))
        resid = float((squares - 2 * theta * sums + counts * theta**2).sum())
        sigma2 = _inverse_gamma(rng, PRIOR_SHAPE + total / 2, scale + resid / 2)
        tau2 = _inverse_gamma(
            rng, PRIOR_SHAPE + theta.size / 2, scale + float(((theta - mu) ** 2).sum()) / 2
        )
        if step >= burn_in:
            kept[step - burn_in] = mu
    low, high = (float(x) for x in np.quantile(kept, [ALPHA / 2, 1 - ALPHA / 2]))
    decision = _decide(low, high, margin)
    return {
        "credible_interval95": [low, high],
        "curators": len(groups),
        "decision": decision,
        "draws": draws,
        "margin": margin,
        "mean": float(kept.mean()),
        "rope_mass": rope_mass(kept, margin),
        "seed": seed,
    }


def compare(
    diffs: dict[str, float], curator_of: dict[str, str], margin: float, seed: int
) -> dict[str, Any]:
    """Both approaches on the same differences: clusters, curator means and the hierarchy."""
    by_curator: dict[str, list[float]] = defaultdict(list)
    for cluster, value in diffs.items():
        by_curator[curator_of[cluster]].append(value)
    return {
        "bayesian": hierarchical(diffs, curator_of, margin, seed),
        "frequentist_clusters": tost(list(diffs.values()), margin),
        "frequentist_curator_means": tost([float(np.mean(v)) for v in by_curator.values()], margin),
    }
