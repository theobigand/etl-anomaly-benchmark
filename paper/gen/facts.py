"""Write build/facts.tex (macros), build/facts.json and the generated table bodies.

Every number that the manuscript quotes and that can change is produced here from
research/publication_facts.py or from committed evidence files. Nothing is typed by hand in main.tex.
Run with the etl-benchmark interpreter from anywhere:  python gen/facts.py
"""
from __future__ import annotations

import csv
import gzip
import json
import re
import statistics
from collections import Counter
from pathlib import Path

from common import BUILD, EVID, FIGS, NAMES, ROOT, V2

import publication_facts  # noqa: E402
import full_registry_summary as frs  # noqa: E402
import paper_tables as pt  # noqa: E402
import pipeline_batch as pb  # noqa: E402
import pipeline_batch_summary as pbs  # noqa: E402
import target_framework as tf_b  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

BUILD.mkdir(exist_ok=True)
M: dict[str, str] = {}
RAW: dict[str, object] = {}


def put(name: str, value, fmt: str | None = None) -> None:
    """Register macro \\name; ``fmt`` is a format spec, numbers get thousands separators."""
    for d, w in zip("0123456789", ["Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"]):
        name = name.replace(d, w)
    if fmt is not None:
        text = format(value, fmt)
        if fmt.startswith("+"):
            text = text.replace("-", "$-$")
    elif isinstance(value, int):
        text = f"{value:,}".replace(",", "\\,")
    else:
        text = str(value)
    M[name] = text
    RAW[name] = value


def j(path: Path):
    return json.loads(path.read_text())


facts = publication_facts.load_facts(ROOT)
(BUILD / "publication_facts.json").write_text(json.dumps(facts, indent=1, sort_keys=True))
R, V, O, A2 = facts["readiness"], facts["verification"], facts["observability"], facts["aiops_v2"]
assert facts["scientific_freeze_active"] is True and R["groups_executed"] == 0

# ---------------------------------------------------------------- corpus
put("nGroups", R["groups_acquired"]); put("nClusters", R["clusters_total"])
put("nPart", R["participations"]); put("nExecuted", R["groups_executed"])
_mx = json.loads((ROOT / "verification/evidence/coverage/group_coverage_matrix_2026-12-23.json").read_text())
assert _mx["groups"] == R["groups_acquired"]
put("nEval", sum(_mx["counts"][k] for k in ("pilot_evidence", "exploratory_evaluation_e1", "exploratory_evaluation_e2", "exploratory_evaluation_e3", "exploratory_evaluation_e4")))
_rc, _rk = _mx["counts"], _mx["clusters_by_disposition"]
put("nReservedGr", _rc["reserved_holdout"] + _rc["reserved_outcome_exposed"])
put("nReservedCl", _rk["reserved_holdout"] + _rk["reserved_outcome_exposed"])
put("nUsableCl", _rk["reserved_holdout"])
put("nTechExec", R["groups_technically_executable"]); put("nApprovedTB", R["groups_executable"])
put("nDryPass", R["participations_dry_run_passed"]); put("nDryTotal", R["participations_dry_run_total"])
put("nRelViews", R["relational_views_verified"])
put("nCellsTech", R["detector_cells_technical"]); put("nCellsTotal", R["detector_cells_total"])
put("nCellsApproved", R["detector_cells_approved"])
put("nExposed", R["clusters_outcome_exposed"]); put("nPlumbing", R["clusters_plumbing_exposed"])
put("nDryFail", R["participations_dry_run_total"] - R["participations_dry_run_passed"])

ledger = j(V2 / "utilization_ledger.json")
groups = ledger["groups"]
sa = {k: v for k, v in j(V2 / "source_attributes.json").items() if not k.startswith("_")}
views = j(V2 / "experimental_views.json")
put("nViews", len(views))
nfiles = sum(len(v["files"]) for v in views.values())
nrows = sum(f["rows"] for v in views.values() for f in v["files"].values())
put("nViewFiles", nfiles); put("nViewRows", round(nrows / 1e6, 1), ".1f")
multi = [g for g, r in groups.items() if len(r["participations"]) > 1]
put("nMultiGroups", len(multi))
put("nDomains", len({v["domain"] for v in sa.values()}))
put("nCurators", len({v["curator"] for v in sa.values()}))
put("nSchemaFam", len({v["schema_family"] for v in sa.values()}))
dom = Counter(v["domain"] for v in sa.values())
put("nDomainsSingle", sum(1 for c in dom.values() if c == 1))
cur = Counter(v["curator"] for v in sa.values())
put("nUciGroups", cur["uci"])
put("nNatLabels", sum(1 for r in groups.values() if r["natural_labels"]))

cats = ["C1", "C2a", "C2b", "C3", "C4", "C5", "C6"]
bycat = ledger["summary"]["by_category"]
for c in cats:
    k = c.replace("a", "A").replace("b", "B")
    put(f"cat{k}G", bycat[c]["groups"]); put(f"cat{k}K", bycat[c]["clusters"])
    put(f"cat{k}E", bycat[c]["stages"]["executable"])
    put(f"cat{k}N", bycat[c]["natural_labels"])
byproto = ledger["summary"]["by_protocol"]
for p in ["P-TAB", "P-TS", "P-SEQ", "P-REL", "P-NEST"]:
    k = p.replace("-", "")
    put(f"pro{k}G", byproto[p]["groups"])
RAW["bycat"] = {c: {"groups": bycat[c]["groups"], "clusters": bycat[c]["clusters"],
                    "exec": bycat[c]["stages"]["executable"], "nat": bycat[c]["natural_labels"],
                    "exposed": bycat[c]["previous_exposure"]} for c in cats}
RAW["byproto"] = {p: byproto[p]["groups"] for p in byproto}
RAW["byproto_exec"] = {p: byproto[p]["stages"]["executable"] for p in byproto}

coh = R["allocation_cohorts"]
for key, nm in [("unit_pilot_candidate", "Pilot"), ("strict_confirmatory_holdout", "Hold"),
                ("technical_plumbing_calibration", "Plumb"),
                ("below_floor_descriptive_or_sensitivity", "Floor"),
                ("outcome_exposed_exploratory", "Exposed")]:
    put(f"coh{nm}K", coh[key]["clusters"]); put(f"coh{nm}G", coh[key]["groups"])
    put(f"coh{nm}B", coh[key]["temporal_batch_overlap_groups"])
RAW["cohorts"] = coh

# group -> cohort for the provenance matrix
audit = j(V2 / "corpus_technical_audit.json")
CODE = {"unit_pilot_candidate": "P", "strict_confirmatory_holdout": "H",
        "technical_plumbing_calibration": "T", "below_floor_descriptive_or_sensitivity": "F",
        "outcome_exposed_exploratory": "X"}
rows = []
for gid in sorted(groups):
    g = groups[gid]
    a = audit["groups"][gid]
    role = a["confirmatory_eligibility"]["allocation_role"]
    rows.append({
        "id": gid, "cluster": g["cluster"], "cats": g["categories"],
        "protocols": g["protocols"], "cohort": CODE[role],
        "tb": g["stages"]["executable"]["status"] == "yes",
        "tech": bool(g["readiness"]["technically_executable"]),
        "domain": sa[gid]["domain"], "curator": sa[gid]["curator"],
        "rows": sum(f["rows"] for f in views[gid]["files"].values()) if gid in views else None,
    })
RAW["matrix"] = rows
(BUILD / "matrix.json").write_text(json.dumps(rows, indent=0))
assert len(rows) == R["groups_acquired"]
put("nTBgroups", sum(r["tb"] for r in rows))
assert RAW["nTBgroups"] == R["groups_executable"]

# ---------------------------------------------------------------- verification and platform
for k, n in [("fast_tests", "FastTests"), ("real_tests", "RealTests"), ("faults", "Faults"),
             ("mutation_killed", "MutKilled"), ("mutation_total", "MutTotal"),
             ("mutation_survived", "MutSurv"), ("scientific_killed", "SciKilled"),
             ("scientific_total", "SciTotal"), ("focused_records_current", "FocCur"),
             ("focused_records_total", "FocTot")]:
    put("v" + n, V[k])
put("vMutPct", 100 * V["mutation_killed"] / V["mutation_total"], ".1f")
put("vSciPct", 100 * V["scientific_killed"] / V["scientific_total"], ".1f")
put("oSteps", O["e2e_steps_verified"]); put("oAlerts", O["alerts_received"])
put("oShots", len(O["screenshots"]))
put("oDuck", O["duckdb_100k_s"], ".2f"); put("oSpark", O["spark_100k_s"], ".2f")
put("oOverhead", O["telemetry_overhead_1k_pct"], ".1f")
e2e = j(ROOT / "docs/thesis-remediation/evidence/observability-e2e-2026-11-29/e2e_report.json")
RAW["e2e_keys"] = list(e2e.keys())
RAW["e2e_steps"] = e2e["steps"]
(BUILD / "e2e_steps.json").write_text(json.dumps(e2e["steps"], indent=1))

put("aEpisodes", A2["episodes_total"]); put("aTrain", A2["episodes"]["train"])
put("aVal", A2["episodes"]["val"]); put("aTest", A2["episodes"]["test"])
put("aNlpAll", A2["nlp_word_logreg_macro_f1"], ".3f")
put("aNlpSeen", A2["nlp_seen_macro_f1"], ".3f"); put("aNlpUnseen", A2["nlp_unseen_macro_f1"], ".3f")
put("aMrr", A2["retrieval_mrr"], ".3f"); put("aMrrDom", A2["retrieval_domain_mrr"], ".3f")
# trivial alerting at the test prevalence: 138 incidents and 64 healthy episodes
from scipy.stats import hypergeom  # noqa: E402

_inc, _ok = 138, 64
assert _inc + _ok == sum((A2["episodes"]["test"],))
_h = A2["fusion_test"]["hybrid"]
_tph, _fph = round(_h["recall"] * _inc), round(_h["fpr"] * _ok)
_na = _tph + _fph
put("bsHybFp", _fph); put("bsAlerts", _na); put("bsAlwaysFone", 2 * _inc / (2 * _inc + _ok), ".3f")
_etp = _na * _inc / (_inc + _ok)
_q = hypergeom(_inc + _ok, _inc, _na).ppf([0.025, 0.975])
put("bsRandRecall", _etp / _inc, ".3f"); put("bsRandPrec", _etp / _na, ".3f"); put("bsRandFone", 2 * _etp / (_na + _inc), ".3f")
put("bsRandFab", 100 * (_na - _etp) / _ok, ".1f")
put("bsRandFoneLo", 2 * _q[0] / (_na + _inc), ".3f"); put("bsRandFoneHi", 2 * _q[1] / (_na + _inc), ".3f")
put("bsRandFabLo", 100 * (_na - _q[1]) / _ok, ".1f"); put("bsRandFabHi", 100 * (_na - _q[0]) / _ok, ".1f")
ft = A2["fusion_test"]
for cfg, tag in [("data_only", "Data"), ("logs_only", "Logs"), ("metrics_traces", "MT"),
                 ("all_telemetry", "All"), ("hybrid", "Hyb")]:
    put(f"fRec{tag}", ft[cfg]["recall"], ".3f"); put(f"fFab{tag}", ft[cfg]["false_alert_burden_per_100"], ".1f")
    put(f"fPrec{tag}", ft[cfg]["precision"], ".3f"); put(f"fAuprc{tag}", ft[cfg]["auprc"], ".3f")
fd = A2["fusion_domain_recall"]
put("fSilentMT", fd["metrics_traces"]["silent_data_quality"], ".2f")
put("fInfraData", fd["data_only"]["infra_ops"], ".2f")
put("fSilentData", fd["data_only"]["silent_data_quality"], ".2f")
mm = A2["missing_modality"]
put("fMissN", mm["missing_modality_test_count"]); put("fMissRec", mm["missing_recall"], ".2f")
re_ = A2["reassessment"]
put("rPreAuprc", re_["pre_onset_prediction"]["test_auprc"], ".3f")
put("rProgRec", re_["pre_onset_prediction"]["progressive_degradation_recall"], ".2f")
put("rSuddenRec", re_["pre_onset_prediction"]["sudden_fault_recall"], ".2f")
put("rCoverage", re_["root_cause_abstention"]["coverage"], ".3f")
put("rDiag", re_["root_cause_abstention"]["diagnosed"]); put("rIncid", re_["root_cause_abstention"]["test_incidents"])
put("rTop1", re_["root_cause_abstention"]["top1_precision_over_diagnosed"], ".3f")
put("rStatus", re_["status"].replace("_", " "))
if A2.get("aiops_v1") or facts.get("aiops_v1"):
    v1 = facts["aiops_v1"]
    put("a1Covered", v1["incidents_covered"]); put("a1Total", v1["incidents_total"])
    put("a1Prec", v1["root_cause_precision"], ".2f")

# ---------------------------------------------------------------- archived development benchmark
syn = frs.synthetic_matrix(EVID, EVID / "full_registry")
RAW["syn"] = syn.round(4).to_dict()
for det, tag in [("isolation_forest", "IF"), ("ocsvm", "OC"), ("dif", "DIF"), ("zscore", "Z"), ("iqr", "IQR"),
                 ("lunar", "Lunar"), ("great_expectations", "GE"), ("vae", "VAE"), ("ecod", "ECOD"), ("hbos", "HBOS")]:
    for ty, tt in [("multivariate_outlier", "Mv"), ("univariate_outlier", "Uv"), ("missing_value", "Miss"),
                   ("temporal_drift", "Drift"), ("duplicate", "Dup"), ("invalid_format", "Fmt")]:
        put(f"syn{tag}{tt}", syn.loc[det, ty], ".2f")
put("synDriftDetector", syn.loc["drift"].max(), ".2f")
put("synDedupDup", syn.loc["transform_dedup", "duplicate"], ".2f")

typed = frs.merged_typed(EVID / "typed_injection" / "runs", EVID / "full_registry" / "typed_deep" / "runs")
put("nTyped", len(typed))
stack = {}
for name, f in typed.items():
    for det in f.index:
        for ty in f.columns:
            stack.setdefault((det, ty), []).append(float(f.loc[det, ty]))
typed_med = pd.DataFrame({ty: {det: statistics.median(stack[(det, ty)]) for det in syn.index if (det, ty) in stack}
                          for ty in syn.columns})
typed_med.to_json(BUILD / "typed_median.json")
RAW["typed_med"] = typed_med.round(4).to_dict()
for det, tag in [("isolation_forest", "IF"), ("zscore", "Z"), ("lunar", "Lunar"), ("iqr", "IQR"),
                 ("great_expectations", "GE")]:
    for ty, tt in [("multivariate_outlier", "Mv"), ("univariate_outlier", "Uv"), ("missing_value", "Miss"),
                   ("temporal_drift", "Drift")]:
        put(f"typ{tag}{tt}", typed_med.loc[det, ty], ".2f")

lab = j(EVID / "labelled_pool" / "labelled_results.json")
def tab(p): return pd.DataFrame(p["data"], p["index"], p["columns"])
pr = pd.concat([tab(lab["pr_auc"]), tab(lab["deep"]["pr_auc"])])
RAW["pool_ap"] = pr.round(4).to_dict()
put("nLabelled", lab["problems"])
for det, tag in [("ecod", "ECOD"), ("ocsvm", "OC"), ("hbos", "HBOS"), ("dif", "DIF"), ("isolation_forest", "IF"),
                 ("zscore", "Z"), ("great_expectations", "GE")]:
    put(f"pool{tag}", pr.loc[det, "median"], ".3f")
put("poolMax", pr["median"].max(), ".3f"); put("poolMin", pr["median"].min(), ".3f")

# generated table bodies (reuse of the repository's own table generators)
(BUILD / "tab_pool.tex").write_text(pt.pool_rows())
(BUILD / "tab_cost.tex").write_text(pt.cost_rows())
(BUILD / "tab_contam.tex").write_text(pt.contamination_rows())
(BUILD / "tab_fixed.tex").write_text(pt.fixed_rows())
(BUILD / "tab_clustered.tex").write_text(pt.clustered_rows())

# batch plumbing pilot
src = pbs.load(EVID / "pipeline_batch" / "pilot")
sm = pbs.summarise(src)
put("bSources", len(sm["sources"]))
(BUILD / "batch_summary.json").write_text(json.dumps(sm, indent=1, sort_keys=True))
RAW["batch"] = sm
for m_, tag in [("partial_load", "Partial"), ("duplicate_load", "Dup"), ("null_spike", "Null"),
                ("schema_drop", "Schema"), ("stale_batch", "Stale")]:
    put(f"bB1{tag}", sm["B1_share_of_sources_recall_ge_0.9"][m_] * 100, ".0f")
# B2 and B3 are read with the best learned variant of either batch profile (protocol amendment 1,
# verification/pipeline_batch_faults.md); the full-profile reading is kept beside it.
_compact = EVID / "pipeline_batch" / "pilot_compact"
_both = pbs.load(EVID / "pipeline_batch" / "pilot", _compact)
sme = pbs.summarise(_both)
put("bCompactSources", len(list(_compact.glob("uci_*.json"))))
assert sme["B3_best_family_by_mechanism"] == sm["B3_best_family_by_mechanism"]
for _tag, _s in (("", sme), ("Full", sm)):
    for _m, _n in (("silent_corruption", "Silent"), ("distribution_shift", "Shift")):
        put("bB2" + _n + _tag, _s["B2_rules_vs_best_learned"][_m]["median_gap"], "+.2f")
        put("bB2" + _n + "Share" + _tag, _s["B2_rules_vs_best_learned"][_m]["share_ge_0.2"] * 100, ".0f")
put("bB4LearnEither", sme["B4_mean_recall_change_contaminated_minus_clean"]["learned"], "+.3f")
_levels = {"silent_corruption": ("0", "1", "2"), "distribution_shift": ("0",)}
RAW["batch_gaps"] = {}
for _m, _lv in _levels.items():
    for _src in _both:
        _arm = _src["arms"]["clean_reference"]
        _rule = pbs.recall(_arm, "constraint_rules", _m, _lv)
        _full = max(pbs.recall(_arm, d, _m, _lv) for d in pb.LEARNED if d in _arm["detectors"])
        _either = max(pbs.recall(_arm, d, _m, _lv) for d in (*pb.LEARNED, *pb.COMPACT) if d in _arm["detectors"])
        RAW["batch_gaps"].setdefault(_m, []).append(
            {"source": _src["id"].replace("uci:", "UCI "), "rule": _rule, "full": _full - _rule,
             "either": _either - _rule, "compact": any("compact" in d for d in _arm["detectors"])})
put("bRulesShiftLow", float(np.median([g["rule"] for g in RAW["batch_gaps"]["distribution_shift"]])), ".3f")
put("bB3Holds", "holds" if sm["B3_holds"] else "does not hold")
b4 = sm["B4_mean_recall_change_contaminated_minus_clean"]
put("bB4Rules", b4["rules"], "+.3f"); put("bB4Stat", b4["statistical"], "+.3f"); put("bB4Learn", b4["learned"], "+.3f")
tbl = sm["median_recall_at_budget"]
def mrec(d, m_): return float(np.mean(list(tbl[d][m_].values())))
put("bRulesSilent", mrec("constraint_rules", "silent_corruption"), ".2f")
put("bRulesShift", mrec("constraint_rules", "distribution_shift"), ".2f")
put("bRulesStale", mrec("constraint_rules", "stale_batch"), ".2f")
put("bFaRules", sm["median_false_alert_rate"]["constraint_rules"], ".2f")
put("bRandomMax", max(mrec("random", m_) for m_ in tbl["random"]), ".2f")

# ---------------------------------------------------------------- cost numbers
cost = j(EVID / "cost_study" / "cost_study.json")["summary"]
put("costIF1e5", cost["isolation_forest"]["points"]["100000"]["detect_s_median"], ".2f")

# late additions
_hc = audit["allocation_strategy"]["exposure_inventory_scenarios"]["balanced"]["24"]["holdout_floor_met_by_category"]
put("holdMinCat", min(_hc.values())); put("holdMaxCat", max(_hc.values()))
_w = list(sm["B3_best_family_by_mechanism"].values())
put("nBatchRulesWin", _w.count("rules")); put("nBatchLearnWin", _w.count("learned")); put("nBatchStatWin", _w.count("statistical"))
put("synZMiss", syn.loc["zscore", "missing_value"], ".2f")
# detection-stage time at 1e5 rows, read from the generated cost rows
for line in (BUILD / "tab_cost.tex").read_text().splitlines():
    cells = [c.strip() for c in line.rstrip("\\").split("&")]
    key = {"Z-score": "Z", "ECOD": "ECOD", "VAE": "VAE", "DIF": "DIF", "LUNAR": "Lunar", "Isolation Forest": "IF",
           "LOF": "LOF", "One-Class SVM": "OC"}.get(cells[0])
    if key:
        put("costHundredK" + key, cells[2].replace(" s", "\\,s"))
        put("costTenK" + key, cells[1].replace(" s", "\\,s"))
put("nCFourTab", sum(1 for r_ in groups.values() for q in r_["participations"] if q["category"] == "C4" and q["protocol"] == "P-TAB"))
put("nCellsOther", R["detector_cells_total"] - R["detector_cells_technical"])
put("oFreshMillions", e2e["data_observability_drill"]["freshness_sum_s"] / 1e6, ".1f")
put("oDriftBefore", e2e["data_observability_drill"]["schema_drift_before"], ".0f")
put("oDriftAfter", e2e["data_observability_drill"]["schema_drift_after"], ".0f")
put("oDrillUnits", e2e["detector_contract_drill"]["units"]); put("oDrillFaults", e2e["detector_contract_drill"]["faults"])
put("oDrillSpans", e2e["detector_contract_drill"]["spans"]); put("oRecovSpans", e2e["outage_and_recovery"]["recovery_spans"])
put("oGrafana", e2e["browser_screenshots"]["grafana_version"]); put("oViewport", e2e["browser_screenshots"]["viewport"].replace("x", "$\\times$"))
import provenance  # noqa: E402
put("fpSci", provenance.scientific_fingerprint()[:8] + "\\ldots{}" + provenance.scientific_fingerprint()[-4:])
put("fpMeas", provenance.measurement_fingerprint()[:8] + "\\ldots{}" + provenance.measurement_fingerprint()[-4:])
# ---------------------------------------------------------------- capacity, counts, exploratory program (added 2026-12-06)
import target_framework as tf  # noqa: E402

_cov = j(ROOT / "verification/evidence/coverage/group_coverage_matrix_2026-12-23.json")
_sz = j(ROOT / "verification/evidence/pilot_2026-12-04/analysis/report_merged_with_rule_v2_rerun.json")["sizing"]
_d05 = j(ROOT / "verification/evidence/pilot_2026-12-04/analysis/d05_sensitivity.json")
_req = {r["design_effect"]: r["clusters"] for r in _sz["by_design_effect"]}
put("dSigmaHat", _sz["sd"], ".3f"); put("dRatio", _sz["ratio"], ".3f"); put("dSigmaPlan", _d05["sd_conservative"], ".3f")
put("dPilotN", _sz["n"]); put("dPilotNEff", _sz["n_eff"])
_ps = j(ROOT / "verification/evidence/pilot_2026-12-04/analysis/report_merged_with_rule_v2_rerun.json")["pooled_secondary"]
put("dPilotSecN", _ps["n"]); put("dPilotSecMean", _ps["mean"], ".3f"); put("dPilotSecLo", _ps["bootstrap_ci95"][0], "+.3f")
put("dPilotSecHi", _ps["bootstrap_ci95"][1], "+.3f"); put("dPilotSecP", _ps["permutation_p"], ".3f")
_cm = j(EVID / "exploratory-e1-2026-12-04/analysis/report_e1_plus_e1b.json")["complementarity_mean_by_arm"]
_one = [x["rule_only"] + x["ml_only"] for x in _cm.values()]
put("eOneFamLo", min(_one), ".2f"); put("eOneFamHi", max(_one), ".2f")
put("dReqOne", _req[1.0]); put("dReqReg", _req[1.3]); put("dReqSixteen", _req[1.6]); put("dReqTwo", _req[2.0])
put("dReqRecomputed", tf.paired_sources(_sz["sd"] * _sz["ratio"], _sz["delta"], design_effect=1.3))
put("dReqRounded", tf.paired_sources(round(_sz["sd"], 3) * round(_sz["ratio"], 3), _sz["delta"], design_effect=1.3))
put("dAvailPilot", _d05["available_clusters"])
# ---- sizing, recomputed from the unrounded pilot inputs
_sd = _sz["sd"] * _sz["ratio"]
assert [tf.paired_sources(_sd, d, design_effect=1.3) for d in (0.05, 0.10, 0.15)] == [416, 107, 50]
put("dReqTen", 107); put("dReqFifteen", 50)


def _mde(sigma, sources, design_effect=1.0, comparisons=1):
    low, high = 1e-4, 3.0
    for _ in range(60):
        mid = (low + high) / 2
        enough = tf.paired_power(int(sources / design_effect), sigma, mid, 0.05 / comparisons) >= 0.8
        low, high = (low, mid) if enough else (mid, high)
    return high


_reserve = _cov["clusters_by_disposition"]["reserved_holdout"]
put("dReserveNEff", int(_reserve / 1.3))
put("dMde", _mde(_sd, _reserve, 1.3), ".3f"); put("dMdeThree", _mde(_sd, _reserve, 1.3, 3), ".3f")
put("dMdeNormal", tf.normal_factor(0.05, 0.8) ** 0.5 * _sd * (1.3 / _reserve) ** 0.5, ".3f")
_de = (ROOT / "docs/roadmap/DESIGN_EFFECT_EMPIRICAL_2026-12-20.md").read_text()
put("dDeInformative", int(re.search(r"(\d+) do\.", _de).group(1)))
put("dDeMedian", float(re.search(r"\| all \| \d+ \| [\d.]+ \| ([\d.]+) \|", _de).group(1)), ".2f")
put("dDeSmall", float(re.search(r"\| small-source study \| \d+ \| [\d.]+ \| ([\d.]+) \|", _de).group(1)), ".2f")
_usable = _cov["clusters_by_disposition"]["reserved_holdout"]
_exposed = _cov["clusters_by_disposition"]["reserved_outcome_exposed"]
_ca = j(V2 / "corpus_technical_audit.json")["groups"]
_res = [g for g, d in j(ROOT / "verification/evidence/coverage/corpus_disposition_2026-12-06.json")["dispositions"].items() if d == "reserved_holdout"]
put("dUsableStrict", len({_ca[g]["cluster_id"] for g in _res if _ca[g]["confirmatory_eligibility"]["eligible_strict_unexposed"]}))
put("dUsable", _usable); put("dReservedExposed", _exposed); put("dDeficit", _req[1.3] - _usable)
put("dDeficitStrict", _req[1.3] - len({_ca[g]["cluster_id"] for g in _res if _ca[g]["confirmatory_eligibility"]["eligible_strict_unexposed"]}))
put("dEOneEval", _cov["counts"]["exploratory_evaluation_e1"]); put("dETwoEval", _cov["counts"]["exploratory_evaluation_e2"])
put("dOtherGroups", sum(_cov["counts"][k] for k in ("descriptive_profile_only", "excluded_with_evidence", "attempted_without_result")))
put("dEThreeEval", _cov["counts"]["exploratory_evaluation_e3"]); put("dEFourEval", _cov["counts"]["exploratory_evaluation_e4"]); put("dPilotEval", _cov["counts"]["pilot_evidence"])
assert _d05["available_clusters"] - _cov["counts"]["exploratory_evaluation_e1"] == _usable  # the 56 minus E1's 34 are the 22 reserved

_app = j(V2 / "detector_applicability.json")["matrix"]
put("kNames", len({c["detector"] for c in _app})); put("kCells", len(_app))
put("kDetectors", len({c["detector"] for c in _app} - {"fk_integrity", "schema_path_rules", "sequence_constraints"}))
_pca = re.search(r"\*\*(\d+) of (\d+) stored runs\*\* are noise, on (\d+) groups", (ROOT / "verification/studies/pca_degeneracy_2026-12-24.md").read_text())
for _name, _value in zip(("Noise", "Runs", "Groups"), _pca.groups()):
    put("nPca" + _name, int(_value))
put("kInappropriate", sum(c["status"] == "scientifically_inappropriate" for c in _app))
put("kTechnical", len(_app) - sum(c["status"] == "scientifically_inappropriate" for c in _app))
put("kNative", len({c["detector"] for c in _app} - {c["detector"] for c in _app if c["protocol"] == "P-TAB"}))
put("kExisting", sum(c["status"] == "supported_existing_adapter" for c in _app))
put("kAdapters", sum(c["status"] == "adapter_implemented_pending_approval" for c in _app))
_exec = set()
for _f in ("operational-performance-2026-12-05/operational_performance.json",
           "operational-performance-e3-2026-12-05/operational_performance_e3.json"):
    _exec |= set(j(EVID / _f)["by_protocol_detector"])
put("kExecuted", len(_exec))
_opf, _ope = j(EVID / "operational-performance-2026-12-05/operational_performance.json"), j(EVID / "operational-performance-e3-2026-12-05/operational_performance_e3.json")
put("oHardware", _opf["environment"].replace("MacBook Air M4, 16 GB RAM, serial execution; replay of 2026-12-05", "MacBook Air M4, 16\\,GB, serial execution"))
put("oTimeout", _opf["timeout_seconds"], ".0f"); put("oAttempts", _opf["attempts"]); put("oAttemptsE3", _ope["attempts"])
_bp = _opf["by_protocol"]
put("oNestMed", _bp["P-NEST"]["seconds"]["median"], ".1f"); put("oNestPeakGB", _bp["P-NEST"]["peak_rss_mb"]["max"] / 1000, ".1f")
put("oNestTimeouts", _bp["P-NEST"]["n_timeout"]); put("oNestMaxS", _bp["P-NEST"]["seconds"]["max"], ".0f")
put("oRelMed", _bp["P-REL"]["seconds"]["median"], ".2f"); put("oTabMed", _bp["P-TAB"]["seconds"]["median"], ".1f")
put("oTsMed", _bp["P-TS"]["seconds"]["median"], ".1f"); put("oSeqMed", _bp["P-SEQ"]["seconds"]["median"], ".1f")
put("oEThreeMed", _ope["by_study"]["E3"]["seconds"]["median"], ".2f")
put("oEThreePeakMB", _ope["by_study"]["E3"]["peak_rss_mb"]["median"], ".0f")

# F1 (rank fusion), computed from the committed report
_f1 = j(EVID / "exploratory-fusion-f1-2026-12-05/fusion_report.json")
_arms = _f1["arms"]
_loco = [a["secondary"]["fusion_minus_leave_one_cluster_out_member"]["analysis"] for a in _arms.values()]
put("fArms", len(_arms))
put("fClustersTab", max(a["participations"] for k, a in _arms.items() if k.startswith("P-TAB")))
put("fClustersTs", max(a["participations"] for k, a in _arms.items() if k.startswith("P-TS")))
put("fLocoNeg", sum(x["mean"] < 0 for x in _loco)); put("fLocoExcl", sum(x["bootstrap_ci95"][1] < 0 for x in _loco))
_co = [c["analysis"] for a in _arms.values() for c in a["co_primary"].values()]
put("fHolmTotal", _f1["holm_family_size"]); put("fHolmSurv", sum(x["holm_p"] < 0.05 for x in _co))
_surv = [(k, n) for k, a in _arms.items() for n, c in a["co_primary"].items() if c["analysis"]["holm_p"] < 0.05]
assert sorted(n for _, n in _surv) == ["fusion_minus_ml", "fusion_minus_ml"]  # both survivors are against the ML member
_step = [a["fusion_step_median_seconds"] for a in _arms.values()]
put("fStepLo", min(_step), ".2f"); put("fStepHi", max(_step), ".2f")
put("fPairLo", min(a["cost_estimate"]["pair_mean"]["median_seconds"] for a in _arms.values()), ".1f")
put("fPairHi", max(a["cost_estimate"]["pair_mean"]["median_seconds"] for a in _arms.values()), ".1f")
put("fNineLo", min(a["cost_estimate"]["all_nine"]["median_seconds"] for a in _arms.values()), ".1f")
put("fNineHi", max(a["cost_estimate"]["all_nine"]["median_seconds"] for a in _arms.values()), ".1f")
put("fBudgetUp", sum(a["budget_sensitivity_mean_over_clusters"]["double"]["fusion_minus_ml"] > a["budget_sensitivity_mean_over_clusters"]["k"]["fusion_minus_ml"] for a in _arms.values()))
_comp = [a["complementarity_share_of_injected"] for a in _arms.values()]
put("fNeitherLo", min(c["neither"] for c in _comp), ".2f"); put("fNeitherHi", max(c["neither"] for c in _comp), ".2f")

# ---- E4 (small sources, exploratory, 2026-12-06): every figure comes from the committed analysis report and audit
_e4 = ROOT / "verification/evidence/exploratory-e4-small-sources-2026-12-06"
_e4r, _e4i = j(_e4 / "analysis/e4_report.json"), j(_e4 / "utilization/inventory.json")["counts"]
_e4a = _e4r["attempts"]["by_protocol"]
_e4n = {k: sum(v.get(k, 0) for v in _e4a.values()) for k in ("completed", "timeout", "injection_not_possible", "refused_below_floor", "other_failure")}
put("eFourRuns", _e4r["attempts"]["attempted"]); put("eFourCompleted", _e4n["completed"])
put("eFourFailed", _e4n["injection_not_possible"] + _e4n["refused_below_floor"] + _e4n["other_failure"]); put("eFourTimeout", _e4n["timeout"])
assert _e4r["attempts"]["attempted"] == sum(_e4n.values())
put("eFourClusters", _e4r["clusters_with_a_completed_run"]); put("eFourSelected", 92)
put("eFourSignSame", sum(v["same_sign"] for v in _e4r["sign_agreement_with_e1_e3"].values()))
put("eFourSignTotal", len(_e4r["sign_agreement_with_e1_e3"]))
# ---- Batch-level variance pilot (exploratory pilot, 2026-12-19): every figure comes from the committed estimation
_bp = j(ROOT / "verification/evidence/batch_pilot_2026-12-19/estimation.json")
_bpp = _bp["primary"]
put("bPilotClusters", _bpp["sources"]); put("bPilotMean", _bpp["bootstrap"]["mean"], ".2f")
put("bPilotSigma", _bpp["sigma_hat"], ".2f"); put("bPilotSigmaLo", _bpp["sigma_interval"][0], ".2f")
put("bPilotSigmaHi", _bpp["sigma_interval"][1], ".2f")
put("bPilotNeedPoint", _bpp["required_sources_at_sigma_hat"]); put("bPilotNeedUpper", _bpp["required_sources_at_sigma_upper"])
put("bPilotLeft", _bp["clusters_left_for_confirmation"])
put("bPilotFarRules", _bp["achieved_false_alert_rate"]["constraint_rules"], ".2f")
put("bPilotFarForest", _bp["achieved_false_alert_rate"]["isolation_forest"], ".2f")
assert _bp["decision"]["confirmatory_supported"] is False
assert [tf_b.paired_sources(x, 0.05) for x in (_bpp["sigma_hat"], _bpp["sigma_interval"][1])] == [
    _bpp["required_sources_at_sigma_hat"], _bpp["required_sources_at_sigma_upper"]]
put("bPilotNeedDeLo", tf_b.paired_sources(_bpp["sigma_hat"], 0.05, design_effect=1.3))
put("bPilotNeedDeHi", tf_b.paired_sources(_bpp["sigma_interval"][1], 0.05, design_effect=1.3))
put("bPilotGapPts", 100 * _bpp["bootstrap"]["mean"], ".0f")
put("bPilotFarRulesPct", 100 * _bp["achieved_false_alert_rate"]["constraint_rules"], ".0f")
put("bPilotFarForestPct", 100 * _bp["achieved_false_alert_rate"]["isolation_forest"], ".0f")
# ---- E5 (newly acquired non-UCI tables, exploratory, 2026-12-19): every figure comes from the committed evidence
_e5 = ROOT / "verification/evidence/exploratory-e5-non-uci-2026-12-19"
_e5x, _e5c = j(_e5 / "analysis/extension_report_best_case.json"), j(_e5 / "analysis/campaign_report_best_case.json")
put("eFiveRuns", _e5c["completed_runs"]); put("eFivePanel", len(j(_e5 / "panel.json")["groups"]))
assert _e5c["completed_runs"] == len(j(_e5 / "panel.json")["groups"]) * len(j(_e5 / "study_spec.json")["arms"]) * 9
put("eFiveReserved", len(j(_e5 / "reserved_holdout.json")["clusters"]))
put("eFiveSignSame", sum(a["recurrence"]["same_sign"] for a in _e5x["arms"].values())); put("eFiveSignTotal", len(_e5x["arms"]))
# ---- Neural detectors on the E5 panel (exploratory, 2026-12-20): figures come from the committed analysis reports
_e6 = ROOT / "verification/evidence/exploratory-e6-neural-2026-12-20"
_e6c, _e6s = j(_e6 / "analysis/neural_contrast_report.json"), j(_e6 / "analysis/neural_study_summary.json")
_e6p = _e6c["registered:0.0"]
put("eSixPlanned", len(j(_e6 / "study_spec.json")["participations"]) * len(j(_e6 / "study_spec.json")["arms"]) * len(j(_e6 / "study_spec.json")["detectors"]))
put("eSixTimeouts", sum(_e6s["not_completed_attempts"].values()))
put("eSixClusters", _e6p["clusters"]); put("eSixK", _e6p["ratio"]["k"], ".2f"); put("eSixKUp", _e6p["ratio"]["upper90"], ".2f")
put("eSixAMean", _e6p["means"]["a"][0], ".3f"); put("eSixBMean", _e6p["means"]["b"][0], ".3f"); put("eSixRnMean", _e6p["means"]["rn"][0], ".3f")
put("eSixArmsPassing", sum(a["ratio"]["upper90"] <= 1.5 for a in _e6c.values()))
# ---- provider concentration of the exploratory arms (descriptor study)
_x1 = (ROOT / "verification/studies/exploratory_x1_results_a1_2026-12-11.md").read_text()
_eff = re.search(r"Effective curators \(inverse Simpson\) \| ([\d.]+) \| ([\d.]+)", _x1)
_share = re.search(r"Largest curator share \| ([\d.]+) \| ([\d.]+)", _x1)
put("xEffEarly", float(_eff.group(1)), ".1f"); put("xEffSmall", float(_eff.group(2)), ".1f")
put("xShareEarly", f"{100 * float(_share.group(1)):.0f}"); put("xShareSmall", f"{100 * float(_share.group(2)):.0f}")

# ---- archived chronological study on SKAB and NAB
_nt = j(ROOT / "verification/evidence/natural_temporal/summary.json")
_nts = (ROOT / "verification/evidence/natural_temporal/summary.md").read_text()
put("skEval", _nt["series"]["evaluated"]); put("skTotal", _nt["series"]["evaluated"] + _nt["series"]["excluded"])
put("skGroups", _nt["independent_sources"]); put("skDetectors", len(_nt["N4"]["detectors"]))
_m = re.search(r"below stratified for ([\d.]+)% of (\d+)", _nts)
put("skLower", float(_m.group(1)), ".1f"); put("skPairs", int(_m.group(2)))
assert int(_m.group(2)) == _nt["series"]["evaluated"] * len(_nt["N4"]["detectors"])
put("skLowerLift", float(re.search(r"lower for ([\d.]+)% of pairs", _nts).group(1)), ".1f")
put("skRank", float(re.search(r"median Spearman between arms ([\d.]+)", _nts).group(1)), ".2f")

# ---- ranking reversals on the 25-dataset panel: family averages (fifth study) against retrospective maxima (neural study)
_e5arms = j(_e5 / "analysis/campaign_report_best_case.json")
_keys = [("registered|0.0", "registered:0.0", "registered operator"), ("scale|3.0", "scale:3.0", "scale $\\times3$"),
         ("scale|30.0", "scale:30.0", "scale $\\times30$"), ("shift|2.0", "shift:2.0", "shift 2 SD"),
         ("shift|8.0", "shift:8.0", "shift 8 SD")]
_rules, _classical = ("zscore", "iqr"), ("copod", "ecod", "hbos", "iforest", "knn", "lof", "pca")
_neural = _e6s["recall_mean_by_detector_and_arm"]
RAW["reversal"], RAW["family_recall"] = [], []
for _e5k, _e6k, _label in _keys:
    _a = _e5arms["arms"][f"P-TAB|{_e5k}|pooled"]["analysis"]
    _m = _e6c[_e6k]["means"]
    RAW["reversal"].append({"label": _label, "mean": [_a["mean"], *_a["bootstrap_ci95"]], "max": _m["a"], "rn": _m["rn"],
                            "cn": _m["b"], "n": _e6c[_e6k]["complete"]})
    _curve = _e5arms["severity_curve"]["P-TAB|" + _e5k.split("|")[0] + "|pooled"]
    _sev = _e5k.split("|")[1]
    _fam = {n: statistics.mean(_curve[d][_sev] for d in ds) for n, ds in (("rules", _rules), ("classical", _classical))}
    assert abs(_fam["rules"] - _fam["classical"] - _a["mean"]) < 1e-9
    _fam["neural"] = statistics.mean(v[_e6k][0] for v in _neural.values())
    RAW["family_recall"].append({"label": _label, **_fam})


def _pts(x):
    return format(100 * x, "+.1f").replace("-", "$-$")


for _row, _n in ((RAW["reversal"][0], "Reg"), (RAW["reversal"][2], "Scale"), (RAW["reversal"][3], "Shift")):
    for _k, _t in (("mean", "Mean"), ("max", "Max"), ("rn", "Rn"), ("cn", "Cn")):
        put(f"rv{_n}{_t}", f"{_pts(_row[_k][0])} [{_pts(_row[_k][1])}, {_pts(_row[_k][2])}]")
        put(f"rv{_n}{_t}Pt", _pts(_row[_k][0]))
_e10x = j(ROOT / "verification/evidence/exploratory-e10-factorial-2026-12-20/analysis/factorial_report.json")[
    "comparison_pooled_injected_arms"]["equal_resource"]["classical-neural"]
put("eTenNeuralAhead", f"{-100 * _e10x['mean']:.0f}"); put("eTenNeuralLo", f"{-100 * _e10x['hi90']:.0f}")
put("eTenNeuralHi", f"{-100 * _e10x['lo90']:.0f}")
# rules against models: the per-run and the per-dataset readings of the same domain-knowledge contrast
_eq = j(ROOT / "verification/evidence/rules-versus-models-2026-12-21/analysis/comparison_report.json")["equal_resource"]
_cm_ = _eq["condition_means"]
put("cmpOracle", _cm_["GE-Domain-Oracle"]["mean_recall"], ".4f"); put("cmpGeneric", _cm_["GE-Generic"]["mean_recall"], ".4f")
put("cmpPerRun", _cm_["GE-Domain-Oracle"]["mean_recall"] - _cm_["GE-Generic"]["mean_recall"], ".4f")
put("cmpPerData", _eq["contrasts"]["domain_knowledge_effect"]["mean"], ".4f")
put("cmpRuleRuns", _cm_["GE-Generic"]["runs"]); put("cmpRuleGrid", 6 * len(_eq["by_operator"]))

# ---- Tuned and extended-budget classical detectors (exploratory, 2026-12-20): figures come from the committed analysis report
_e7 = ROOT / "verification/evidence/exploratory-e7-tuning-2026-12-20"
_e7c = j(_e7 / "analysis/tuning_contrast_report.json")
_e7r = _e7c["contrasts_recall"]["registered:0.0"]
put("eSevenPlanned", len(j(_e7 / "study_spec.json")["participations"]) * len(j(_e7 / "study_spec.json")["arms"]) * len(j(_e7 / "study_spec.json")["detectors"]))
put("eSevenTunedGain", _e7r["d1"]["pooled"]["mean"], "+.3f"); put("eSevenTunedLo", _e7r["d1"]["pooled"]["lo90"], "+.3f"); put("eSevenTunedHi", _e7r["d1"]["pooled"]["hi90"], "+.3f")
put("eSevenExtGain", _e7r["d2"]["pooled"]["mean"], "+.3f"); put("eSevenIforestGain", _e7r["d1"]["iforest"]["mean"], "+.3f")
put("eSevenSeedRatio", _e7c["seed_sensitivity"]["registered:0.0/d1"]["ratio"], ".2f"); put("eSevenTransfer", _e7c["transfer"]["_tuned"]["spearman"], ".2f")
put("eSevenArmsFlat", sum(a[n]["pooled"]["reading"] == "no detectable change" for a in _e7c["contrasts_recall"].values() for n in ("d1", "d2")))
put("eSevenArmsTotal", 2 * len(_e7c["contrasts_recall"]))
# ---- retries of the first study, and the tuning study read with and without its timeouts
_fs = j(ROOT / "verification/evidence/first_study_failures_2026-12-26.json")["counts"]
for _k, _n in (("e1_scheduled", "Sched"), ("e1_attempts", "Attempts"), ("e1_completed", "Completed"), ("e1_failed", "Failed"),
               ("e1b_completed", "Recovered")):
    put("fs" + _n, _fs[_k])
put("fsUnresolved", _fs["e1_failed"] - _fs["e1b_completed"]); put("fsFinal", _fs["e1_completed"] + _fs["e1b_completed"])
put("fsBothLogs", _fs["e1_attempts"] + _fs["e1b_attempts"]); put("fsEntries", _fs["e1_scheduled"] + _fs["e1b_scheduled"])
assert _fs["e1_completed"] + _fs["e1b_completed"] + _fs["e1_failed"] - _fs["e1b_completed"] == _fs["e1_scheduled"]
_cpairs = _e7c["contrasts_recall_complete_pairs"]["registered:0.0"]["d1"]


def _ci(x):
    return " ".join([format(x["mean"], "+.3f"), "[" + format(x["lo90"], "+.3f") + ", " + format(x["hi90"], "+.3f") + "]"]).replace("-", "$-$")


RAW["tuning"] = [[n, _ci(_e7r["d1"][k]), _ci(_cpairs[k]), _cpairs[k]["n"]] for k, n in (
    ("pooled", "mean of four"), ("iforest", "isolation forest"), ("knn", "nearest neighbours"),
    ("hbos", "HBOS"), ("lof", "local outlier factor"))]
put("eSevenZeros", _ci(_e7r["d1"]["pooled"])); put("eSevenPairs", _ci(_cpairs["pooled"]))

# ---- Fit-cap, tuned-neural and factorial studies (exploratory, 2026-12-20): figures come from the committed analysis reports
_ev = ROOT / "verification/evidence"
_rec = j(_ev / "run_reconciliation_2026-12-20/reconciliation.json")
_e8 = j(_ev / "exploratory-e8-fit-cap-2026-12-20/analysis/fit_cap_report.json")
_e8c = _e8["contrasts_recall"]["registered:0.0"]
put("eEightTables", len(j(_ev / "exploratory-e8-fit-cap-2026-12-20/study_spec.json")["participations"]))
put("eEightPlanned", sum(_rec[k]["planned_runs"] for k in ("e8_main", "e8_seed2", "e8_seed3")))
put("eEightTimeouts", sum(_rec[k]["final_status"].get("timeout", 0) for k in ("e8_main", "e8_seed2", "e8_seed3")))
put("eEightClassTwo", _e8c["classical/2000"]["mean"], "+.3f"); put("eEightClassFive", _e8c["classical/5000"]["mean"], "+.3f")
put("eEightClassTwenty", _e8c["classical/20000"]["mean"], "+.3f"); put("eEightNeuralFive", _e8c["neural/5000"]["mean"], "+.3f")
put("eEightDetShare", 100 * _e8["variance_shares_registered_arm"]["shares"]["detector"]["point"], ".0f")
put("eEightCapShare", 100 * _e8["variance_shares_registered_arm"]["shares"]["cap"]["point"], ".1f")
put("eEightTauFive", _e8["rankings_registered_arm"]["levels"]["5000"]["kendall_tau_vs_no_cap"], ".2f")
put("eEightDsvddIdentical", _e8["reproducibility_vs_earlier_studies"]["deep_svdd"]["identical"])
put("eEightDsvddCompared", _e8["reproducibility_vs_earlier_studies"]["deep_svdd"]["compared"])
_e9 = j(_ev / "exploratory-e9-tuned-neural-2026-12-20/analysis/tuned_neural_report.json")
_e9r, _e9s = _e9["contrasts_recall"]["registered:0.0"], _e9["contrasts_recall"]["shift:2.0"]
put("eNinePlanned", sum(_rec[k]["planned_runs"] for k in ("e9_main", "e9_seed2", "e9_seed3")))
put("eNineTunedGain", _e9r["d1"]["pooled"]["mean"], "+.3f"); put("eNineTunedLo", _e9r["d1"]["pooled"]["lo90"], "+.3f"); put("eNineTunedHi", _e9r["d1"]["pooled"]["hi90"], "+.3f")
put("eNineShiftGain", _e9s["d1"]["pooled"]["mean"], "+.3f"); put("eNineTransfer", _e9["transfer"]["_tuned"]["spearman"], ".2f")
put("eNineSeedRatio", _e9["seed_sensitivity"]["registered:0.0"]["ratio"], ".2f")
put("eNineCut", sum(v["cut_by_time_limit"] for v in _e9["time_budget"].values()))
_e10 = j(_ev / "exploratory-e10-factorial-2026-12-20/analysis/factorial_report.json")
_e10p = _e10["comparison_pooled_injected_arms"]
put("eTenPlanned", sum(_rec[k]["planned_runs"] for k in ("e10_main", "e10_seed2")))
put("eTenTables", len(j(_ev / "exploratory-e10-factorial-2026-12-20/study_spec.json")["participations"]))
put("eTenClassNeuralEq", _e10p["equal_resource"]["classical-neural"]["mean"], "+.3f"); put("eTenClassNeuralBest", _e10p["best_achievable"]["classical-neural"]["mean"], "+.3f")
put("eTenNeuralStatEq", _e10p["equal_resource"]["neural-statistical_rule"]["mean"], "+.3f"); put("eTenNeuralStatBest", _e10p["best_achievable"]["neural-statistical_rule"]["mean"], "+.3f")
put("eTenArmShare", 100 * _e10["variance_shares"]["shares"]["arm"]["point"], ".0f"); put("eTenLevelShare", 100 * _e10["variance_shares"]["shares"]["level"]["point"], ".1f")
put("eTenChanges", sum(_e10["resource_interaction"]["ranking_changes"].values()))
put("eTenSameSign", sum(v["same_sign"] for v in _e10["replicate"].values()))
put("eTenReplicates", len(_e10["replicate"]))
# ---- Rules versus models, isolated cost and neural reliability (exploratory, 2026-12-21)
_cmp = j(_ev / "rules-versus-models-2026-12-21/analysis/comparison_report.json")
_ce, _cb = _cmp["equal_resource"], _cmp["best_achievable"]
put("cmpTablesEq", len(j(_ev / "rules-versus-models-2026-12-21/study_spec_equal_resource.json")["participations"]))
put("cmpTablesTuned", len(j(_ev / "rules-versus-models-2026-12-21/study_spec_best_achievable.json")["participations"]))
put("cmpPlanned", _ce["failures"]["planned"] + _cb["failures"]["planned"])
put("cmpNotApplicable", _ce["failures"]["not_applicable"] + _cb["failures"]["not_applicable"])
put("cmpFailed", _ce["failures"]["not_completed"] + _cb["failures"]["not_completed"])
for _k, _n in (("GE-Generic", "Generic"), ("GE-Domain-Oracle", "Oracle"), ("ML-Numeric-Only", "Numeric"), ("ML-Encoded", "Encoded")):
    put("cmp" + _n + "Recall", _ce["condition_means"][_k]["mean_recall"], ".2f")
put("cmpOracleFalse", _ce["condition_means"]["GE-Domain-Oracle"]["mean_false_alert_share"], ".2f")
put("cmpEncodedFalse", _ce["condition_means"]["ML-Encoded"]["mean_false_alert_share"], ".2f")
put("cmpNumericFalse", _ce["condition_means"]["ML-Numeric-Only"]["mean_false_alert_share"], ".2f")
for _k, _n in (("representation_effect", "Rep"), ("domain_knowledge_effect", "Dom"), ("encoded_detectors_vs_generic_rules", "EncGen"), ("numeric_detectors_vs_generic_rules", "NumGen")):
    _c = _ce["contrasts"][_k]
    put("cmp" + _n + "Mean", _c["mean"], "+.2f"); put("cmp" + _n + "Lo", _c["lo90"], "+.2f"); put("cmp" + _n + "Hi", _c["hi90"], "+.2f")
put("cmpTunedEncoded", _cb["condition_means"]["ML-Encoded"]["mean_recall"], ".2f"); put("cmpTunedNumeric", _cb["condition_means"]["ML-Numeric-Only"]["mean_recall"], ".2f")
_ks = [j(_ev / f"knowledge_source_2026-12-26/report_{s}.json")["studies"][0] for s in ("equal", "seed2")]
_ksAll = "+".join(("schema", "allowed_values", "format", "range", "nullability", "uniqueness", "consistency"))
for _s, _n in (("full", "Full"), ("train", "Train"), ("train_2000", "TwoK"), ("train_100", "Hundred")):
    put("ks" + _n + "Recall", _ks[0]["arms"][f"{_s}|{_ksAll}"]["recall"], ".2f")
put("ksHundredFlagged", 100 * _ks[0]["arms"][f"train_100|{_ksAll}"]["healthy_flagged"], ".0f")
for _k, _n in (("full_minus_train", "Test"), ("train_minus_encoded", "Lead"), ("train_loss_without_range", "Range")):
    _c = _ks[0]["contrasts"][_k]
    put("ks" + _n + "Mean", _c["mean"], ".2f" if _n != "Lead" else "+.2f"); put("ks" + _n + "Lo", _c["lo90"], "+.2f"); put("ks" + _n + "Hi", _c["hi90"], "+.2f")
put("cmpOracleAboveTuned", _cb["oracle_reference"]["oracle_minus_tuned_encoded"]["mean"], "+.2f")
put("cmpSameReading", sum(v["same_reading"] for v in _ce["replicate_seed"].values())); put("cmpContrasts", len(_ce["replicate_seed"]))
put("cmpTextRepGain", _ce["by_operator"]["invalid_category"]["contrasts"]["representation_effect"]["mean"], "+.2f")
put("cmpNumericRepLoss", _ce["by_operator"]["scale"]["contrasts"]["representation_effect"]["mean"], "+.2f")
_cost = j(_ev / "isolated-cost-2026-12-24/report.json")
put("costRuns", _cost["runs_recorded"]); put("costUnstableRuns", _cost["runs_flagged_unstable"]); put("costTables", sum(t.startswith("openml_") for t in _cost["cells"]))
_cf, _cc = _cost["comparisons"]["family"], _cost["comparisons"]["capped_over_uncapped"]
put("costAeVsRule", _cf["autoencoder / zscore"]["end_to_end"]["median"], ".0f"); put("costLunarVsRule", _cf["lunar / zscore"]["end_to_end"]["median"], ".0f")
put("costLunarCap", _cc["lunar_cap5000 / lunar"]["end_to_end"]["median"], ".2f"); put("costTunedForest", _cost["comparisons"]["tuned_over_default"]["iforest_tuned / iforest"]["end_to_end"]["median"], ".0f")
_ms = j(_ev / "mechanism-sensitivity-2026-12-21/analysis/mechanism_report.json")
_mc = {(c["contrast"], c["alternative"]): c for c in _ms["primary"]["contrasts"]}
put("msContrasts", len(_ms["primary"]["contrasts"])); put("msSameSign", _ms["seed_agreement"]["same_sign"])
put("msPlanned", sum(sum(x[k] for k in ("completed", "not_applicable", "failed", "missing")) for x in _ms["primary"]["coverage"]) * 2)
put("msNotApplicable", sum(x["not_applicable"] for k in ("primary", "replicate") for x in _ms[k]["coverage"]))
put("msScaleGain", _mc[("additive_vs_multiplicative", "scale[10.0]")]["main_effect"]["mean"], "+.2f")
put("msOrderGain", _mc[("swap_vs_order_violation", "order_violation[0.0]")]["main_effect"]["mean"], "+.2f")
put("msBlankLoss", _mc[("sentinel_vs_blank", "missing_random[0.0]")]["main_effect"]["mean"], "+.2f")
put("msJointGap", _mc[("single_vs_joint_columns", "shift_correlated[4.0]")]["family_interaction"]["mean"], "+.2f")
_rx = j(_ev / "robustness-extension-2026-12-22/robustness_report.json")
_rc = {(tuple(c["cell"]), c["detector"], c["metric"]): c["mean"] for c in _rx["primary"]["cell_means"]}
_base = lambda op, s, d: _rc[((op, s, 0.0, 0.0), d, "auroc")]  # noqa: E731
_dirty = lambda op, s, d: _rc[((op, s, 0.0, 0.1), d, "auroc")]  # noqa: E731
put("rxRuns", sum(_rx[k]["planned"] for k in ("primary", "replicate")))
put("rxPrevMax", max(abs(c["mean"]) for c in _rx["primary"]["contrasts"] if c["metric"] == "auroc" and c["cell"][2] and c["detector"] not in ("iforest", "learned_minus_rules")), ".2f")
put("rxMissRuleClean", _base("missing_random", 0.0, "train_constraints"), ".2f")
put("rxMissRuleDirty", _dirty("missing_random", 0.0, "train_constraints"), ".2f")
put("rxShiftAeClean", _base("shift", 4.0, "autoencoder"), ".2f")
put("rxShiftAeDirty", _dirty("shift", 4.0, "autoencoder"), ".2f")
_ibm = j(_ev / "ibm-telemetry-2026-12-22/results.json")["arms"]
_reg = [a for a in _ibm if a["arm"]["split"] == "registered" and a["arm"]["mode"] == "batch"]
put("ibmArms", len(_ibm)); put("ibmRows", _reg[0]["future_rows"]); put("ibmPos", _reg[0]["future_positives"])
put("ibmApMax", max(a["metrics"]["average_precision"] for a in _reg), ".3f")
put("ibmAucMax", max(a["metrics"]["auroc"] for a in _reg), ".2f")
put("ibmShare", _reg[0]["future_positives"] / _reg[0]["future_rows"], ".3f")
_tp = j(_ev / "temporal-pilot-2026-12-22/report.json")["runs"]
_far = lambda ad: sum(r["metrics"]["drift"]["false_alert_rate_after"] for r in _tp if r["scenario"] == "abrupt" and r["mode"] == "micro_batch" and r["adaptation"] == ad) / 12  # noqa: E731
put("tpArms", len(_tp)); put("tpFrozenFar", _far("frozen"), ".2f"); put("tpDriftFar", _far("drift"), ".2f")
_nt = j(_ev / "natural-temporal-2026-12-23/report.json")
put("ntArms", sum(a["completed"] for a in _nt["arms"].values()))
_ss = {(r["dataset"], r["detector"], r["representation"], r["split"]): r for r in _nt["single_series"] if r["ranking"]}
_mp = [r["ranking"]["auroc"]["mean"] for k, r in _ss.items() if k[0] == "metropt3" and k[2:] == ("raw", "primary")]
put("ntMetroLo", min(_mp), ".2f"); put("ntMetroHi", max(_mp), ".2f")
put("ntMetroAeRaw", _ss["metropt3", "autoencoder", "raw", "primary"]["ranking"]["auroc"]["mean"], ".2f")
put("ntMetroAeTemp", _ss["metropt3", "autoencoder", "temporal", "primary"]["ranking"]["auroc"]["mean"], ".2f")
for r in _nt["temporal_minus_raw"]:
    if r["dataset"] == "predist" and r["detector"] == "autoencoder" and r["metric"] == "lift":
        put("ntPreGain", r["mean"], ".2f"); put("ntPreGainLo", r["lo95"], ".2f"); put("ntPreGainHi", r["hi95"], ".2f")
put("ntFarMax", max(r["false_alert_rate"] for r in _nt["streaming"]), ".2f")
# ---- Recalibration of stored scores and combination of stored scores (exploratory, 2026-12-23)
_cal = j(_ev / "calibration-2026-12-23/report.json")["single_series"]
_cm = lambda ds, method, key: statistics.mean(r[key] for r in _cal if r["dataset"] == ds and r["method"] == method)  # noqa: E731
_adaptive = ("rolling7", "rolling30", "exponential", "on_drift", "feedback")
for _ds, _n in (("ibm", "Ibm"), ("metropt3", "Metro")):
    put("cal" + _n + "Fixed", _cm(_ds, "fixed", "false_alert_rate"), ".3f")
    put("cal" + _n + "Lo", min(_cm(_ds, m, "false_alert_rate") for m in _adaptive), ".3f")
    put("cal" + _n + "Hi", max(_cm(_ds, m, "false_alert_rate") for m in _adaptive), ".3f")
    put("cal" + _n + "RecallFixed", _cm(_ds, "fixed", "recall"), ".2f")
    put("cal" + _n + "RecallLo", min(_cm(_ds, m, "recall") for m in _adaptive), ".2f")
    put("cal" + _n + "RecallHi", max(_cm(_ds, m, "recall") for m in _adaptive), ".2f")
    put("cal" + _n + "RecallOracle", _cm(_ds, "oracle", "recall"), ".2f")
_tq = j(_ev / "temporal-quality-2026-12-23/report.json")["datasets"]
_prim = {ds: {r["detector"]: r for r in _tq[ds]["primary"]} for ds in _tq}
for _ds, _n, _key in (("ibm", "Ibm", "difference"), ("metropt3", "Metro", "difference"), ("predist", "Pre", "mean")):
    put("tq" + _n + "Lo", min(r[_key] for r in _prim[_ds].values()), "+.2f")
    put("tq" + _n + "Hi", max(r[_key] for r in _prim[_ds].values()), "+.2f")
    put("tq" + _n + "Below", sum(r["hi95"] < 0 for r in _prim[_ds].values()))
    put("tq" + _n + "Above", sum(r["lo95"] > 0 for r in _prim[_ds].values()))
_auc = lambda ds, rep: [c["auroc"] for c in _tq[ds]["cells"] if c["representation"] == rep]  # noqa: E731
put("tqMetroRawLo", min(_auc("metropt3", "raw")), ".2f"); put("tqMetroRawHi", max(_auc("metropt3", "raw")), ".2f")
put("tqIbmRawLo", min(_auc("ibm", "raw")), ".2f"); put("tqIbmRawHi", max(_auc("ibm", "raw")), ".2f")
put("tqIbmSecLo", min(_auc("ibm", "signals_residual")), ".2f"); put("tqIbmSecHi", max(_auc("ibm", "signals_residual")), ".2f")
_hy = j(_ev / "hybrid-batch-2026-12-23/report.json")
put("hyClusters", _hy["clusters"])
_hc = {r["method"]: r for r in _hy["cells"] if r["budget"] == 0.05}
for _k, _n in (("constraint_rules", "Rules"), ("knn", "Knn"), ("rules+knn", "Pair")):
    put("hy" + _n + "Ap", _hc[_k]["ap"], ".2f"); put("hy" + _n + "Recall", _hc[_k]["recall"], ".2f"); put("hy" + _n + "Far", _hc[_k]["false_alert_rate"], ".2f")
_gap = [r["ap"]["mean"] for r in _hy["primary"] if r["budget"] == 0.05 and r["against"] == "constraint_rules"]
put("hyApGapLo", -max(_gap), ".2f"); put("hyApGapHi", -min(_gap), ".2f")
_hf = j(_ev / "hybrid-followup-2026-12-24/report.json")["arms"]
_hm = {a: {(r["labelling"], r["method"]): r for r in _hf[a]["methods"]} for a in _hf}
_hs = _hf["short"]["hybrids_against_rules"]["effective"]
put("hfClusters", len(_hf["short"]["clusters"]))
put("hfValLo", min(_hf["short"]["validation_loads"].values())); put("hfValHi", max(_hf["short"]["validation_loads"].values()))
for _k, _n in (("ap", "Ap"), ("matched_5", "Matched"), ("recall", "Recall"), ("false_alert_rate", "Far")):
    _v = [r[_k]["mean"] for r in _hs]
    put("hf" + _n + "Lo", min(_v), "+.2f"); put("hf" + _n + "Hi", max(_v), "+.2f")
put("hfRulesFar", _hm["short"]["effective", "constraint_rules"]["false_alert_rate"]["mean"], ".2f")
put("hfRulesPairRecall", _hm["replay"]["as_run", "rules+knn"]["recall"]["mean"], ".2f")
put("hfRulesReplayRecall", _hm["replay"]["as_run", "constraint_rules"]["recall"]["mean"], ".2f")
RAW["hybrid"] = [{"hybrid": r["hybrid"], **{k: [r[k]["mean"], r[k]["lo95"], r[k]["hi95"], r[k]["units"]]
                  for k in ("ap", "matched_5", "recall", "false_alert_rate")}} for r in _hs]
put("hfFailed", len(_hf["short"]["failed_clusters"]))
for _k, _n in (("recall", "Recall"), ("false_alert_rate", "Far"), ("matched_5", "Matched")):
    _v = [100 * r[_k]["mean"] for r in _hs]
    put("hf" + _n + "PtsLo", min(_v), "+.0f"); put("hf" + _n + "PtsHi", max(_v), "+.0f")
put("hfMatchedBelow", sum(r["matched_5"]["hi95"] < 0 for r in _hs))
_bym = {(r["method"], r["mechanism"]): r["matched_5"] for r in _hf["short"]["by_mechanism"]}
put("hfSpreadRules", _bym["constraint_rules", "spread_change"], ".2f"); put("hfSpreadPair", _bym["rules+knn", "spread_change"], ".2f")
put("hfSchemaRules", _bym["constraint_rules", "schema_drop"], ".2f"); put("hfSchemaPair", _bym["rules+knn", "schema_drop"], ".2f")
_rp = j(_ev / "hybrid-followup-2026-12-24/ramp.json")
put("rampClusters", len(_rp["clusters"]))
_rd = [-c["ramp_minus_step"]["mean"] for c in _rp["contrasts"]]
put("rampGapLo", min(_rd), ".2f"); put("rampGapHi", max(_rd), ".2f")
_cb = j(_ev / "combination-2026-12-23/report.json")
_cp = _cb["policies"]
put("cbClusters", _cb["clusters"]); put("cbCurators", _cb["curators"])
for _k, _n in (("knn", "Knn"), ("max_rank", "Max")):
    put("cb" + _n + "Auc", _cp[_k]["auroc"]["mean"], ".3f"); put("cb" + _n + "Ap", _cp[_k]["average_precision"]["mean"], ".2f")
_pm = j(_ev / "performance-maps-2026-12-23/maps.json")
_bm = {(m["mechanism"], c["method"]): c for m in _pm["breadth"] for c in m["cells"]}
_bn = {m["mechanism"]: m for m in _pm["breadth"]}
put("pmClustersLo", min(m["clusters"] for m in _pm["breadth"])); put("pmClustersHi", max(m["clusters"] for m in _pm["breadth"]))
put("pmCuratorsLo", min(m["curators"] for m in _pm["breadth"])); put("pmCuratorsHi", max(m["curators"] for m in _pm["breadth"]))
for _m, _n in (("knn", "Knn"), ("lof", "Lof"), ("iforest", "Forest"), ("hbos", "Hbos")):
    put("pm" + _n + "Lo", min(_bm[k, _m]["auroc"]["mean"] for k in _bn), ".2f")
    put("pm" + _n + "Hi", max(_bm[k, _m]["auroc"]["mean"] for k in _bn), ".2f")
_sel = j(_ev / "performance-maps-2026-12-23/selection.json")
put("selClusters", _sel["clusters"]); put("selCurators", _sel["curators"])
put("selRegret", _sel["regret"]["selector"]["mean"], ".3f"); put("selBestRegret", _sel["regret"]["single_best"]["mean"], ".3f")
_du = j(_ev / "duplicates-2026-12-23/report.json")["seeds"]["primary"]
_dc = {(c["operator"], c["severity"], c["method"]): c for c in _du["cells"]}
for _o, _s, _n in (("duplicate_row", 0.0, "Exact"), ("near_duplicate_row", 0.05, "Near")):
    put("du" + _n + "Batch", _dc[_o, _s, "rules:duplicate_batch"]["recall"], ".2f")
    put("du" + _n + "Rules", _dc[_o, _s, "rules:train_constraints"]["recall"], ".2f")
    put("du" + _n + "Area", _dc[_o, _s, "rules:duplicate_batch"]["auroc"], ".2f")
put("duHistoryExact", _dc["duplicate_row", 0.0, "rules:duplicate_history"]["recall"], ".2f")
_nr = j(_ev / "neural-reliability-2026-12-21/reliability_report.json")
_idn = lambda mode: sum(v["identical_pairs"] for k, v in _nr["repro"].items() if k.endswith(mode))  # noqa: E731
_prs = lambda mode: sum(v["pairs"] for k, v in _nr["repro"].items() if k.endswith(mode))  # noqa: E731
put("nrRuns", _nr["runs"])
put("nrDsvddIdentical", sum(v["identical_pairs"] for k, v in _nr["repro"].items() if k.startswith("deep_svdd") and k.endswith("library_seed")))
put("nrDsvddPairs", sum(v["pairs"] for k, v in _nr["repro"].items() if k.startswith("deep_svdd") and k.endswith("library_seed")))
put("nrDsvddSeededIdentical", sum(v["identical_pairs"] for k, v in _nr["repro"].items() if k.endswith("seeded_all")))
put("nrDsvddSeededPairs", sum(v["pairs"] for k, v in _nr["repro"].items() if k.endswith("seeded_all")))
put("nrOthersIdentical", sum(v["identical_pairs"] for k, v in _nr["repro"].items() if not k.startswith("deep_svdd")))
put("nrOthersPairs", sum(v["pairs"] for k, v in _nr["repro"].items() if not k.startswith("deep_svdd")))
_lu = j(_ev / "neural-reliability-2026-12-21/lunar_decomposition.json")
put("nrLunarRuns", _lu["lunar_runs"]); put("nrLunarFloor", _lu["positions"]["floor"]); put("nrLunarCeiling", _lu["positions"]["ceiling"])
put("nrLunarNearChance", _lu["floor_runs"]["near_chance"]); put("nrLunarSame", _lu["paired_with_knn"]["same_position"]); put("nrLunarPairs", _lu["paired_with_knn"]["pairs"])
# ---- Event-window unit on real event logs (exploratory, 2026-12-20)
_ew = j(ROOT / "verification/evidence/event-window-real-2026-12-20/analysis/results.json")
_ews = j(ROOT / "verification/evidence/event-window-real-2026-12-20/analysis/results_summary.json")
put("ewLogs", len(_ew["groups"])); put("ewRuns", len(_ew["runs"]))
for _tag, _key in (("KnnSmall", "count_1000|{}|knn"), ("KnnLarge", "count_2000|{}|knn"), ("IfLarge", "count_2000|{}|isolation_forest")):
    put("ew" + _tag + "Time", _ews[_key.format("time")]["median_false_alert"], ".3f"); put("ew" + _tag + "Random", _ews[_key.format("random")]["median_false_alert"], ".3f")
# ---- X1 (descriptor, diversity and influence analysis, post hoc and exploratory, 2026-12-11)
_x1 = j(ROOT / "verification/studies/exploratory_x1_report_a1_2026-12-11.json")["arms"]
for _key, _nm in (("E1+E3|P-TAB|registered|0.0|pooled", "xOneA"), ("E4|P-TAB|registered|0.0|pooled", "xOneB")):
    _a = _x1[_key]
    put(_nm + "Clusters", _a["n_clusters"]); put(_nm + "Mean", _a["mean"], ".3f")
    put(_nm + "EffCur", _a["diversity"]["effective_curators"], ".1f")
    put(_nm + "TopCur", round(100 * _a["influence"]["largest_curator_share"]), "d")
    _family = [m["holm_p"] for m in (*_a["moderators"].values(), *_a["levels"].values()) if m.get("holm_p") is not None]
    put(_nm + "MinHolm", min(_family), ".2f")  # plan-literal family: numeric and categorical descriptors together
    put(_nm + "CatWithin", _a["levels"]["category"]["holm_p_within_kind"], ".3f")
    assert _a["influence"]["sign_survives_every_removal"] and _a["influence_domain"]["sign_survives_every_removal"]
_e3x = j(EVID / "exploratory-e3-new-clusters-2026-12-05/analysis/extension_report_e3_2026-12-05.json")["arms"]
for _tag, _name in (("old", "EOne"), ("new", "EThree")):
    _sd = [a[_tag]["analysis"]["sd"] for k, a in _e3x.items() if k.startswith("P-TAB")]
    put("sd" + _name + "Lo", min(_sd), ".2f"); put("sd" + _name + "Hi", max(_sd), ".2f")
    _n = [a[_tag]["analysis"]["n"] for k, a in _e3x.items() if k.startswith("P-TAB")]
    put("n" + _name + "PerArmLo", min(_n)); put("n" + _name + "PerArmHi", max(_n))
# ---- corpus flow, from the coverage matrix of 2026-12-23 (the current disposition of every record)
# The small-source inventory of 2026-12-06 is kept unchanged: it predates the correction of 2026-12-23 and counts
# as evaluated two records whose runs all failed, so its totals are checked against the matrix and never quoted.
_by_disp: dict[str, list] = {}
for _row in _mx["rows"]:
    _by_disp.setdefault(_row["disposition"], []).append(_row)
_before = ("pilot_evidence", "exploratory_evaluation_e1", "exploratory_evaluation_e2", "exploratory_evaluation_e3")
_evaluated = (*_before, "exploratory_evaluation_e4")
_reserved = ("reserved_holdout", "reserved_outcome_exposed")
_other = ("descriptive_profile_only", "excluded_with_evidence", "attempted_without_result")


def _records(*names):
    return sum(len(_by_disp[n]) for n in names)


def _units(*names):
    return len({r["cluster"] for n in names for r in _by_disp[n]})


put("nEvalBeforeE4", _records(*_before)); put("nEvalE4", _records("exploratory_evaluation_e4"))
assert _e4i["groups_evaluated"] == _records(*_evaluated, "attempted_without_result")
assert _records(*_before) + _records("exploratory_evaluation_e4") == _records(*_evaluated) == RAW["nEval"]
assert _records(*_evaluated, *_reserved, *_other) == R["groups_acquired"]
_flow = [
    ("Evaluated before the small-source study", _before), ("Evaluated in the small-source study", ("exploratory_evaluation_e4",)),
    ("\\textbf{Evaluated}", _evaluated), ("Reserved, unexposed", ("reserved_holdout",)),
    ("Reserved, outcome-exposed", ("reserved_outcome_exposed",)), ("\\textbf{Reserved}", _reserved),
    ("Described only", ("descriptive_profile_only",)), ("Excluded with recorded evidence", ("excluded_with_evidence",)),
    ("Attempted without a result", ("attempted_without_result",)), ("\\textbf{Other}", _other),
]
RAW["flow"] = [[label, _records(*names), _units(*names)] for label, names in _flow]
RAW["flow"].append(["\\textbf{Registered}", R["groups_acquired"], R["clusters_total"]])
put("nEvalUnits", _units(*_evaluated)); put("nOtherGroups", _records(*_other))
assert _units(*_evaluated, *_reserved, *_other) == R["clusters_total"]
_ledger = (ROOT / "verification/studies/run_count_reconciliation_2026-12-23.md").read_text()
for _label, _nm in (("logged attempt lines", "Attempts"), ("distinct attempted runs", "Configurations")):
    put("n" + _nm, int(re.search(rf"\| {_label} \| ([\d,]+) \|", _ledger).group(1).replace(",", "")))
_st = re.search(r"Stored results: ([\d,]+),", _ledger).group(1)
put("nStored", int(_st.replace(",", "")))
put("nStoredUsed", int(re.search(r"so\s+([\d,]+) configurations are used", _ledger).group(1).replace(",", "")))
_e5w = j(EVID / "exploratory-e5-non-uci-2026-12-19/group_cluster_mapping.json")["curators"]
put("nPanel", len(_e5w)); put("nPanelUnstated", sum(v.startswith("unstated:") for v in _e5w.values()))
put("nPanelCurators", len(set(_e5w.values())))
assert all(k.startswith("openml_") for k in _e5w)  # one provider

# study ledger of the exploratory program (constants asserted against the cross-study synthesis)
_syn = (ROOT / "verification/studies/cross_study_synthesis_2026-12-05.md").read_text()
for _phrase in ("| S1 (P-TS per-series scaling) | 4 clusters | 36 | 36 | 0 | cluster |",
                "| E1 | 34 clusters (P-TAB 22, P-TS 12), 10 arms | 1,530 | 1,098 |",
                "| E1b (E1 amendment) | 9 clusters, 5 P-TS arms | 405 | 405 | 0 | cluster |",
                "| E3 (E1 design on new clusters) | 15 clusters (P-TAB 14, P-TS 1), 10 arms | 675 | 675 | 0 | cluster |",
                "| F1 (fusion, re-ranking only) | 34 clusters, 10 arms | 167 participation-arms | 167 | 0 | cluster |",
                "lower in all 10 arms (interval excludes zero in 7)", "Only two of 20 co-primary contrasts survive Holm"):
    assert _phrase in _syn, _phrase

# ---- later studies of 2026-12-26: matched batch replay, calibration, alert channels, family selection, correction log
_ev = ROOT / "verification/evidence"
_mr = j(_ev / "batch_matched_rate_2026-12-26/report.json")["summary"]
RAW["matched"] = [{"label": _lab, **_mr[_key]} for _key, _lab in (
    ("historical", "registered cutoff"), ("matched_0.05", "matched, target 0.05"), ("matched_0.10", "matched, target 0.10"),
    ("matched_0.20", "matched, target 0.20"), ("rank", "rank cutoff on validation"))]
_m = _mr["matched_0.05"]
put("mrClusters", _m["difference"]["clusters"]); put("mrAhead", _m["datasets_rules_ahead"])
for _d, _n in (("constraint_rules", "Rules"), ("isolation_forest", "Forest")):
    put("mr" + _n + "Recall", _m[_d]["recall"], ".3f"); put("mr" + _n + "Far", _m[_d]["false_alert_rate"], ".3f")
    put("mr" + _n + "HistFar", _mr["historical"][_d]["false_alert_rate"], ".3f")
put("mrDiff", _m["difference"]["mean"], ".3f"); put("mrDiffLo", _m["difference"]["low"], ".3f"); put("mrDiffHi", _m["difference"]["high"], ".3f")
_cs = {(r["detector"], r["method"], r["n"]): r for r in j(_ev / "calibration_study_2026-12-26/report.json")["short"]["summary"]
       if r["regime"] == "all"}
_dets = ("constraint_rules", "distribution_distance", "knn", "isolation_forest")
for _meth, _n in (("frozen_rank", "Frozen"), ("rolling_rank", "Rolling"), ("weighted", "Weighted")):
    for _k, _t in (("false_alert_rate", "Far"), ("recall", "Recall")):
        _v = [_cs[d, _meth, 20][_k]["mean"] for d in _dets]
        put("cs" + _n + _t + "Lo", min(_v), ".3f"); put("cs" + _n + _t + "Hi", max(_v), ".3f")
_hl = {(r["detector"], r["condition"], r["n"]): r for r in j(_ev / "history_length_2026-12-27/report.json")["summary"]}
_hlCont = ("distribution_distance", "knn", "isolation_forest")
for _n, _nm in ((20, "Twenty"), (40, "Forty"), (140, "Long")):
    for _cond, _cn in (("exchangeable", "Mix"), ("recent", "Order")):
        _v = [_hl[d, _cond, _n]["within_limit"]["mean"] for d in _hlCont]
        put("hl" + _cn + _nm + "Lo", 100 * min(_v), ".0f"); put("hl" + _cn + _nm + "Hi", 100 * max(_v), ".0f")
_v = [r["false_alert_rate_minus_exchangeable"]["mean"] for r in _hl.values() if r["condition"] == "recent"]
put("hlCostLo", min(_v), ".2f"); put("hlCostHi", max(_v), ".2f")
_eg = j(_ev / "external_generator_2026-12-27/report.json")
_egS = list(_eg["seeds"].values())
for _k, _n in (("encoded_minus_numeric", "Encoding"), ("encoded_minus_generic", "Generic"),
               ("domain_full_minus_generic", "Domain"), ("domain_train_minus_encoded", "Train")):
    for _src, _sn in (("external", "Out"), ("internal", "In")):
        _v = [s["contrasts"][_k][_src]["mean"] for s in _egS]
        put("eg" + _n + _sn + "Lo", min(_v), ".2f"); put("eg" + _n + _sn + "Hi", max(_v), ".2f")
for _a, _n in (("encoded", "Enc"), ("numeric_only", "Num")):
    for _src, _sn in (("external", "Out"), ("internal", "In")):
        _v = [s["by_kind"][_src]["numeric"][_a] for s in _egS]
        put("egNumeric" + _n + _sn + "Lo", min(_v), ".2f"); put("egNumeric" + _n + _sn + "Hi", max(_v), ".2f")
put("egIdle", _eg["cells"]["not_applicable"]); put("egRuns", _eg["cells"]["planned"])
put("egChangedShare", 100 * _eg["cells"]["changed_share_of_requested"], ".0f")
_tc = {e["detector"]: e for e in j(_ev / "chronological_calibration_2026-12-27/report.json")["summary"]
       if (e["class"], e["measure"], e["n"]) == ("observation_time", "false_alert_rate", 40)}
put("tcSources", _tc["knn"]["sources"])
for _k, _n in (("recorded", "Recorded"), ("exchangeable", "Mixed"), ("long_range_b10", "Long"), ("local_b10", "Local")):
    put("tc" + _n + "Lo", min(e[_k]["mean"] for e in _tc.values()), ".3f")
    put("tc" + _n + "Hi", max(e[_k]["mean"] for e in _tc.values()), ".3f")
_vs = j(_ev / "value_swap_2026-12-27/report.json")
_vss = list(_vs["seeds"].values())
for _n, _f in (("Cond", lambda s: s["all"]["recall"]["conditional"]), ("Learned", lambda s: s["all"]["recall"]["learned"]),
               ("Told", lambda s: s["all"]["recall"]["told_column"]),
               ("Gain", lambda s: s["all"]["conditional_minus_learned"]["mean"]),
               ("PredCond", lambda s: s["predictable"]["recall"]["conditional"]),
               ("PredLearned", lambda s: s["predictable"]["recall"]["learned"]),
               ("UnpredTold", lambda s: s["unpredictable"]["recall"]["told_column"])):
    put("vs" + _n + "Lo", min(_f(s) for s in _vss), ".2f")
    put("vs" + _n + "Hi", max(_f(s) for s in _vss), ".2f")
put("vsRuns", _vs["runs"])
_pd = j(_ev / "pudl_detectors_2026-12-27/report.json")
put("pdIncidents", len(_pd["missing_count"]["incidents"]))
put("pdAucLo", min(a["mean_auc"] for a in _pd.values()), ".3f")
put("pdAucHi", max(a["mean_auc"] for a in _pd.values()), ".3f")
put("pdFoundLo", min(a["incidents_found"] for a in _pd.values()))
put("pdFoundHi", max(a["incidents_found"] for a in _pd.values()))
_rc = j(_ev / "pudl_reconciliation_2026-12-27/report.json")
_nu, _rb, _gl = (_rc[k] for k in ("non_utility_property", "rate_base_dropped", "generation_lost"))
put("rcReports", _nu["form_identities"]["affected"])
put("rcRateUnits", _rb["line_coverage"]["affected"])
put("rcRateLineage", 100 * _rb["line_coverage"]["recall"], ".1f")
put("rcRateRelease", 100 * _rb["release_comparison"]["recall"], ".1f")
put("rcRateReleaseFalse", 100 * _rb["release_comparison"]["flagged_share_fixed"], ".1f")
put("rcGenUnits", _gl["conservation"]["affected"])
put("rcGenKeyRecall", 100 * _gl["key_coverage"]["recall"], ".0f")
put("rcGenKeyPrecision", 100 * _gl["key_coverage"]["precision"], ".0f")
put("rcGenFalse", 100 * _gl["conservation"]["flagged_share_fixed"], ".1f")
put("rcGenPrecision", 100 * _gl["conservation"]["precision"], ".1f")
for _k, _n in (("owner_replaced_by_operator", "Owner"), ("swapped_balances", "Swap")):
    put("rc" + _n + "Recall", 100 * _rc["cell_faults"][_k]["recall"], ".0f")
    put("rc" + _n + "False", 100 * _rc["cell_faults"][_k]["flagged_share_fixed"], ".1f")
put("rcCondAuc", _rc["conditional"]["mean_auc"], ".3f")
put("rcCondFound", _rc["conditional"]["incidents_found"])
_cf = j(_ev / "conditional_failure_2026-12-27/report.json")
put("cfGained", sum(v["B"] - v["A"] >= 0.1 for v in _cf.values()))
put("cfMeanA", statistics.mean(v["A"] for v in _cf.values()), ".2f")
put("cfMeanB", statistics.mean(v["B"] for v in _cf.values()), ".2f")
put("cfOwnerSeparationComplement",
    100 * (1 - _cf["owner_replaced_by_operator"]["columns"]["utility_id_pudl"]["separation"]), ".0f")
_wm = j(_ev / "wikimedia_loss_2026-12-27/report.json")
put("wmIncidents", len(_wm["incidents"]))
put("wmFound", _wm["summary"]["seasonal_deficit"]["found"])
put("wmNoticed", _wm["summary"]["seasonal_deficit"]["noticed"])
_sr = j(_ev / "staged_reconciliation_2026-12-27/report.json")
_sm = _sr["mean"]
for _n, _k in (("Retail", "online_retail"), ("Fines", "road_fines"), ("Sales", "property_sales")):
    put("sr" + _n + "Loads", _sr["sources"][_k]["test_loads"])
_vol = _sm["any"]["missing_random:0.2"]["volume@calibrated"]
put("srVolRecall", _vol["recall"], ".2f"); put("srVolFar", _vol["false_alerts"], ".2f")
_zt = [e["record_reconciliation@zero_tolerance"]["false_alerts"] for c, v in _sm.items() if ":" in c
       for e in v.values() if "record_reconciliation@zero_tolerance" in e]
put("srZeroFarLo", min(_zt), ".2f")
_persist = [e["record_reconciliation@calibrated"]["recall"] for f, e in _sm["exact"].items() if f.startswith("persistent")]
put("srPersistLo", min(_persist), ".2f"); put("srPersistHi", max(_persist), ".2f")
_burst = [e["record_reconciliation@calibrated"] for c, v in _sm.items() if c.startswith("burst") for e in v.values()]
put("srBurstFarLo", min(e["false_alerts_in_burst"] for e in _burst), ".2f")
_rows = []
for _lab, _c in (("Exact", "exact"), ("Late arrivals, 1\\%", "late_arrivals:0.01"), ("Late arrivals, 5\\%", "late_arrivals:0.05"),
                 ("Later corrections, 5\\%", "corrections:0.05"), ("Incomplete copy, 5\\%", "incomplete_copy:0.05"),
                 ("Outdated mapping, 5\\%", "outdated_mapping:0.05"), ("Business rule unknown", "unknown_rule")):
    _cells = []
    for _s in ("0.01", "0.05", "0.2"):
        _e = _sm[_c]["missing_random:" + _s]["record_reconciliation@calibrated"]
        _cells.append(f"{_e['recall']:.2f}")
    _k1 = _sm[_c]["missing_random:0.01"]["key_reconciliation@calibrated"]
    _rows.append(f"{_lab} & " + " & ".join(_cells) + f" & {_e['false_alerts']:.2f} & {_k1['recall']:.2f} / {_k1['false_alerts']:.2f}\\\\")
# a macro, as for the cost table: \input inside a tabular breaks the closing rule
(BUILD / "tab_staged.tex").write_text("\\newcommand{\\stagedRows}{%\n" + "\n".join(_rows) + "}\n")
_or = list(j(_ev / "observed_revisions_2026-12-27/report.json").values())
put("orLoads", sum(t["loads"] for t in _or))
put("orUnchanged", 100 * min(t["post_hoc_material"]["loads_unchanged"] for t in _or), ".0f")
put("orMedian", 100 * max(t["post_hoc_material"]["median_share_of_changed_loads"] for t in _or), ".1f")
with (_ev / "clustered_revisions_2026-12-27/over_pairs.csv").open() as _fh:
    _cr = [r for r in csv.DictReader(_fh) if not r["world"] and float(r["tau"]) == 1e-3]


def _replay(table, method, point, fault="missing_random", share=0.01):
    (row,) = [r for r in _cr if r["table"].endswith(table) and (r["method"], r["point"]) == (method, point)
              and (r["fault"], float(r["share"])) == (fault, share)]
    return {k: float(v) for k, v in row.items() if v and k not in ("table", "world", "method", "point", "fault")}


_ref = []
for _lab, _c in (("Exact", "exact"), ("Late arrivals in every load, 1\\%", "late_arrivals:0.01"),
                 ("Later corrections in every load, 5\\%", "corrections:0.05")):
    _e = _sm[_c]["missing_random:0.01"]
    _z, _k = _e["record_reconciliation@zero_tolerance"], _e["record_reconciliation@calibrated"]
    _ref.append(f"{_lab} & {_z['recall']:.2f} & {_z['false_alerts']:.2f} & {_k['recall']:.2f} & {_k['false_alerts']:.2f}\\\\")
for _lab, _t in (("Observed revisions, generation and fuel", "generation_fuel"), ("Observed revisions, boiler fuel", "boiler_fuel")):
    _z, _k = _replay(_t, "record", "strict"), _replay(_t, "record", "all_earlier")
    _ref.append(f"{_lab} & {_z['recall']:.2f} & {_z['far']:.2f} & {_k['recall']:.2f} & {_k['far']:.2f}\\\\")
_rp = _ev / "producer_replication_2026-12-28"
with gzip.open(_rp / "over_pairs.csv.gz", "rt") as _fh:
    _pr = [r for r in csv.DictReader(_fh) if not r["world"] and float(r["tau"]) == 1e-3]
with (_rp / "revisions.csv").open() as _fh:
    _rv = list(csv.DictReader(_fh))


def _producer(name, method, point, col, fault="missing_random", share=0.01):
    # LEHD has one series per state: the figure is the mean over states
    return float(np.mean([float(r[col]) for r in _pr if r["producer"] == name and (r["method"], r["point"]) ==
                          (method, point) and (r["fault"], float(r["share"])) == (fault, share)]))


for _lab, _n in (("Observed revisions, workforce indicators", "LEHD"), ("Observed revisions, county series", "JHU"),
                 ("Observed revisions, province series", "DPC")):
    _ref.append(f"{_lab} & " + " & ".join(f"{_producer(_n, 'record', p, k):.2f}"
                for p in ("strict", "percentile_5") for k in ("recall", "far")) + "\\\\")


def _loads(producer):
    return 100 * float(np.mean([float(r["loads_any_material"]) for r in _rv if r["producer"] == producer]))


put("prLehdLoads", _loads("LEHD"), ".0f")
put("prJhuLoads", _loads("JHU"), ".0f")
put("prLehdRecords", 100 * float(np.mean([float(r["material_records"]) for r in _rv if r["producer"] == "LEHD"])), ".0f")
for _k, _name in (("Lehd", "LEHD"), ("Jhu", "JHU")):
    put(f"pr{_k}PctFar", _producer(_name, "record", "percentile_5", "far"), ".2f")
    put(f"pr{_k}PctRecall", _producer(_name, "record", "percentile_5", "recall"), ".2f")
put("prLehdAggRecall", _producer("LEHD", "aggregate", "strict", "recall"), ".2f")
put("prLehdAggFar", _producer("LEHD", "aggregate", "strict", "far"), ".2f")
put("prLehdAggScaled", _producer("LEHD", "aggregate", "strict", "recall", "scaled"), ".2f")
put("prPublishedFar", _producer("JHU", "published", "three_state", "far", "scaled", 0.05), ".2f")
_ph = j(_rp / "posthoc.json")["jhu_log"]
put("prLogListed", 100 * max(x["revised_listed"] for x in _ph), ".0f")
put("prLogChanged", 100 * min(x["listed_changed"] for x in _ph if x["listed_changed"] is not None), ".0f")
_li = j(_ev / "lehd_incident_2026-12-28/report.json")
put("liCells", _li["Sep"]["cells"])
put("liCellsEmp", _li["Emp"]["cells"])
put("liChanged", 100 * min(_li[m]["share_changed_by_correction"] for m in ("Sep", "Emp")), ".0f")
put("liSep", 100 * _li["Sep"]["median_change"], ".1f")
put("liEmp", -100 * _li["Emp"]["median_change"], ".1f")
_fo = j(_ev / "entity_information_2026-12-28/folds_fixed.json")
for _k, _n in (("Cash", "cash_flow_metadata_override"), ("Meter", "metering_column_map"), ("Swap", "swapped_balances")):
    put(f"ab{_k}Entity", _fo[_n]["entity"], ".2f")
_ei = j(_ev / "entity_information_2026-12-28/report.json")["a"]
put("eiGapHi", max(v[f"known{a}"]["mean"] - v[f"unseen{a}"]["mean"] for v in _ei.values()
                   for a in ("", "_correct") if f"known{a}" in v), ".2f")
_an = j(_ev / "conditional_ablation_2026-12-28/report.json")
for _k, _n in (("Cash", "cash_flow_metadata_override"), ("Meter", "metering_column_map"), ("Swap", "swapped_balances")):
    put(f"ab{_k}Found", _an[_n]["natural"]["mean"], ".2f")
put("eiIncidents", len(_ei))
# the published log, over the release pairs whose entries can be matched at all
_match = {x["pair"] for x in _rv if x["series"] == "jhu_us" and float(x["matched"]) > 0}
put("prLogMatchedPairs", len(_match))
_pp = pd.read_csv(_rp / "published_log_matched.csv")
put("prPublishedMatchedFar", float(_pp[_pp["pair"].isin(_match)]["far"].mean()), ".2f")
with gzip.open(_ev / "size_aware_2026-12-28/over_pairs.csv.gz", "rt") as _h:
    _sa = {(r["unit"], r["score"], r["point"], r["fault"], float(r["share"])): r for r in csv.DictReader(_h)}


def _size(unit, score, col="recall", fault="missing", share=0.01):
    return float(_sa[unit, score, "percentile_5", fault, share][col])


put("saKeyMissing", _size("LEHD", "key"), ".2f")
put("saGroupMissing", _size("LEHD", "group_totals"), ".2f")
put("saGroupMissingFar", _size("LEHD", "group_totals", "far"), ".2f")
put("saGroupScaled", _size("LEHD", "group_totals", fault="change_0.1", share=0.05), ".2f")
put("saJhuGroupMissing", _size("JHU", "group_totals"), ".2f")
_cc = j(_ev / "covidcast_incident_2026-12-28/report.json")["smoothed_tested_14d"]["checks"]["within"]
put("ccWithin", _cc["faulty"], ".2f")
put("ccWithinCorrect", _cc["correct"], ".2f")
put("ccWithinBefore", _cc["earlier_max"], ".2f")
_vs = pd.read_csv(_ev / "value_size_2026-12-29/over_pairs.csv.gz")
_vs = _vs[(_vs.score == "unusual") & (_vs.point == "percentile_5") & (_vs.share == 0.01)]
for _n, _f in (("Change", "change_0.1"), ("Zero", "zeroed")):
    for _u, _s in (("LEHD", "Lehd"), ("JHU", "Jhu")):
        put(f"vs{_n}{_s}", _vs[(_vs.unit == _u) & (_vs.fault == _f)].recall.iloc[0], ".2f")
_dp = j(_ev / "delphi_incidents_2026-12-29/report.json")
_nat = _dp["national"]["large_errors"]
put("dpNatFound", len(_nat["checks"]["within_states"]["fired"]), "d")
put("dpNatIssues", len(_nat["issues"]), "d")
put("dpStatesDown", max(v[0] for v in _dp["cumulative"]["regions_decreasing"].values()), "d")
_wrong = {str(i) for i in _dp["cumulative"]["large_errors"]["issues"]}
_other = [v[0] for k, v in _dp["cumulative"]["regions_decreasing"].items() if k not in _wrong]
put("dpOtherFired", sum(n > 0 for n in _other), "d")
put("dpOtherIssues", len(_other), "d")
put("dpOtherStates", max(_other), "d")

# Injected scale faults at a second producer: partial and complete propagation.
_wd = j(_ev / "wdi_propagation_2026-12-29/report.json")
_wg = {(r["years"], r["series"], r["factor"]): r for r in _wd["controlled"]["scenarios"]}
_wt = _wd["controlled"]["thresholds"]["all_years"]
put("wdCountries", _wd["controlled"]["countries"], "d")
put("wdStepFold", float(np.exp(_wt["step"])), ".0f")
put("wdHistoryFold", float(np.exp(_wt["previous_release"])), ".1f")
put("wdPartsTwo", _wg["all_years", "components", 2.0]["parts_and_whole"], ".2f")
put("wdStepPartial", _wg["last_six", "components", 1000.0]["step"], ".2f")
put("wdStepFull", _wg["all_years", "components", 1000.0]["step"], ".2f")
put("wdAllInternal", max(_wg["all_years", "every_amount", 1000.0][c]
                         for c in ("step", "parts_and_whole", "second_calculation")), ".2f")
put("wdAllHistory", _wg["all_years", "every_amount", 1000.0]["previous_release"], ".2f")
_cal = _wd["calibration"]
for _k, _n in (("other_countries", "Other"), ("earlier_years", "Past")):
    _f = [v for r in _cal[_k] for v in r["false_alerts"].values()]
    put(f"wdCal{_n}Lo", min(_f), ".2f")
    put(f"wdCal{_n}Hi", max(_f), ".2f")
_f = [r["detected"]["parts_and_whole"] for r in _cal["earlier_years_contaminated"]]
put("wdCalDirtyPartsLo", min(_f), ".2f")
put("wdCalDirtyPartsHi", max(_f), ".2f")
# Federal Reserve incidents read as issued.
_fr = j(_ev / "fed_incidents_2026-12-29/report.json")
_fc = {c["key"]: c for c in _fr["cases"]}
put("frCandidates", len(_fr["cases"]), "d")
put("frIncidents", _fr["panel"]["by_notice"]["incidents"], "d")
put("frCells", _fr["panel"]["by_notice"]["primary_cells"], "d")
_aug = _fc["rates_3_aug_2026"]["checks"]
put("frAugCells", _aug["jump|faulty"]["faulty_cells"], "d")
put("frAugJump", _aug["jump|faulty"]["faulty_flagged"], "d")
put("frAugBack", _aug["jump|faulty"]["series_recovery_flagged"], "d")
put("frBondCells", _fc["bond_rates_2016"]["primary_cells"], "d")
put("frMemoCells", _fc["accounts_memo_2021"]["primary_cells"], "d")
put("frMemoFaulty", _fc["accounts_memo_2021"]["checks"]["previous_version|faulty"]["faulty_flagged"], "d")
put("frMemoCorrected", _fc["accounts_memo_2021"]["checks"]["previous_version|corrected"]["faulty_flagged"], "d")

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

_n = _wd["coverage"]["countries"]
_cov = [r for r in _wd["coverage"]["by_coverage"] if r["factor"] == 10.0]
_time = [r for r in _wd["coverage"]["over_time"] if r["factor"] == 10.0]
with plt.rc_context({"font.size": 7}):
    _fig, (_a, _b2) = plt.subplots(2, 1, figsize=(3.4, 3.9), constrained_layout=True)
    _x = [100 * r["countries_affected"] / _n for r in _cov]
    for _lab, _key, _who, _style in (
            ("parts against GDP, affected", "parts_and_whole", "affected", "ks-"),
            ("peer comparison, affected", "peer_comparison", "affected", "C0o-"),
            ("peer comparison, unaffected", "peer_comparison", "unaffected", "C3^--")):
        _a.plot([x for x, r in zip(_x, _cov) if r[_who]], [r[_who][_key] for r in _cov if r[_who]],
                _style, label=_lab, ms=3.5)
    _a.set(xlabel="countries affected (%), one year", ylabel="share flagged", ylim=(-0.04, 1.08))
    for _lab, _key, _style in (("step from the year before", "step", "C1o-"),
                               ("parts against GDP", "parts_and_whole", "ks-"),
                               ("peer comparison", "peer_comparison", "C0^--")):
        _b2.plot([r["year"] for r in _time], [r[_key] for r in _time], _style, label=_lab, ms=3.5)
    _a.axhline(0.05, color="0.5", lw=0.8, ls=":", label="background alert rate (0.05)")
    _b2.axhline(0.05, color="0.5", lw=0.8, ls=":")
    _b2.annotate("recovery", (2014, 1.0), (2014.35, 0.72), arrowprops={"arrowstyle": "->", "lw": 0.6})
    _b2.annotate("onset", (2010, 1.0), (2008.3, 0.72), arrowprops={"arrowstyle": "->", "lw": 0.6})
    _b2.axvspan(2009.5, 2013.5, color="0.9", zorder=0)
    _b2.set(xlabel="year; every country faulty in 2010 to 2013 (shaded)", ylabel="share flagged",
            ylim=(-0.04, 1.08))
    for _ax in (_a, _b2):
        _ax.legend(frameon=False, fontsize=6, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
    _fig.savefig(FIGS / "propagation.png", dpi=300, metadata={"Software": None})
    plt.close(_fig)

# Outside reference for the August exchange rates.
_er = j(_ev / "independent_reference_2026-12-29/report.json")["european_central_bank"]["currencies"]
put("extRef", _er["largest"]["affected_with_reference"], "d")
put("extAffected", len(j(_ev / "independent_reference_2026-12-29/report.json")["european_central_bank"]["affected_currencies"]), "d")
put("extOther", _er["largest"]["unaffected_cells"], "d")
for _p, _n in (("largest", "Largest"), ("q99", "Q")):
    put(f"ext{_n}Hit", len(_er[_p]["affected_flagged"]), "d")
    put(f"ext{_n}False", _er[_p]["unaffected_flagged"], "d")
put("wdCalOtherNominal", next(r for r in _time if r["year"] == 2011)["step"], ".2f")

# Office for National Statistics corrections read as superseded files.
_on = j(_ev / "ons_incidents_2026-12-29/report.json")
_oc = [c for c in _on["cases"] if c.get("primary_cells")]
put("onsEligible", len(_on["cases"]), "d")
put("onsIncidents", _on["panel"]["by_notice"]["incidents"], "d")
put("onsDefects", _on["panel"]["by_defect"]["incidents"], "d")
put("onsCells", _on["panel"]["by_notice"]["primary_cells"])
put("onsSame", sum(c["wrong_as_before"] for c in _oc))
put("onsHeld", sum(c["wrong_held_before"] for c in _oc))
_orc = j(_ev / "ons_recount_2026-12-30/report.json")
assert _orc["0.001"]["repeated_before"] == sum(c["wrong_as_before"] for c in _oc)
_shares = [100 * v["repeated_before"] / v["present_before"] for v in _orc["fixed_scope"].values()]
put("onsShareLo", min(_shares), ".0f")
put("onsShareHi", max(_shares), ".0f")
for _side, _n in (("annual_only", "Annual"), ("quarters_only", "Quarter"), ("both", "Both")):
    _v = [c["sides"][_side] for c in _oc if "sides" in c]
    put(f"ons{_n}Hit", sum(a for a, _ in _v))
    put(f"ons{_n}All", sum(b for _, b in _v))

# Detector families on those corrections.
_od = j(_ev / "ons_detectors_2026-12-29/report.json")
_oa = _od["analysis"]["primary"]
put("ondUnits", _oa["auc"]["units"], "d")
for _k, _n in (("alone/rules", "AloneRules"), ("alone/classical", "AloneClassical"),
               ("with_previous/classical", "PrevClassical")):
    put(f"ond{_n}", _oa["auc"]["mean"][_k], ".2f")
_c = _oa["auc"]["contrasts"]["classical_minus_rules_alone"]
put("ondGap", _c["mean"], ".3f")
put("ondGapLo", _c["interval"][0], ".3f")
put("ondGapHi", _c["interval"][1], ".3f")
_c = _oa["auc"]["contrasts"]["previous_release_minus_alone_classical"]
put("ondPrevGapLo", _c["interval"][0], "+.2f")
put("ondPrevGapHi", _c["interval"][1], "+.2f")
for _k, _n in (("persistent", "Held"), ("new", "Fresh")):
    put(f"ond{_n}", _od["analysis"]["strata"][_k]["auc"]["mean"]["with_previous/classical"], ".2f")
    put(f"ond{_n}Units", _od["analysis"]["strata"][_k]["auc"]["units"], "d")
put("ondRecall", _oa["recall_1pct"]["mean"]["alone/classical"], ".2f")
put("ondPrecision", 100 * _oa["precision_1pct"]["mean"]["alone/classical"], ".1f")
put("ondFalseLo", 100 * _oa["false_alerts_1pct"]["mean"]["with_previous/rules"], ".0f")
put("ondFalseHi", 100 * _oa["false_alerts_1pct"]["mean"]["with_previous/classical"], ".0f")
_h = _od["analysis"]["sensitivity"]["high_confidence"]
put("ondStrictUnits", _h["units"], "d")
put("ondStrictRules", _h["mean"]["alone/rules"], ".2f")
put("ondStrictClassical", _h["mean"]["alone/classical"], ".2f")

# The same detectors without the annual-quarter feature.
_oab = j(_ev / "ons_ablation_2026-12-29/report.json")["incidents"]
_keys = {c["key"]: c["cluster"] for c in _od["cohort"]} if "cohort" in _od else {
    c["key"]: c["cluster"] for c in j(_ev / "ons_detectors_2026-12-29/cohort.json")["cohort"]}
_fam = {}
for _i in _oab:
    if _i["results"]:
        _r = _i["results"]
        _d = (np.mean([v["auc"] for k, v in _r.items() if k.startswith("semantic_free/") and k.split("/")[1] not in ("zscore", "iqr")])
              - np.mean([_r[f"semantic_free/{m}"]["auc"] for m in ("zscore", "iqr")]))
        _fam.setdefault(_keys.get(_i["key"], _i["key"]), []).append(_d)
_v = np.array([np.mean(x) for _, x in sorted(_fam.items())])
_rng = np.random.default_rng(20261229)
_boot = _v[_rng.integers(0, len(_v), (10_000, len(_v)))].mean(axis=1)
put("oaFreeGap", _v.mean(), ".3f")
put("oaFreeLo", np.quantile(_boot, 0.025), "+.3f")
put("oaFreeHi", np.quantile(_boot, 0.975), "+.3f")

# Documented relations on the same corrections.
_oc2 = j(_ev / "ons_constraints_2026-12-29/report.json")
_a = _oc2["analysis"]["all"]
put("ocUnits", _a["units"], "d")
put("ocCheck", _a["auc"]["mean"]["constraints"], ".2f")
put("ocClassical", _a["auc"]["mean"]["generic/classical"], ".2f")
_c = _a["auc"]["contrasts"]["residuals_minus_generic_classical"]
put("ocResidLo", _c["interval"][0], "+.2f")
put("ocResidHi", _c["interval"][1], "+.2f")
for _k, _n in (("as_registered", "Raw"), ("post_hoc_screened", "Screened")):
    _d = [i["relations_broken"][_k] for i in _oc2["incidents"]]
    put(f"oc{_n}False", 100 * sum(x["unchanged_flagged"] for x in _d) / sum(x["unchanged_covered"] for x in _d),
        ".1f" if _n == "Raw" else ".2f")
_allw = {}
for _i in _oc2["incidents"]:
    _v = _i["results"]["constraints"]["recall"] * _i["covered_wrong"] / _i["wrong_cells"] if _i["results"] else 0.0
    _allw.setdefault(_keys.get(_i["key"], _i["key"]), []).append(_v)
put("ocAllRecall", sum(sum(v) / len(v) for v in _allw.values()) / len(_allw), ".2f")
put("ocBreaking", sum(i["relations_broken"]["as_registered"]["breaks_only_when_faulty"] > 0
                      for i in _oc2["incidents"]), "d")
# Relations read from the producer's tables against relations read from titles.
_om = j(_ev / "ons_mapping_2026-12-30/report.json")
_t = _om["totals"]
_wrong = _t["wrong_cells"]
put("omTitles", 100 * _t["coverage"]["titles"] / _wrong, ".0f")
put("omTables", 100 * _t["coverage"]["tables"] / _wrong, ".0f")
_added = {k: v for k, v in _t["titles_to_tables"].items() if k.startswith("unavailable>") and not k.endswith(">unavailable")}
put("omNew", sum(_added.values()), "d")
put("omNewBroken", _added["unavailable>broken"], "d")
for _k, _n in (("preserved", "Preserved"), ("unavailable", "None"), ("broken", "Broken")):
    put(f"om{_n}", 100 * _t["status"]["both"][_k] / _wrong, ".0f")
_oa = json.loads((ROOT / "verification/evidence/ons_attribution_2026-12-30/report.json").read_text())["both"]
put("omSpecific", _oa["broken, clears when corrected"], "d")
put("omAlsoBroken", _oa["broken, also when corrected"], "d")
put("omBrokenCount", _t["status"]["both"]["broken"], "d")
put("omSpecificShare", 100 * _oa["broken, clears when corrected"] / _wrong, ".1f")
_un = json.loads((ROOT / "verification/evidence/unseen_constraints_2026-12-30/report.json").read_text())
_uk = _un["summary"]["kept"]
put("unNotices", len(_un["incidents"]), "d")
put("unDatasets", len({i["key"].rsplit("_v", 1)[0] for i in _un["incidents"]}), "d")
put("unClusters", _uk["clusters"], "d")
put("unCoverage", 100 * _uk["coverage"]["mean"], ".0f")
put("unViolated", 100 * _uk["violated"]["mean"], ".1f")
put("unSpecific", 100 * _uk["specific"]["mean"], ".1f")
put("unDeclared", 100 * _un["summary"]["declared only"]["coverage"]["mean"], ".0f")
_do = json.loads((ROOT / "verification/evidence/detection_objectives_2026-12-30/report.json").read_text())
for _d, _n in (("predist", "Predist"), ("ibm", "Ibm")):
    _a = [a for a in _do[_d]["stored"]["arms"] if (a["unit"], a["input"], a["mode"]) == ("batch", "raw", "frozen")]
    for _k, _m in (("event", "Event"), ("state", "State"), ("event_chance", "Chance")):
        put(f"do{_n}{_m}", sum(a[_k] for a in _a) / len(_a), ".2f")
_co = json.loads((ROOT / "verification/evidence/causal_objectives_2026-12-30/report.json").read_text())
_pairs = [p for d in _co["datasets"].values() for p in d.values()]
put("coLo", 100 * min(p["achieved_rates"][0] for p in _pairs), ".1f")
put("coHi", 100 * max(p["achieved_rates"][1] for p in _pairs), ".0f")
put("coUnequal", sum(not p["comparable"] for p in _pairs), "d")
_c = _om["analysis"]["common"]
put("omCommonUnits", _c["units"], "d")
put("omCommonFarTables", 100 * _c["false_alerts"]["mean"]["check/tables"], ".1f")
put("omCommonFarTitles", 100 * _c["false_alerts"]["mean"]["check/titles"], ".1f")
put("omRecallBoth", _om["analysis"]["complete"]["recall"]["mean"]["check/both"], ".2f")
put("omRecallScreened", _om["analysis"]["complete"]["recall"]["mean"]["check/screened"], ".2f")
(BUILD / "tab_reference.tex").write_text("\\newcommand{\\referenceRows}{%\n" + "\n".join(_ref) + "}\n")
_b = "boiler_fuel"
put("crBoilerCalScaled", _replay(_b, "record", "all_earlier", "scaled")["recall"], ".2f")
put("crStrictFarMax", max(_replay(t, "record", "strict")["far_high"] for t in ("generation_fuel", _b)), ".2f")
_persist = [float(r["recall"]) for r in csv.DictReader((_ev / "clustered_revisions_2026-12-27/over_pairs.csv").open())
            if r["world"] and r["point"] in ("all_earlier", "previous") and float(r["tau"]) == 1e-3]
put("crPersistHi", max(_persist), ".2f")
_logs = [_replay(t, "log", "three_state", share=0.05) for t in ("generation_fuel", _b)]
put("crAbstain", 100 * max(x["abstain_clean"] for x in _logs), ".0f")
put("crLogRecall", min(_replay(t, "log", "three_state", f, 0.05)["recall"] for t in ("generation_fuel", _b)
                       for f in ("missing_random", "missing_tail", "duplicates", "swapped", "scaled")), ".2f")
_lossy = [_replay(t, "lossy_log", "three_state", share=0.05) for t in ("generation_fuel", _b)]
put("crLossyFar", max(x["far"] for x in _lossy), ".2f")
put("csClusters", _cs["knn", "frozen_rank", 20]["recall"]["clusters"])
put("csLinearSixteenFar", _cs["constraint_rules", "frozen_linear", 16]["false_alert_rate"]["mean"], ".3f")
put("csAdjRecall", _cs["constraint_rules", "adaptive_adjudicated", 20]["recall"]["mean"], ".3f")
put("csAdjFar", _cs["constraint_rules", "adaptive_adjudicated", 20]["false_alert_rate"]["mean"], ".3f")
put("csAdjAbstain", 100 * _cs["constraint_rules", "adaptive_adjudicated", 20]["abstention"]["mean"], ".0f")
put("csMatchedRecall", _cs["constraint_rules", "matched", 0]["recall"]["mean"], ".3f")
put("csMatchedFar", _cs["constraint_rules", "matched", 0]["false_alert_rate"]["mean"], ".3f")
_ch = {(r["policy"]): r for r in j(_ev / "alert_channels_2026-12-26/report.json")["short"]["summary"]
       if r["budget"] == 0.05 and r["mechanism"] == "all"}
_k = _ch["channels_knn"]
put("chClusters", _k["recall"]["clusters"])
put("chRulesRecall", _ch["constraint_rules"]["recall"]["mean"], ".3f"); put("chRulesFar", _ch["constraint_rules"]["false_alert_rate"]["mean"], ".3f")
put("chRecall", _k["recall"]["mean"], ".3f"); put("chFar", _k["false_alert_rate"]["mean"], ".3f")
for _key, _n in (("recall_minus_rules", "Gain"), ("false_alert_rate_minus_rules", "Cost")):
    put("ch" + _n, _k[_key]["mean"], ".3f"); put("ch" + _n + "Lo", _k[_key]["low"], ".3f"); put("ch" + _n + "Hi", _k[_key]["high"], ".3f")
_fs26 = j(_ev / "family_selection_2026-12-26/report.json")
_sel = {arm: {(r["scheme"], r["contrast"]): r for r in _fs26[arm] if "contrast" in r} for arm in ("registered", "injected")}
RAW["selection"] = []
for _scheme, _lab in (("average", "family average"), ("fixed", "fixed representative"), ("nested", "chosen on other tables"),
                      ("external", "chosen on an external pool"), ("nested_of_two", "chosen on other tables, two members"),
                      ("retrospective_best", "best on the test table (diagnostic)")):
    _row = {"label": _lab}
    for _arm in ("registered", "injected"):
        for _c, _short in (("rules - classical", "rc"), ("classical - neural", "cn")):
            _r = _sel[_arm].get((_scheme, _c))
            _row[_arm + "_" + _short] = None if _r is None else [_r["mean"], _r["low"], _r["high"]]
    RAW["selection"].append(_row)
for _scheme, _n in (("average", "Average"), ("fixed", "Fixed"), ("nested", "Nested"), ("external", "External"),
                    ("nested_of_two", "Two"), ("retrospective_best", "Retro")):
    _r = _sel["registered"][_scheme, "rules - classical"]
    put("sel" + _n, f"{_pts(_r['mean'])} [{_pts(_r['low'])}, {_pts(_r['high'])}]")
assert abs(_sel["registered"]["average", "rules - classical"]["mean"] - RAW["reversal"][0]["mean"][0]) < 1e-9
assert abs(_sel["registered"]["retrospective_best", "rules - classical"]["mean"] - RAW["reversal"][0]["max"][0]) < 1e-9
_jc = j(_ev / "jhu_errata_check_2026-12-26/report.json")
_je = j(_ev / "jhu_pilot_2026-12-26/eligibility.json")["stop_rule"]
_dp = j(_ev / "dpc_eligibility_2026-12-27/eligibility.json")["stop_rule"]
put("dpcIncidents", _dp["incidents"]); put("dpcCells", _dp["cells"])
put("jhuRows", _jc["rows_with_stated_fault"]); put("jhuReconstructed", _jc["verdicts"]["reconstructed"])
put("jhuValued", _jc["verdicts"]["reconstructed"] + _jc["verdicts"]["cell not found"])
put("jhuIncidents", _je["incidents"]); put("jhuCells", _je["cells"]); put("jhuShare", 100 * _je["largest_share"], ".0f")

for r_ in rows:
    r_.pop("rows", None)
(BUILD / "matrix.json").write_text(json.dumps(rows, indent=0))
(BUILD / "facts.tex").write_text(
    "% generated by gen/facts.py; do not edit\n"
    + "".join(f"\\newcommand{{\\{k}}}{{{v}\\xspace}}\n" for k, v in sorted(M.items())))
(BUILD / "facts.json").write_text(json.dumps(RAW, indent=1, default=str, sort_keys=True))
print(len(M), "macros;", len(rows), "matrix rows")
