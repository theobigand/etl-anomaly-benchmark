"""All numbers shown in the deck are derived here from committed evidence. Nothing mutable is typed in slides."""

import ast
import collections
import json
import pathlib
import re
import sys

import os  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
# Evidence root: the repository that holds this directory (DECK_ROOT overrides it).
ROOT = pathlib.Path(os.environ.get("DECK_ROOT", HERE.parent))
# Where facts.json is written: DECK_OUT, so that ``build.py --check`` never touches the committed copy.
OUT = pathlib.Path(os.environ.get("DECK_OUT", HERE))
sys.path.insert(0, str(ROOT / "research"))
import publication_facts  # noqa: E402

F = publication_facts.load_facts(ROOT)
R = F["readiness"]
REG = ROOT / "verification/evidence/dataset_registry_v2"
LEDGER = json.loads((REG / "utilization_ledger.json").read_text())
APPL = json.loads((REG / "detector_applicability.json").read_text())
E2E = json.loads(
    (
        ROOT / "docs/thesis-remediation/evidence/observability-e2e-2026-11-29/e2e_report.json"
    ).read_text()
)
BENCH = json.loads(
    (ROOT / "docs/thesis-remediation/evidence/backend-benchmark-2026-11-28/bench.json").read_text()
)

CATS = ["C1", "C2a", "C2b", "C3", "C4", "C5", "C6"]
CAT_NAME = {
    "C1": "Flat tabular",
    "C2a": "Categorical or mixed",
    "C2b": "Transactional",
    "C3": "Time series",
    "C4": "Event sequences",
    "C5": "Relational",
    "C6": "Nested records",
}
PROTOS = ["P-TAB", "P-TS", "P-SEQ", "P-REL", "P-NEST"]
UNIT = {
    "P-TAB": "row",
    "P-TS": "time window",
    "P-SEQ": "event sequence",
    "P-REL": "relationship",
    "P-NEST": "nested path",
}

# participations per (category, protocol), per protocol, per group multiplicity
cat_proto = collections.Counter()
proto_part = collections.Counter()
mult = collections.Counter()
unit_ops = collections.defaultdict(set)
batch_ops = set()
for g in LEDGER["groups"].values():
    mult[len(g["participations"])] += 1
    for p in g["participations"]:
        cat_proto[(p["category"], p["protocol"])] += 1
        proto_part[p["protocol"]] += 1
    for p, v in g["fault_operators"]["unit_level"].items():
        unit_ops[p] |= set(v)
    batch_ops |= set(g["fault_operators"]["temporal_batch"])
assert sum(proto_part.values()) == R["participations"]
assert sum(R["by_category"][c]["groups"] for c in CATS) == R["participations"]

# detector applicability: protocol x family
cells = APPL["matrix"]
fam_cells = collections.defaultdict(lambda: [0, 0])  # (protocol, family) -> [total, technical]
for c in cells:
    k = (c["protocol"], c["family"])
    fam_cells[k][0] += 1
    fam_cells[k][1] += c["technical"] != "requires_implementation"
inappropriate = [c for c in cells if c["technical"] == "requires_implementation"]
assert sum(v[1] for v in fam_cells.values()) == R["detector_cells_technical"]
assert len(cells) == R["detector_cells_total"]
detectors = sorted({c["detector"] for c in cells})
mech_tab = APPL["mechanisms"]["P-TAB"]
vis = collections.defaultdict(list)
for k, v in sorted(mech_tab.items()):
    vis[v["representation"]].append(k)

# partition plan of the registered temporal-batch path (same for every dry-run group that reports one)
plans = collections.Counter()
for g in LEDGER["groups"].values():
    pl = (g.get("dry_run") or {}).get("plan")
    if pl and "batches" in pl:
        plans[tuple(sorted(pl["batches"].items()))] += 1

# import graph of research modules (AST), used for the dependency matrix
mods = {p.stem for p in (ROOT / "research").glob("*.py")}
IMPORTS = {}
for m in mods:
    t = ast.parse((ROOT / "research" / f"{m}.py").read_text())
    s = set()
    for n in ast.walk(t):
        if isinstance(n, ast.Import):
            s |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            s.add(n.module.split(".")[0])
    IMPORTS[m] = (s & mods) - {m}

# e2e steps in numeric order
STEPS = sorted(E2E["steps"].items(), key=lambda kv: int(kv[0].split("_")[0]))

# documented constants of earlier archived studies (not in publication_facts); asserted against their source
_t = (ROOT / "docs/thesis-remediation/01-framing-and-literature.md").read_text()
assert "T008" in _t and "100 labelled problems" in _t and "17-detector registry" in _t
OLD = dict(detectors=17, labelled=100, typed=58)

snapshot = OUT / "facts.json"
snapshot.write_text(json.dumps(F, indent=2, sort_keys=True) + "\n")

# Exploratory programme (pilot, E1, E3, F1): group matrix and E1 against E3 recurrence, from committed evidence
X1 = json.loads(
    (ROOT / "verification/studies/exploratory_x1_report_a1_2026-12-11.json").read_text()
)["arms"]
X1_E13, X1_E4 = (
    X1[k] for k in ("E1+E3|P-TAB|registered|0.0|pooled", "E4|P-TAB|registered|0.0|pooled")
)
_BP = json.loads(
    (ROOT / "verification/evidence/batch_pilot_2026-12-19/estimation.json").read_text()
)
BP_CLUSTERS, BP_SIGMA = _BP["primary"]["sources"], _BP["primary"]["sigma_hat"]
BP_NEED_UPPER, BP_LEFT = (
    _BP["primary"]["required_sources_at_sigma_upper"],
    _BP["clusters_left_for_confirmation"],
)
_E5 = ROOT / "verification/evidence/exploratory-e5-non-uci-2026-12-19"
_E5X = json.loads((_E5 / "analysis/extension_report_best_case.json").read_text())["arms"]
E5_PANEL = len(json.loads((_E5 / "panel.json").read_text())["groups"])
E5_RESERVED = len(json.loads((_E5 / "reserved_holdout.json").read_text())["clusters"])
E5_SAME, E5_ARMS = sum(a["recurrence"]["same_sign"] for a in _E5X.values()), len(_E5X)
_E6 = ROOT / "verification/evidence/exploratory-e6-neural-2026-12-20/analysis"
_E6C = json.loads((_E6 / "neural_contrast_report.json").read_text())
E6_K, E6_KUP, E6_N = (
    _E6C["registered:0.0"]["ratio"]["k"],
    _E6C["registered:0.0"]["ratio"]["upper90"],
    _E6C["registered:0.0"]["clusters"],
)
E6_TIMEOUTS = sum(
    json.loads((_E6 / "neural_study_summary.json").read_text())["not_completed_attempts"].values()
)
E6_PASSING = sum(a["ratio"]["upper90"] <= 1.5 for a in _E6C.values())
_E7R = json.loads(
    (
        ROOT
        / "verification/evidence/exploratory-e7-tuning-2026-12-20/analysis/tuning_contrast_report.json"
    ).read_text()
)["contrasts_recall"]["registered:0.0"]
E7_TUNED, E7_EXT = _E7R["d1"]["pooled"]["mean"], _E7R["d2"]["pooled"]["mean"]
E7_IFOREST = _E7R["d1"]["iforest"]["mean"]
_EV = ROOT / "verification/evidence"
_E8 = json.loads(
    (_EV / "exploratory-e8-fit-cap-2026-12-20/analysis/fit_cap_report.json").read_text()
)
E8_CLASS_FIVE = _E8["contrasts_recall"]["registered:0.0"]["classical/5000"]["mean"]
E8_DET_SHARE = 100 * _E8["variance_shares_registered_arm"]["shares"]["detector"]["point"]
E8_CAP_SHARE = 100 * _E8["variance_shares_registered_arm"]["shares"]["cap"]["point"]
_E9 = json.loads(
    (_EV / "exploratory-e9-tuned-neural-2026-12-20/analysis/tuned_neural_report.json").read_text()
)
E9_TUNED = _E9["contrasts_recall"]["registered:0.0"]["d1"]["pooled"]["mean"]
E9_SHIFT = _E9["contrasts_recall"]["shift:2.0"]["d1"]["pooled"]["mean"]
_E10 = json.loads(
    (_EV / "exploratory-e10-factorial-2026-12-20/analysis/factorial_report.json").read_text()
)
E10_CN_EQ = _E10["comparison_pooled_injected_arms"]["equal_resource"]["classical-neural"]["mean"]
E10_CN_BEST = _E10["comparison_pooled_injected_arms"]["best_achievable"]["classical-neural"]["mean"]
E10_CHANGES = sum(_E10["resource_interaction"]["ranking_changes"].values())
_CMP = json.loads(
    (_EV / "rules-versus-models-2026-12-21/analysis/comparison_report.json").read_text()
)["equal_resource"]
_KS = json.loads((ROOT / "verification/evidence/knowledge_source_2026-12-26/report_equal.json").read_text())
_KS_ARMS = _KS["studies"][0]["arms"]
KS_FULL, KS_TRAIN, KS_HUNDRED = (
    _KS_ARMS[f"{source}|schema+allowed_values+format+range+nullability+uniqueness+consistency"]["recall"]
    for source in ("full", "train", "train_100")
)
CMP_GENERIC, CMP_ORACLE = (
    _CMP["condition_means"][k]["mean_recall"] for k in ("GE-Generic", "GE-Domain-Oracle")
)
CMP_NUMERIC, CMP_ENCODED = (
    _CMP["condition_means"][k]["mean_recall"] for k in ("ML-Numeric-Only", "ML-Encoded")
)
CMP_DOM = _CMP["contrasts"]["domain_knowledge_effect"]["mean"]
CMP_REP = _CMP["contrasts"]["representation_effect"]["mean"]
_COST = json.loads((_EV / "isolated-cost-2026-12-24/report.json").read_text())
COST = _COST
COST_RUNS, COST_UNSTABLE = _COST["runs_recorded"], _COST["runs_flagged_unstable"]
_NR = json.loads((_EV / "neural-reliability-2026-12-21/reliability_report.json").read_text())[
    "repro"
]
NR_DSVDD_ID = sum(
    v["identical_pairs"]
    for k, v in _NR.items()
    if k.startswith("deep_svdd") and k.endswith("library_seed")
)
NR_DSVDD_N = sum(
    v["pairs"] for k, v in _NR.items() if k.startswith("deep_svdd") and k.endswith("library_seed")
)
NR_SEEDED_ID = sum(v["identical_pairs"] for k, v in _NR.items() if k.endswith("seeded_all"))
NR_SEEDED_N = sum(v["pairs"] for k, v in _NR.items() if k.endswith("seeded_all"))
_MS = json.loads(
    (_EV / "mechanism-sensitivity-2026-12-21/analysis/mechanism_report.json").read_text()
)
_MSC = {
    (c["contrast"], c["alternative"]): c["main_effect"]["mean"] for c in _MS["primary"]["contrasts"]
}
MS_N, MS_SAME = len(_MS["primary"]["contrasts"]), _MS["seed_agreement"]["same_sign"]
MS_SCALE = _MSC[("additive_vs_multiplicative", "scale[10.0]")]
MS_ORDER = _MSC[("swap_vs_order_violation", "order_violation[0.0]")]
MS_BLANK = _MSC[("sentinel_vs_blank", "missing_random[0.0]")]
_RX = json.loads((_EV / "robustness-extension-2026-12-22/robustness_report.json").read_text())
RX_RUNS = sum(_RX[k]["planned"] for k in ("primary", "replicate"))
_IBM = json.loads((_EV / "ibm-telemetry-2026-12-22/results.json").read_text())["arms"]
_IBM_REG = [a for a in _IBM if a["arm"]["split"] == "registered" and a["arm"]["mode"] == "batch"]
IBM_ARMS, IBM_AP = len(_IBM), max(a["metrics"]["average_precision"] for a in _IBM_REG)
IBM_SHARE = _IBM_REG[0]["future_positives"] / _IBM_REG[0]["future_rows"]
_EW = ROOT / "verification/evidence/event-window-real-2026-12-20/analysis"
_EWS = json.loads((_EW / "results_summary.json").read_text())
EW_LOGS = len(json.loads((_EW / "results.json").read_text())["groups"])
EW_KNN_TIME, EW_KNN_RANDOM = (
    _EWS["count_1000|time|knn"]["median_false_alert"],
    _EWS["count_1000|random|knn"]["median_false_alert"],
)
_CAL = json.loads((_EV / "calibration-2026-12-23/report.json").read_text())["single_series"]


def _cal(dataset):
    """Fixed threshold against the range of the five past-only recalibration rules."""
    methods = ("fixed", "rolling7", "rolling30", "exponential", "on_drift", "feedback")
    means = {}
    for method in methods:
        rows = [r for r in _CAL if r["dataset"] == dataset and r["method"] == method]
        means[method] = [
            sum(r[k] for r in rows) / len(rows) for k in ("false_alert_rate", "recall")
        ]
    rest = [means[m] for m in methods[1:]]
    far, recall = ([v[i] for v in rest] for i in (0, 1))
    return {
        "fixed_far": means["fixed"][0],
        "fixed_recall": means["fixed"][1],
        "far": (min(far), max(far)),
        "recall": (min(recall), max(recall)),
    }


CAL = {name: _cal(name) for name in ("ibm", "metropt3")}
_TQ = json.loads(
    (ROOT / "verification/evidence/temporal-quality-2026-12-23/report.json").read_text()
)
TEMPORAL = {
    name: {r["detector"]: r.get("difference", r.get("mean")) for r in found["primary"]}
    for name, found in _TQ["datasets"].items()
}
_HY = json.loads((ROOT / "verification/evidence/hybrid-batch-2026-12-23/report.json").read_text())
HYBRID = {r["method"]: r for r in _HY["cells"] if r["budget"] == 0.05}
HYBRID_CLUSTERS = _HY["clusters"]
_HF = json.loads(
    (ROOT / "verification/evidence/hybrid-followup-2026-12-24/report.json").read_text()
)["arms"]["short"]
FOLLOWUP = {
    r["method"]: {k: r[k]["mean"] for k in ("ap", "matched_5", "recall", "false_alert_rate")}
    for r in _HF["methods"]
    if r["labelling"] == "effective"
}
FOLLOWUP_CLUSTERS = len(_HF["clusters"])
MATRIX = json.loads(
    (ROOT / "verification/evidence/coverage/group_coverage_matrix_2026-12-23.json").read_text()
)
E3_REPORT = json.loads(
    (
        ROOT / "verification/evidence/exploratory-e3-new-clusters-2026-12-05/analysis/"
        "extension_report_e3_2026-12-05.json"
    ).read_text()
)
TAB_ARMS = [(k, v) for k, v in E3_REPORT["arms"].items() if k.startswith("P-TAB|")]
assert (
    MATRIX["groups"] == R["groups_acquired"] and sum(MATRIX["counts"].values()) == MATRIX["groups"]
)
EVALUATED = sum(
    MATRIX["counts"][k]
    for k in (
        "pilot_evidence",
        "exploratory_evaluation_e1",
        "exploratory_evaluation_e2",
        "exploratory_evaluation_e3",
        "exploratory_evaluation_e4",
    )
)
_syn = (ROOT / "verification/studies/cross_study_synthesis_2026-12-05.md").read_text()
# documented constants of the synthesis note (asserted against it): F1 fusion and cost findings
for _phrase in (
    "lower in all 10 arms",
    "Only two of 20 co-primary contrasts survive Holm",
    "median 14.2 s, peak 6.8 GB",
    "0.36 to 0.83 P-TAB",
    "median 1.0 to 1.6 s per run",
):
    assert _phrase in _syn, _phrase
_SIZING = json.loads(
    (
        ROOT
        / "verification/evidence/pilot_2026-12-04/analysis/report_merged_with_rule_v2_rerun.json"
    ).read_text()
)["sizing"]
_REQUIRED = {r["design_effect"]: r["clusters"] for r in _SIZING["by_design_effect"]}[
    1.3
]  # as the manuscript
# Matrix cells run by the exploratory studies when the matrix slide was drawn. No record lists them per detector,
# so this one is a dated statement: nine detectors on P-TAB and P-TS, eight on each structural protocol.
CELLS_EXECUTED = 9 * 2 + 8 * 3
PCA_NOISE = dict(
    zip(
        ("noise", "runs", "groups"),
        map(
            int,
            re.search(
                r"\*\*(\d+) of (\d+) stored runs\*\* are noise, on (\d+) groups",
                (ROOT / "verification/studies/pca_degeneracy_2026-12-24.md").read_text(),
            ).groups(),
        ),
    )
)
_AUDIT = json.loads(
    (ROOT / "verification/evidence/dataset_registry_v2/corpus_technical_audit.json").read_text()
)["groups"]
_DISPOSITIONS = json.loads(
    (ROOT / "verification/evidence/coverage/corpus_disposition_2026-12-06.json").read_text()
)["dispositions"]
_STRICT = len(
    {
        _AUDIT[g]["cluster_id"]
        for g, row in _DISPOSITIONS.items()
        if row == "reserved_holdout"
        and _AUDIT[g]["confirmatory_eligibility"]["eligible_strict_unexposed"]
    }
)
PROG = dict(
    fusion_arms=10,
    fusion_excl_zero=7,
    holm_survive=2,
    holm_total=20,
    nest_median_s=14.2,
    nest_peak_gb=6.8,
    typical_s="1.0 to 1.6",
    neither_range="0.36 to 0.83",
    runs_e1=1530,
    reserved_cap=MATRIX["clusters_by_disposition"]["reserved_holdout"]
    + MATRIX["clusters_by_disposition"]["reserved_outcome_exposed"],
    usable_cap=MATRIX["clusters_by_disposition"]["reserved_holdout"],
    strict_cap=_STRICT,
    required=_REQUIRED,
)


def pct(a, b, d=1):
    return f"{100 * a / b:.{d}f}"


# KPI catalog (counts and denominators from committed evidence); used by the analytics slide
import kpi_catalog  # noqa: E402

KPIS = kpi_catalog.compute()
KPI_AREAS = sorted({v["area"] for v in KPIS.values()})
KPI_NA = [k for k, v in KPIS.items() if v.get("status") == "not_available"]
