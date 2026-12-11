"""Study X1: descriptor, diversity, influence and stability analysis (exploratory, post hoc).

Plan: verification/studies/exploratory_x1_descriptor_stability_plan_2026-12-11.md (registered
before any analysis). Inputs are only the committed per-cluster contrasts (rule minus ML recall at
the registered alert budget) and committed registry metadata. No detector is run, no label is read
and no reserved cluster is touched. An arm with fewer than MIN_CLUSTERS clusters is described, never
modelled.
"""

from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats

SEED = 20261211
RESAMPLES = 2000
MIN_CLUSTERS = 30
MIN_LEVEL = 5

EVIDENCE = "verification/evidence"
E3_DIR = f"{EVIDENCE}/exploratory-e3-new-clusters-2026-12-05/analysis"
E3_REPORT = f"{E3_DIR}/extension_report_e3_2026-12-05.json"


def holm(pvalues: dict[str, float]) -> dict[str, float]:
    """Holm step-down adjusted p-values, monotone and capped at one."""
    ordered = sorted(pvalues.items(), key=lambda item: item[1])
    m = len(ordered)
    adjusted: dict[str, float] = {}
    running = 0.0
    for rank, (key, p) in enumerate(ordered):
        running = max(running, min(1.0, (m - rank) * p))
        adjusted[key] = running
    return adjusted


def inverse_simpson(labels: list[str]) -> float:
    """Effective number of categories: 1 / sum of squared shares."""
    counts = Counter(labels)
    total = sum(counts.values())
    return 1.0 / sum((c / total) ** 2 for c in counts.values()) if total else 0.0


def kish_effective_n(weights: list[float]) -> float:
    total = sum(weights)
    squares = sum(w * w for w in weights)
    return total * total / squares if squares else 0.0


def spearman_bootstrap(x: list[float], y: list[float], seed: int = SEED) -> dict[str, Any]:
    """Spearman rho with a percentile interval from a cluster bootstrap."""
    xs, ys = np.asarray(x, float), np.asarray(y, float)
    if len(xs) < 3 or np.ptp(xs) == 0 or np.ptp(ys) == 0:
        return {"n": len(xs), "rho": None, "p": None, "ci95": None}
    result = stats.spearmanr(xs, ys)
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(RESAMPLES):
        pick = rng.integers(0, len(xs), len(xs))
        if np.ptp(xs[pick]) == 0 or np.ptp(ys[pick]) == 0:
            continue
        draws.append(stats.spearmanr(xs[pick], ys[pick]).statistic)
    ci = [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))] if draws else None
    return {"n": len(xs), "rho": float(result.statistic), "p": float(result.pvalue), "ci95": ci}


def influence(contrasts: dict[str, float], curator_of: dict[str, str]) -> dict[str, Any]:
    """Sign and mean of the arm after removing each curator and each single cluster."""
    values = list(contrasts.values())
    full = float(np.mean(values))

    def mean_without(keys: set[str]) -> float | None:
        kept = [v for k, v in contrasts.items() if k not in keys]
        return float(np.mean(kept)) if kept else None

    by_cluster = [m for k in contrasts if (m := mean_without({k})) is not None]
    curators = sorted(set(curator_of.get(k, k) for k in contrasts))
    by_curator = {
        c: mean_without({k for k in contrasts if curator_of.get(k, k) == c}) for c in curators
    }
    means = [m for m in by_curator.values() if m is not None]
    sign = math.copysign(1.0, full) if full else 0.0
    return {
        "mean": full,
        "leave_one_cluster_out_range": [min(by_cluster), max(by_cluster)],
        "leave_one_curator_out_range": [min(means), max(means)] if means else None,
        "sign_survives_every_removal": all(
            math.copysign(1.0, m) == sign for m in by_cluster + means
        ),
        "largest_curator_share": max(Counter(curator_of.get(k, k) for k in contrasts).values())
        / len(contrasts),
    }


NUMERIC_DESCRIPTORS = (
    "log10_units",
    "columns",
    "share_numeric",
    "share_categorical",
    "share_text",
    "missing_share",
    "duplicate_share",
    "log10_card_median",
    "log10_card_max",
    "has_time",
)
CATEGORICAL_DESCRIPTORS = ("category", "domain", "curator")
PERMUTATIONS = 2000
BOOTSTRAP_ROWS = 2000


def frame_descriptors(frame: Any) -> dict[str, float]:
    """Label-free descriptors of a table (amendment A1)."""
    import pandas as pd

    cardinality = [math.log10(1 + float(frame[c].nunique(dropna=True))) for c in frame.columns]
    kinds = Counter()
    for column in frame.columns:
        series = frame[column]
        if pd.api.types.is_bool_dtype(series):
            kinds["categorical"] += 1
        elif pd.api.types.is_numeric_dtype(series):
            kinds["numeric"] += 1
        elif series.nunique(dropna=True) <= len(series) / 2:
            kinds["categorical"] += 1
        else:
            kinds["text"] += 1
    n_cols = len(frame.columns)
    import batch_panel as bp

    return {
        "rows_read": float(len(frame)),
        "columns": float(n_cols),
        "share_numeric": kinds["numeric"] / n_cols,
        "share_categorical": kinds["categorical"] / n_cols,
        "share_text": kinds["text"] / n_cols,
        "missing_share": float(frame.isna().to_numpy().mean()),
        "duplicate_share": float(frame.duplicated().mean()),
        "log10_card_median": float(np.median(cardinality)),
        "log10_card_max": float(max(cardinality)),
        "has_time": 1.0 if bp.time_column(frame) is not None else 0.0,
    }


def cluster_descriptors(
    groups: dict[str, dict[str, float]], cluster_of: dict[str, str]
) -> dict[str, dict[str, float]]:
    """Median over the groups of a cluster, per descriptor; failed groups are skipped."""
    pooled: dict[str, dict[str, list[float]]] = {}
    for group, values in groups.items():
        if "failure" in values:
            continue
        for name, value in values.items():
            pooled.setdefault(cluster_of[group], {}).setdefault(name, []).append(value)
    return {
        cluster: {name: float(np.median(v)) for name, v in sorted(by.items())}
        for cluster, by in sorted(pooled.items())
    }


def level_difference(
    contrasts: dict[str, float], level_of: dict[str, str], seed: int = SEED
) -> dict[str, Any]:
    """Medians of the levels with at least MIN_LEVEL clusters, their largest gap, permutation p."""
    keys = [k for k in contrasts if k in level_of]
    counts = Counter(level_of[k] for k in keys)
    eligible = sorted(level for level, n in counts.items() if n >= MIN_LEVEL)
    if len(eligible) < 2:
        return {"levels": {}, "difference": None, "p": None}
    kept = [k for k in keys if level_of[k] in eligible]
    values = np.array([contrasts[k] for k in kept])
    labels = np.array([level_of[k] for k in kept])

    def gap(assignment: Any) -> float:
        medians = [float(np.median(values[assignment == level])) for level in eligible]
        return max(medians) - min(medians)

    observed = gap(labels)
    rng = np.random.default_rng(seed)
    hits = sum(gap(rng.permutation(labels)) >= observed - 1e-12 for _ in range(PERMUTATIONS))
    return {
        "levels": {
            level: {"n": int(counts[level]), "median": float(np.median(values[labels == level]))}
            for level in eligible
        },
        "difference": float(observed),
        "p": float((hits + 1) / (PERMUTATIONS + 1)),
    }


def random_intercept(contrasts: dict[str, float], group_of: dict[str, str]) -> dict[str, Any]:
    """One-way random-intercept model (REML) of the contrast with a random effect per curator.

    y_ij = mu + u_j + e_ij; the variance ratio lam = tau2 / sigma2 is profiled out, so the
    restricted likelihood is a one-dimensional function maximised over lam >= 0 (a maximum at the
    boundary lam = 0 is reported, never hidden).
    """
    from scipy.optimize import minimize_scalar

    by_group: dict[str, list[float]] = {}
    for key, value in contrasts.items():
        by_group.setdefault(group_of.get(key, key), []).append(value)
    n_groups, total = len(by_group), len(contrasts)
    if n_groups < 2 or total <= n_groups:
        return {"status": f"not estimated: {total} clusters in {n_groups} curators"}
    sizes = np.array([len(v) for v in by_group.values()], float)
    means = np.array([np.mean(v) for v in by_group.values()])
    within = float(sum(((np.array(v) - np.mean(v)) ** 2).sum() for v in by_group.values()))

    def fit(lam: float) -> tuple[float, float, float]:
        a = sizes / (1.0 + sizes * lam)
        mu = float((a * means).sum() / a.sum())
        rss = within + float((a * (means - mu) ** 2).sum())
        return mu, rss / (total - 1), float(a.sum())

    def negative_reml(log_lam: float) -> float:
        lam = math.exp(log_lam)
        _, sigma2, a_sum = fit(lam)
        return 0.5 * (
            (total - 1) * math.log(sigma2) + float(np.log1p(sizes * lam).sum()) + math.log(a_sum)
        )

    best = minimize_scalar(negative_reml, bounds=(-12.0, 8.0), method="bounded")
    lam = math.exp(best.x) if negative_reml(best.x) < negative_reml(-60.0) else 0.0
    mu, sigma2, a_sum = fit(lam)
    tau2 = lam * sigma2
    se = math.sqrt(sigma2 / a_sum)
    return {
        "status": "estimated",
        "n_groups": n_groups,
        "mean": mu,
        "se": se,
        "ci95": [mu - 1.959964 * se, mu + 1.959964 * se],
        "tau2": tau2,
        "sigma2": sigma2,
        "icc": tau2 / (tau2 + sigma2) if tau2 + sigma2 else 0.0,
        "boundary": lam == 0.0,
    }


def reserved_clusters(root: Path) -> set[str]:
    """Clusters that hold a reserved group (holdout or outcome-exposed): never an X1 input."""
    path = root / EVIDENCE / "coverage/group_coverage_matrix_2026-12-06.json"
    rows = json.loads(path.read_text())["rows"]
    return {r["cluster"] for r in rows if str(r["disposition"]).startswith("reserved")}


def refuse_reserved(root: Path, clusters: Any) -> None:
    """Stop condition of the plan: a reserved cluster in any input aborts the study."""
    hit = sorted(set(clusters) & reserved_clusters(root))
    if hit:
        raise ValueError(f"reserved clusters in an X1 input: {', '.join(hit)}")


def _regret(pick: int, contrast: float) -> float:
    """Cost of choosing rules (pick > 0) or ML (pick < 0): the gap to the better family."""
    return max(-contrast, 0.0) if pick > 0 else max(contrast, 0.0)


POLICIES = ("tree", "logistic", "always_rules", "always_ml", "train_majority")


def selector_cv(
    contrasts: dict[str, float],
    features: dict[str, dict[str, float]],
    curator_of: dict[str, str],
    seed: int = SEED,
) -> dict[str, Any]:
    """Cross-validated selector feasibility on label-free descriptors (amendment A1, item 5)."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from sklearn.tree import DecisionTreeClassifier

    usable = [k for k in contrasts if k in features]
    names = sorted(set.intersection(*(set(features[k]) for k in usable))) if usable else []
    keys = sorted(usable)
    if len(keys) < MIN_CLUSTERS or not names:
        return {
            "evaluated": False,
            "reason": f"fewer than {MIN_CLUSTERS} clusters with a complete descriptor set",
        }
    x = np.array([[features[k][n] for n in names] for k in keys])
    y = np.array([contrasts[k] >= 0 for k in keys])
    c = np.array([contrasts[k] for k in keys])
    out: dict[str, Any] = {
        "evaluated": True,
        "descriptors": names,
        "n_clusters": len(keys),
        "seed": seed,
    }
    schemes = {
        "leave_one_cluster_out": {k: k for k in keys},
        "leave_one_curator_out": {k: curator_of.get(k, k) for k in keys},
    }
    for scheme, unit_of in schemes.items():
        units = np.array([unit_of[k] for k in keys])
        regrets: dict[str, list[float]] = {p: [] for p in POLICIES}
        for held in sorted(set(units)):
            test, train = units == held, units != held
            majority = 1 if y[train].mean() >= 0.5 else -1
            picks = {"always_rules": 1, "always_ml": -1, "train_majority": majority}
            tree_pick = log_pick = np.full(int(test.sum()), majority)
            if len(set(y[train])) == 2:
                tree = DecisionTreeClassifier(max_depth=2, min_samples_leaf=3, random_state=seed)
                tree_pick = np.where(tree.fit(x[train], y[train]).predict(x[test]), 1, -1)
                scaler = StandardScaler().fit(x[train])
                model = LogisticRegression(C=1.0, max_iter=1000)
                model.fit(scaler.transform(x[train]), y[train])
                log_pick = np.where(model.predict(scaler.transform(x[test])), 1, -1)
            for i, value in enumerate(c[test]):
                regrets["tree"].append(_regret(int(tree_pick[i]), value))
                regrets["logistic"].append(_regret(int(log_pick[i]), value))
                for policy, pick in picks.items():
                    regrets[policy].append(_regret(pick, value))
        # held-out clusters are visited unit by unit: regrets are stored in that order
        visit = np.concatenate([np.flatnonzero(units == h) for h in sorted(set(units))])
        sizes = np.array([int((units == h).sum()) for h in sorted(set(units))])
        edges = np.concatenate([[0], np.cumsum(sizes)])
        table = {p: np.array(v) for p, v in regrets.items()}
        rng = np.random.default_rng(seed)
        draws = rng.integers(0, len(visit), size=(BOOTSTRAP_ROWS, len(visit)))
        blocks = rng.integers(0, len(sizes), size=(BOOTSTRAP_ROWS, len(sizes)))
        paired: dict[str, dict[str, Any]] = {}
        for baseline in ("always_rules", "always_ml", "train_majority"):
            paired[baseline] = {}
            for model in ("tree", "logistic"):
                delta = table[model] - table[baseline]
                means = delta[draws].mean(axis=1)
                block_sum = np.add.reduceat(delta, edges[:-1])
                block_means = block_sum[blocks].sum(axis=1) / sizes[blocks].sum(axis=1)
                paired[baseline][model] = {
                    "mean": float(delta.mean()),
                    "ci95": [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))],
                    "ci95_unit_block": [
                        float(np.percentile(block_means, 2.5)),
                        float(np.percentile(block_means, 97.5)),
                    ],
                }
        out[scheme] = {
            "n": len(visit),
            "mean_regret": {p: float(table[p].mean()) for p in POLICIES},
            "regret_difference_vs": paired,
        }
    return out


STUDY_DIRS = {
    "E1": ("exploratory_e1_2026-12-04", "exploratory-e1-2026-12-04"),
    "E1b": ("exploratory_e1b_2026-12-04", "exploratory-e1b-ts-dtype-2026-12-04"),
    "E3": ("exploratory_e3_2026-12-05", "exploratory-e3-new-clusters-2026-12-05"),
    "E4": ("exploratory_e4_2026-12-06", "exploratory-e4-small-sources-2026-12-06"),
}
STUDIES = "verification/studies"
INPUTS = f"{STUDIES}/exploratory_x1_inputs_2026-12-11.json"
DESCRIPTORS = f"{STUDIES}/exploratory_x1_descriptors_2026-12-11.json"
SOURCE_ATTRIBUTES = f"{EVIDENCE}/dataset_registry_v2/source_attributes.json"
E2_REPORT = f"{EVIDENCE}/exploratory-e2-structural-2026-12-04/analysis/report.json"
INPUTS_VERSION = "x1-inputs-v1"
DESCRIPTORS_VERSION = "x1-descriptors-v1"


def cluster_mapping(root: Path) -> dict[str, dict[str, str]]:
    """Group-to-cluster and cluster-to-curator maps from every committed study mapping."""
    merged: dict[str, dict[str, str]] = {"clusters": {}, "curators": {}}
    for path in sorted((root / EVIDENCE).glob("exploratory-*/group_cluster_mapping.json")):
        body = json.loads(path.read_text())
        for key in merged:
            merged[key].update(body.get(key, {}))
    return merged


def export_inputs(root: Path, store: Path) -> dict[str, Any]:
    """Per-cluster contrasts, participation counts and attempt tables from the durable store.

    Reads stored run results only (no detector is run). The contrasts are checked against the
    committed reports: E1 and E3 against the E3 extension report, E4 against its aggregate report.
    """
    import hashlib

    import campaign_analysis as ca
    import e4_analysis as e4
    import pilot_analysis as pa

    manifest = store / "MANIFEST.sha256"
    out: dict[str, Any] = {
        "version": INPUTS_VERSION,
        "store": {
            "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
            "runs": {},
            "result_sha256": {},
        },
        "studies": {},
        "groups": {},
    }
    for label, (store_dir, _evidence_dir) in STUDY_DIRS.items():
        mapping = cluster_mapping(root)
        runs = ca.load_runs(store / store_dir)
        arms: dict[str, Any] = {}
        for arm, members in sorted(ca._by_arm(runs).items()):
            parts = pa.participations(members)
            diffs = pa.cluster_differences(parts, mapping["clusters"], protocols=(arm[0],))
            counts = Counter(
                mapping["clusters"][p["group"]]
                for p in parts
                if p["complete"] and p["protocol"] == arm[0]
            )
            arms["|".join(map(str, arm))] = {
                "differences": diffs,
                "participations": {c: counts[c] for c in sorted(diffs)},
            }
        for run in runs:
            config = run["config"]
            if config["protocol"] != "P-TAB":
                continue
            group = config["groups"][0]
            entry = out["groups"].setdefault(
                group,
                {
                    "category": config["category"],
                    "cluster": mapping["clusters"][group],
                    "curator": mapping["curators"][mapping["clusters"][group]],
                    "studies": [],
                },
            )
            if label not in entry["studies"]:
                entry["studies"].append(label)
        attempts = e4.attempt_table(store / store_dir)
        attempted: dict[str, set[str]] = {}
        for entry in e4.latest_attempts(
            sorted((store / store_dir).glob("attempts*.jsonl"))
        ).values():
            config = entry["config"]
            if config["protocol"] == "P-TAB":
                key = "|".join(map(str, ca.arm_of({"config": config})))
                attempted.setdefault(key, set()).add(mapping["clusters"][config["groups"][0]])
        out["store"]["runs"][label] = len(runs)
        out["store"]["result_sha256"][label] = hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted((store / store_dir).glob("*/result.json")))
        ).hexdigest()
        out["studies"][label] = {
            "arms": arms,
            "attempts": attempts,
            "attempted_clusters": {k: sorted(v) for k, v in sorted(attempted.items())},
        }
    refuse_reserved(root, {e["cluster"] for e in out["groups"].values()})
    for study in out["studies"].values():
        for body in study["arms"].values():
            refuse_reserved(root, body["differences"])
    check_exports(root, out)
    return out


def check_exports(root: Path, exported: dict[str, Any]) -> None:
    """Refuse an export whose contrasts differ from the committed reports."""
    report = json.loads((root / E3_REPORT).read_text())["arms"]
    for arm, parts in report.items():
        for labels, key in ((("E1", "E1b"), "old"), (("E3",), "new")):
            got: dict[str, float] = {}
            for label in labels:
                got.update(
                    exported["studies"][label]["arms"].get(arm, {"differences": {}})["differences"]
                )
            want = parts[key]["differences"]
            if got.keys() != want.keys() or any(abs(got[k] - want[k]) > 1e-12 for k in want):
                raise ValueError(
                    f"{'+'.join(labels)} contrasts differ from the committed report in {arm}"
                )
    e4_report = json.loads(
        (root / EVIDENCE / STUDY_DIRS["E4"][1] / "analysis/e4_report.json").read_text()
    )
    for body in e4_report["by_protocol"].values():
        for arm, entry in body["arms"].items():
            got = exported["studies"]["E4"]["arms"][arm]["differences"]
            if len(got) != entry["n_clusters"]:
                raise ValueError(f"E4 cluster count differs from the committed report in {arm}")
            if (
                entry["analysis"] is not None
                and abs(float(np.mean(list(got.values()))) - entry["analysis"]["mean"]) > 1e-12
            ):
                raise ValueError(f"E4 mean contrast differs from the committed report in {arm}")


def extract_descriptors(root: Path, views: Path, groups: dict[str, Any]) -> dict[str, Any]:
    """Label-free descriptors of every P-TAB group, by the registered loader (no label is read)."""
    import pandas
    import unit_executor as ue

    evidence = root / EVIDENCE / "dataset_registry_v2"
    facts = json.loads((evidence / "readiness_facts.json").read_text())["facts"]
    manifest = json.loads((evidence / "experimental_views.json").read_text())
    refuse_reserved(root, {e["cluster"] for e in groups.values()})
    table: dict[str, Any] = {}
    for group, entry in sorted(groups.items()):
        try:
            frame, meta = ue.load_real("P-TAB", group, entry["category"], evidence, views)
        except Exception as error:  # a recorded failure, never an imputation
            table[group] = {"failure": f"{type(error).__name__}: {error}"[:200]}
            continue
        values = frame_descriptors(frame)
        units = facts[meta["fact"]].get("units")
        if not units:
            table[group] = {"failure": "registry units missing"}
            continue
        values["log10_units"] = math.log10(float(units))
        table[group] = {k: round(v, 12) for k, v in sorted(values.items())}
        table[group]["_view"] = meta["view"]
        table[group]["_sha256"] = {
            name: manifest[meta["view"]]["files"][name]["sha256"] for name in meta["files"]
        }
    return {
        "version": DESCRIPTORS_VERSION,
        "environment": {"pandas": pandas.__version__, "numpy": np.__version__},
        "groups": table,
    }


def _combined(inputs: dict[str, Any], key: str) -> dict[str, dict[str, Any]]:
    """E1, E1b and E3 arms merged per arm key; a cluster may appear in only one of them."""
    merged: dict[str, dict[str, Any]] = {}
    for label in ("E1", "E1b", "E3"):
        for arm, body in inputs[label]["arms"].items():
            slot = merged.setdefault(arm, {})
            if set(slot) & set(body[key]):
                raise ValueError(f"E1, E1b and E3 clusters overlap in arm {arm}")
            slot.update(body[key])
    return merged


def load_arms(root: Path) -> dict[str, dict[str, float]]:
    """Per-arm cluster contrasts: E1, E1b and E3 combined (registered profile), E4 and E2 alone."""
    inputs = json.loads((root / INPUTS).read_text())["studies"]
    arms = {f"E1+E3|{arm}": dict(v) for arm, v in _combined(inputs, "differences").items()}
    for arm, body in inputs["E4"]["arms"].items():
        arms[f"E4|{arm}"] = dict(body["differences"])
    e2 = json.loads((root / E2_REPORT).read_text())["arms"]
    for arm, body in e2.items():
        arms[f"E2|{arm}"] = dict(body["differences"])
    return arms


def arm_weights(root: Path) -> dict[str, dict[str, int]]:
    """Complete participations per cluster in each arm (E1, E1b and E3 combined), for Kish."""
    inputs = json.loads((root / INPUTS).read_text())["studies"]
    weights = {f"E1+E3|{a}": dict(v) for a, v in _combined(inputs, "participations").items()}
    for arm, body in inputs["E4"]["arms"].items():
        weights[f"E4|{arm}"] = dict(body["participations"])
    return weights


def missingness(
    arm_clusters: set[str], population: set[str], features: dict[str, dict[str, float]]
) -> dict[str, Any]:
    """Attempted clusters without a complete participation in the arm, and what is estimable."""
    absent = sorted(population - arm_clusters)
    out: dict[str, Any] = {
        "population": len(population),
        "in_arm": len(arm_clusters & population),
        "absent": absent,
    }
    if len(absent) < MIN_LEVEL or len(population) - len(absent) < MIN_LEVEL:
        out["association"] = (
            f"not estimable: {len(absent)} absent and "
            f"{len(population) - len(absent)} present clusters (need at least {MIN_LEVEL} each)"
        )
    else:
        flag = {k: (1.0 if k in set(absent) else 0.0) for k in population if k in features}
        out["association"] = {
            name: spearman_bootstrap(
                [features[k][name] for k in sorted(flag)], [flag[k] for k in sorted(flag)]
            )
            for name in NUMERIC_DESCRIPTORS
            if all(name in features[k] for k in flag)
        }
    return out


def analyse(root: Path, curator_of: dict[str, str]) -> dict[str, Any]:
    arms = load_arms(root)
    weights = arm_weights(root)
    inputs = json.loads((root / INPUTS).read_text())
    group_table = json.loads((root / DESCRIPTORS).read_text())["groups"]
    cluster_of = {g: e["cluster"] for g, e in inputs["groups"].items()}
    curator_of = {**curator_of, **{e["cluster"]: e["curator"] for e in inputs["groups"].values()}}
    attributes = json.loads((root / SOURCE_ATTRIBUTES).read_text())
    domain_of: dict[str, str] = {}
    category_of: dict[str, str] = {}
    for group, entry in sorted(inputs["groups"].items()):
        domain_of.setdefault(entry["cluster"], attributes.get(group, {}).get("domain", "unknown"))
        category_of.setdefault(entry["cluster"], entry["category"])
    desc = cluster_descriptors(
        {g: {k: v for k, v in d.items() if not k.startswith("_")} for g, d in group_table.items()},
        cluster_of,
    )
    levels = {"category": category_of, "domain": domain_of, "curator": curator_of}
    report: dict[str, Any] = {
        "evidence_class": "exploratory_post_hoc_not_confirmatory",
        "plan": "verification/studies/exploratory_x1_descriptor_stability_plan_2026-12-11.md",
        "seed": SEED,
        "min_clusters": MIN_CLUSTERS,
        "descriptor_version": DESCRIPTORS_VERSION,
        "descriptor_failures": sorted(g for g, d in group_table.items() if "failure" in d),
        "arms": {},
    }
    for name, contrasts in sorted(arms.items()):
        n = len(contrasts)
        w = weights.get(name, {})
        entry: dict[str, Any] = {
            "n_clusters": n,
            "mean": float(np.mean(list(contrasts.values()))) if n else None,
            "diversity": {
                "effective_curators": inverse_simpson([curator_of.get(k, k) for k in contrasts]),
            },
        }
        if n < MIN_CLUSTERS:
            entry["status"] = f"described only: {n} clusters, fewer than {MIN_CLUSTERS}"
            report["arms"][name] = entry
            continue
        entry["status"] = "modelled"
        entry["diversity"].update(
            effective_domains=inverse_simpson([domain_of.get(k, k) for k in contrasts]),
            kish_clusters=kish_effective_n([1.0] * n),
            kish_participations=kish_effective_n([float(w[k]) for k in contrasts]) if w else None,
        )
        entry["influence"] = influence(contrasts, curator_of)
        entry["influence_domain"] = influence(contrasts, domain_of)
        covered = {k: desc[k] for k in contrasts if k in desc}
        entry["descriptor_coverage"] = len(covered)
        entry["moderators"] = {}
        pvalues: dict[str, float] = {}
        for feature in NUMERIC_DESCRIPTORS:
            have = [k for k in contrasts if k in covered and feature in covered[k]]
            if len(have) < MIN_CLUSTERS:
                entry["moderators"][feature] = {
                    "status": f"not estimated: descriptor known for {len(have)} of {n} clusters"
                }
                continue
            res = spearman_bootstrap(
                [covered[k][feature] for k in have], [contrasts[k] for k in have]
            )
            entry["moderators"][feature] = res
            if res["p"] is not None:
                pvalues[feature] = res["p"]
        entry["levels"] = {
            f: level_difference(contrasts, levels[f]) for f in CATEGORICAL_DESCRIPTORS
        }
        level_p = {f: r["p"] for f, r in entry["levels"].items() if r["p"] is not None}
        # plan-literal family: every descriptor of the arm together; the split by kind is secondary
        for feature, adjusted in holm({**pvalues, **level_p}).items():
            (entry["moderators"] if feature in pvalues else entry["levels"])[feature]["holm_p"] = (
                adjusted
            )
        for family in (pvalues, level_p):
            for feature, adjusted in holm(family).items():
                target = entry["moderators"] if feature in pvalues else entry["levels"]
                target[feature]["holm_p_within_kind"] = adjusted
        entry["curator_random_intercept"] = random_intercept(contrasts, curator_of)
        entry["selector"] = selector_cv(contrasts, covered, curator_of)
        if name.split("|")[1] == "P-TAB":
            study = name.split("|")[0]
            labels = ["E1", "E1b", "E3"] if study == "E1+E3" else [study]
            key = name.split("|", 1)[1]
            attempted: set[str] = set()
            for label in labels:
                attempted |= set(inputs["studies"][label]["attempted_clusters"].get(key, []))
            entry["missingness"] = missingness(set(contrasts), attempted, covered)
        report["arms"][name] = entry
    ptab = {n: set(c) for n, c in arms.items() if n.split("|")[1] == "P-TAB"}
    report["cross_study_overlap"] = {
        name: sorted(ptab[name] & ptab[f"E1+E3|{name.split('|', 1)[1]}"])
        for name in sorted(ptab)
        if name.startswith("E4|") and f"E1+E3|{name.split('|', 1)[1]}" in ptab
    }
    refuse_reserved(root, set().union(*arms.values()) if arms else set())
    report["attempts"] = {label: body["attempts"] for label, body in inputs["studies"].items()}
    return report


def curators_of(root: Path) -> dict[str, str]:
    """Curator of each cluster from the registered mappings (default: the cluster itself)."""
    mapping: dict[str, str] = {}
    for study in sorted((root / EVIDENCE).glob("exploratory-*/group_cluster_mapping.json")):
        mapping.update(json.loads(study.read_text()).get("curators", {}))
    return mapping


def _write(path: Path, body: dict[str, Any]) -> None:
    path.write_text(json.dumps(body, indent=2, sort_keys=True) + "\n")


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    sub = parser.add_subparsers(dest="step", required=True)
    export = sub.add_parser("export", help="per-cluster contrasts from the durable store")
    export.add_argument("--store", type=Path, required=True)
    desc = sub.add_parser("descriptors", help="label-free descriptors from the local views")
    desc.add_argument("--views", type=Path, required=True)
    run = sub.add_parser("analyse", help="the registered analysis on the committed inputs")
    run.add_argument(
        "--output", type=Path, default=Path(f"{STUDIES}/exploratory_x1_report_a1_2026-12-11.json")
    )
    args = parser.parse_args(argv)
    if args.step == "export":
        body = export_inputs(args.root, args.store)
        _write(args.root / INPUTS, body)
        print(f"{len(body['groups'])} P-TAB groups -> {INPUTS}")
    elif args.step == "descriptors":
        inputs = json.loads((args.root / INPUTS).read_text())
        body = extract_descriptors(args.root, args.views, inputs["groups"])
        _write(args.root / DESCRIPTORS, body)
        failed = sum(1 for d in body["groups"].values() if "failure" in d)
        print(f"{len(body['groups'])} groups, {failed} failed -> {DESCRIPTORS}")
    else:
        report = analyse(args.root, curators_of(args.root))
        _write(args.root / args.output, report)
        modelled = sum(1 for a in report["arms"].values() if a["status"] == "modelled")
        print(f"{len(report['arms'])} arms, {modelled} modelled -> {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
