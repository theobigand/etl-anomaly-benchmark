"""LaTeX table bodies generated from committed evidence (run after facts.py)."""
from __future__ import annotations

import json
from collections import Counter

from common import BUILD, V2

F = json.loads((BUILD / "facts.json").read_text())
PF = json.loads((BUILD / "publication_facts.json").read_text())


def esc(t: str) -> str:
    return (t.replace("\\", "").replace("&", "\\&").replace("_", "\\_").replace("%", "\\%").replace("#", "\\#"))


def tt(t: str) -> str:
    return "\\texttt{" + esc(t) + "}"


# ---- categories
STRUCT = {"C1": ("flat tables", "P-TAB"), "C2a": ("mixed and categorical tables", "P-TAB"),
          "C2b": ("transactional tables", "P-TAB"), "C3": ("time series", "P-TS"),
          "C4": ("event sequences and logs", "P-SEQ"), "C5": ("relational tables", "P-REL"),
          "C6": ("nested documents", "P-NEST")}
lines = []
tot = Counter()
for c, (name, pr) in STRUCT.items():
    b = F["bycat"][c]
    lines.append(f"{c} & {name} & {pr} & {b['groups']} & {b['clusters']} & {b['exec']} & {b['nat']} \\\\")
    tot.update(groups=b["groups"], clusters=b["clusters"], exec=b["exec"], nat=b["nat"])
lines.append("\\midrule")
lines.append(f"\\multicolumn{{3}}{{l}}{{Sum over categories}} & {tot['groups']} & {tot['clusters']} & {tot['exec']} & {tot['nat']} \\\\")
lines.append(f"\\multicolumn{{3}}{{l}}{{Distinct groups, clusters}} & {F['nGroups']} & {F['nClusters']} & {F['nTBgroups']} & {F['nNatLabels']} \\\\")
(BUILD / "tab_categories.tex").write_text("\n".join(lines) + "\n")

# ---- cohorts
coh = F["cohorts"]
names = [("strict_confirmatory_holdout", "Confirmatory holdout", "unexposed, floor met; sealed until confirmation"),
         ("unit_pilot_candidate", "Pilot", "unexposed, floor met; variance estimate only"),
         ("technical_plumbing_calibration", "Plumbing", "unexposed; software calibration only"),
         ("below_floor_descriptive_or_sensitivity", "Below floor", "descriptive and sensitivity analyses"),
         ("outcome_exposed_exploratory", "Outcome-exposed", "exploratory, external validity")]
L = [f"{n} & {coh[k]['groups']} & {coh[k]['clusters']} & {coh[k]['temporal_batch_overlap_groups']} & {d} \\\\"
     for k, n, d in names]
(BUILD / "tab_cohorts.tex").write_text("\n".join(L) + "\n")

# ---- clustered table: keep the source-level columns only (idempotent)
_cl = BUILD / "tab_clustered.tex"
_rows = []
for line in _cl.read_text().splitlines():
    cells = [c.strip() for c in line.rstrip("\\").strip().split("&")]
    if len(cells) == 5:
        _p = "$<$0.001" if cells[4] == "0.000" else cells[4]  # a resampled p is never exactly zero
        _rows.append(f"{cells[0]} & {cells[1]} & {cells[3]} & {_p} \\\\")
    else:
        _rows.append(line)
_cl.write_text("\n".join(_rows) + "\n")

# ---- protocols (appendix)
ap = json.load(open(V2 / "anomaly_protocols.json"))["protocols"]
order = ["P-TAB", "P-TS", "P-SEQ", "P-REL", "P-NEST"]
L = []
for p in order:
    d = ap[p]
    mech = ", ".join(esc(m.replace("_", " ")) for m in d["mechanisms"])
    L.append(f"\\textbf{{{p}}} & {mech} & {esc(d['needs'])} \\\\")
    L.append("\\addlinespace[2pt]")
(BUILD / "tab_protocols.tex").write_text("\n".join(L) + "\n")

# ---- feature access
app = json.load(open(V2 / "detector_applicability.json"))["matrix"]
units = [("row", "P-TAB"), ("time_window", "P-TS"), ("event_sequence", "P-SEQ"), ("relationship", "P-REL"), ("nested_path", "P-NEST")]
L = []
for u, p in units:
    cells = [x for x in app if x["unit"] == u]
    learned = next(x for x in cells if x["family"] == "classical")["representation"]
    native = [x for x in cells if x["kind"] == "constraint_rule_deterministic"]
    nat = tt(native[0]["detector"]) if native else "Great Expectations"
    L.append(f"{p} & {esc(u.replace('_', ' '))} & {esc(learned)} & {nat} \\\\")
(BUILD / "tab_access.tex").write_text("\n".join(L) + "\n")

# ---- provenance matrix, supertabular body
rows = json.loads((BUILD / "matrix.json").read_text())
def catcode(c):
    return c.replace("a", "a")
L = []
for r in rows:
    gid = esc(r["id"].replace("uci:", "uci")).replace("\\_", "\\_\\allowbreak{}")
    cats = ",".join(c.replace("C", "") for c in r["cats"])
    prot = ",".join(p.replace("P-", "") for p in r["protocols"])
    mark = "\\textbullet" if r["tb"] else ""
    L.append(f"{{\\ttfamily {gid}}} & {cats} & {prot} & {r['cohort']} & {mark} \\\\")
(BUILD / "tab_matrix.tex").write_text("\n".join(L) + "\n")

# ---- fusion table
ft = PF["aiops_v2"]["fusion_test"]
fd = PF["aiops_v2"]["fusion_domain_recall"]
lab = {"data_only": "data only", "logs_only": "logs only", "metrics_traces": "metrics and traces",
       "all_telemetry": "all telemetry", "hybrid": "hybrid"}
# confusion matrices and two structural baselines at test prevalence (incidents, healthy)
INC, OK = 138, 64
L, _cov, _val = [], set(), {}


def _row(name, tp, fp, auprc, tpfmt="d"):
    fn = INC - tp
    return (f"{name} & {100 * fp / OK:.1f} & {fp:{tpfmt}}/{OK} & {tp:{tpfmt}}/{INC} & {tp / INC:.3f} & "
            f"{tp / (tp + fp):.3f} & {2 * tp / (2 * tp + fp + fn):.3f} & {auprc} \\\\")


for c in ["data_only", "logs_only", "metrics_traces", "all_telemetry", "hybrid"]:
    r = ft[c]
    tp, fp = round(r["recall"] * INC), round(r["fpr"] * OK)
    assert abs(tp / INC - r["recall"]) < 5e-4 and abs(fp / OK - r["fpr"]) < 5e-4
    assert abs(2 * tp / (tp + fp + INC) - r["f1"]) < 5e-4
    _cov.add(r["coverage"])
    L.append(_row(lab[c], tp, fp, f"{r['auprc']:.3f}"))
assert ft["logs_only"]["coverage"] == 0.9109 and _cov == {1.0, 0.9109}  # all episodes stay in the denominators
L.append("\\lmid")
L.append(_row("always alert", INC, OK, f"{INC / (INC + OK):.3f}"))
_n = round(ft["hybrid"]["recall"] * INC) + round(ft["hybrid"]["fpr"] * OK)
_etp = _n * INC / (INC + OK)
L.append(_row(f"random, {_n} alerts$^*$", _etp, _n - _etp, f"{INC / (INC + OK):.3f}", ".1f"))
(BUILD / "tab_fusion.tex").write_text("\n".join(L) + "\n")

# ---- e2e steps
steps = json.loads((BUILD / "e2e_steps.json").read_text())
short = {
 "1": ("Orchestrated run", "Airflow DAG with a real run, a flaky retry and a permanent failure"),
 "2": ("Ingestion and validation", "DuckDB ELT and Great Expectations, at least five passed expectations"),
 "3": ("Transform and load", "DuckDB, dbt (at least nine nodes), Spark mart, PostgreSQL integrity"),
 "4": ("Controlled faults", "missing dbt, flaky retry, schema drift and stale freshness, detector guard refusal"),
 "5": ("Structured logs", "run and stage events correlated in Loki"),
 "6": ("Distributed traces", "parent and child spans, error status across pipeline, Spark and detector"),
 "7": ("Metrics", "runs, durations, failures, dbt, expectations, drift, freshness, Spark, Airflow"),
 "8": ("Alerting", "failed-run alert fired, webhook payload with runbook and dashboard"),
 "9": ("Cross-signal navigation", "Loki to Tempo to MLflow chain, live panels, browser renders"),
 "10": ("Recovery and idempotency", "retry recovery, collector outage and restart, atomic loads"),
 "11": ("Offline archive", "telemetry digest and schema verified, offline readback"),
}
L = []
for k in sorted(steps, key=lambda s: int(s.split("_")[0])):
    n = k.split("_")[0]
    t, d = short[n]
    L.append(f"{n} & {t} & {d} \\\\")
(BUILD / "tab_live.tex").write_text("\n".join(L) + "\n")
# ---- capacity table: holdout capacity under strict exposure exclusion vs required clusters
import pilot_panel_design as ppd  # noqa: E402
audit = json.load(open(V2 / "corpus_technical_audit.json"))
scen = audit["allocation_strategy"]["exposure_inventory_scenarios"]["balanced"]
ratio = {"16": 1.55, "24": 1.40, "32": 1.33}
L = []
for size in ("16", "24", "32"):
    hold = scen[size]["holdout_floor_met"]
    r1 = ppd.required_sources(0.10, ratio[size], 1, 1.3)
    r3 = ppd.required_sources(0.10, ratio[size], 3, 1.3)
    f1 = "feasible" if r1 <= hold else "infeasible"
    f3 = "feasible" if r3 <= hold else "infeasible"
    L.append(f"{size} & {ratio[size]:.2f} & {hold} & {r1} ({f1}) & {r3} ({f3}) \\\\")
(BUILD / "tab_capacity.tex").write_text("\n".join(L) + "\n")
# ---- registered sizing after the pilot (D-15): required clusters against the usable unexposed reserve
L = []
for de, key in ((1.0, "dReqOne"), (1.3, "dReqReg"), (1.6, "dReqSixteen"), (2.0, "dReqTwo")):
    req = F[key]
    L.append(f"{de:.1f} & {req} & {F['dUsable']} & {req - F['dUsable']} \\\\")
(BUILD / "tab_sizing.tex").write_text("\n".join(L) + "\n")
# ---- study ledger of the exploratory program (counts asserted against the cross-study synthesis in facts.py)
LEDGER = [
    ("Pilot (rule v1, rule-v2 rerun)", "24 clusters, 26 participations", "285 attempts", "215", "68 failed (62 re-run to completion), 2 timed out"),
    ("Per-series scaling", "4 clusters", "36", "36", "0"),
    ("First study", "34 clusters, 10 arms", "1\\,530", "1\\,098", "432 (405 integer dtype)"),
    ("Type amendment", "9 clusters, 5 P-TS arms", "405", "405", "0"),
    ("Structural study", "P-REL 17, P-SEQ 4, P-NEST 2", "296", "268", "16 failed, 12 timed out"),
    ("Repetition, new clusters", "15 clusters, 10 arms", "675", "675", "0"),
    ("Rank fusion (re-ranking)", "34 clusters, 10 arms", "167", "167", "0"),
]
_e4a = json.loads((V2.parent / "exploratory-e4-small-sources-2026-12-06" / "analysis" / "e4_report.json").read_text())
_n = {k: sum(v.get(k, 0) for v in _e4a["attempts"]["by_protocol"].values()) for k in ("completed", "timeout")}
_tot = _e4a["attempts"]["attempted"]
LEDGER.insert(6, ("Small sources (10\\pct{} budget)", f"{_e4a['clusters_with_a_completed_run']} clusters, five protocols",
                  f"{_tot:,}".replace(",", "\\,"), f"{_n['completed']:,}".replace(",", "\\,"),
                  f"{_tot - _n['completed'] - _n['timeout']} failed, {_n['timeout']} timed out"))
(BUILD / "tab_ledger.tex").write_text("\n".join(" & ".join(r) + " \\\\" for r in LEDGER) + "\n")
def _signed(x):
    return ("$-$" if x < 0 else "$+$") + f"{abs(x):.3f}"


def _s2(x):
    return ("$-$" if x < 0 else "$+$") + f"{abs(x):.2f}"


def _pv(x):
    return "$<$0.001" if x < 0.0005 else f"{x:.3f}"


# ---- E4: rule minus ML per arm, small_source profile (exploratory; sign compared with E1+E3 only)
e4 = json.loads((V2.parent / "exploratory-e4-small-sources-2026-12-06" / "analysis" / "e4_report.json").read_text())
L = []
for proto, body in e4["by_protocol"].items():
    for arm, x in body["arms"].items():
        an = x["analysis"]
        if an is None:
            continue
        p = arm.split("|")
        label = f"{proto} {p[1].replace('_', ' ')}"
        label += "" if p[2] == "0.0" else f" {float(p[2]):g}"
        label += "" if proto in ("P-TAB", "P-TS") else f" ({p[3].replace('_', ' ')})"
        ci = an["bootstrap_ci95"]
        sg = e4["sign_agreement_with_e1_e3"].get(arm)
        mark = "" if sg is None else ("same" if sg["same_sign"] else "opposite")
        L.append(f"{esc(label)} & {x['n_clusters']} & {_signed(an['mean'])} & [{_s2(ci[0])}, {_s2(ci[1])}] & "
                 f"{_pv(body['holm']['arms'][arm]['adjusted_p'])} & {mark} \\\\")
(BUILD / "tab_efour.tex").write_text("\n".join(L) + "\n")
# ---- E5: rule minus ML per arm on newly acquired non-UCI tables (exploratory; sign compared with E1 only)
e5 = json.loads((V2.parent / "exploratory-e5-non-uci-2026-12-19" / "analysis" / "extension_report_best_case.json").read_text())
L = []
for arm, x in e5["arms"].items():
    an, rec = x["new"]["analysis"], x["recurrence"]
    p = arm.split("|")
    label = f"P-TAB {p[1].replace('_', ' ')}" + ("" if p[2] == "0.0" else f" {float(p[2]):g}")
    ci = an["bootstrap_ci95"]
    L.append(f"{esc(label)} & {an['n']} & {_signed(an['mean'])} & [{_s2(ci[0])}, {_s2(ci[1])}] & "
             f"{_pv(e5['holm']['new_study']['arms'][arm]['adjusted_p'])} & {'same' if rec['same_sign'] else 'opposite'} \\\\")
(BUILD / "tab_efive.tex").write_text("\n".join(L) + "\n")
# ---- F1: fusion minus the rule member, the ML member and the member chosen without the cluster's labels
f1 = json.loads((V2.parent / "exploratory-fusion-f1-2026-12-05" / "fusion_report.json").read_text())


ARMS = {"P-TAB|registered|0.0|pooled": "P-TAB registered $\\times10$", "P-TAB|scale|3.0|pooled": "P-TAB scale $\\times3$",
        "P-TAB|scale|30.0|pooled": "P-TAB scale $\\times30$", "P-TAB|shift|2.0|pooled": "P-TAB shift 2\\,SD",
        "P-TAB|shift|8.0|pooled": "P-TAB shift 8\\,SD", "P-TS|registered|0.0|series_scaled": "P-TS level shift 6\\,SD"}
STAR, DAGGER = "$^\\ast$", "$^\\dagger$"
L = []
for k, a in f1["arms"].items():
    parts = k.split("|")
    name = ARMS.get(k) or "P-TS " + parts[1].replace("_", " ") + " " + f"{float(parts[2]):g}" + "\\,SD"
    rule = a["co_primary"]["fusion_minus_rule"]["analysis"]
    ml = a["co_primary"]["fusion_minus_ml"]["analysis"]
    loco = a["secondary"]["fusion_minus_leave_one_cluster_out_member"]["analysis"]
    star = STAR if ml["holm_p"] < 0.05 else ""
    dagger = DAGGER if loco["bootstrap_ci95"][1] < 0 else ""
    L.append(f"{name} & {a['participations']} & {_signed(rule['mean'])} & {_signed(ml['mean'])}{star}"
             f" & {_signed(loco['mean'])}{dagger} \\\\")
(BUILD / "tab_fusionf.tex").write_text("\n".join(L) + "\n")
# ---- Holm families of the E3 extension analysis (exploratory): adjusted values side by side
e3h = json.loads((V2.parent / "exploratory-e3-new-clusters-2026-12-05" / "analysis" /
                  "extension_report_e3_2026-12-05.json").read_text())["holm"]


def _holm(ps):
    order = sorted(ps, key=ps.get)
    out, run = {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (len(ps) - i) * ps[k]))
        out[k] = run
    return out


_tab5 = {k: v["p_used"] for k, v in e3h["pooled"]["arms"].items() if k.startswith("P-TAB")}
_tab5adj = _holm(_tab5)
L = []
for k, v in e3h["pooled"]["arms"].items():
    parts = k.split("|")
    name = ARMS.get(k) or "P-TS " + parts[1].replace("_", " ") + " " + f"{float(parts[2]):g}" + "\\,SD"
    ns = e3h["new_study"]["arms"].get(k)
    c1 = f"{_pv(ns['p_used'])} & {_pv(ns['adjusted_p'])}" if ns else "-- & --"
    c2 = _pv(_tab5adj[k]) if k in _tab5adj else "--"
    L.append(f"{name} & {c1} & {c2} & {_pv(v['adjusted_p'])} \\\\")
(BUILD / "tab_holm.tex").write_text("\n".join(L) + "\n")
# ---- design-time cohort of the groups that each study actually used (exploratory use is not the registered allocation)
_aud = json.loads((V2 / "corpus_technical_audit.json").read_text())["groups"]
_CODE = {"unit_pilot_candidate": "P", "strict_confirmatory_holdout": "H", "technical_plumbing_calibration": "T",
         "below_floor_descriptive_or_sensitivity": "F", "outcome_exposed_exploratory": "X"}
_disp = json.loads((V2.parent / "coverage" / "corpus_disposition_2026-12-06.json").read_text())["dispositions"]
_ROWS = [("Pilot", "pilot_evidence"), ("First study", "exploratory_evaluation_e1"), ("Structural", "exploratory_evaluation_e2"),
         ("Repetition", "exploratory_evaluation_e3"), ("Small sources", "exploratory_evaluation_e4"),
         ("Reserve, unexposed", "reserved_holdout"), ("Reserve, outcome-exposed", "reserved_outcome_exposed")]
L = []
_tot = {c: 0 for c in "PHTFX"}
for name, key in _ROWS:
    gs = [g for g, d in _disp.items() if d == key]
    cnt = {c: sum(_CODE[_aud[g]["confirmatory_eligibility"]["allocation_role"]] == c for g in gs) for c in "PHTFX"}
    for c in "PHTFX":
        _tot[c] += cnt[c]
    L.append(f"{name} & {len(gs)} & " + " & ".join(str(cnt[c]) for c in "PHTFX") + " \\\\")
_other = {c: sum(_CODE[a["confirmatory_eligibility"]["allocation_role"]] == c for a in _aud.values()) - _tot[c] for c in "PHTFX"}
L.append("Descriptive or excluded & " + str(sum(_other.values())) + " & " + " & ".join(str(_other[c]) for c in "PHTFX") + " \\\\")
(BUILD / "tab_roleuse.tex").write_text("\n".join(L) + "\n")
(BUILD / "tab_flow.tex").write_text(
    "\n".join(f"{label} & {records} & {units} \\\\" + ("\\lmid" if label.startswith("\\textbf") else "")
              for label, records, units in F["flow"]) + "\n")
# ---- batch: per-dataset gaps behind the second hypothesis, and the short-load contrasts
L = []
for m, label in (("silent_corruption", "silent corruption"), ("distribution_shift", "shift, low severity")):
    for g in F["batch_gaps"][m]:
        L.append(f"{label} & {g['source']} & {g['rule']:.3f} & {g['full']:+.3f} & "
                 + (f"{g['either']:+.3f}" if g["compact"] else "full only") + " \\\\")
(BUILD / "tab_gaps.tex").write_text("\n".join(L) + "\n")
L = []
for r in F["hybrid"]:
    name = {"rules+knn": "rules + kNN", "rules+iforest": "rules + isolation forest", "rules+distance+knn": "rules + distance + kNN"}[r["hybrid"]]
    cell = lambda k: "{:+.0f} [{:+.0f}, {:+.0f}]".format(*[100 * x for x in r[k][:3]]).replace("-", "$-$")
    L.append(f"{name} & {cell('matched_5')} & {cell('recall')} & {cell('false_alert_rate')} \\\\")
(BUILD / "tab_hybrid.tex").write_text("\n".join(L) + "\n")
# ---- ranking reversals and family recall, percentage points
def _iv(v):
    return "{:+.1f} [{:+.1f}, {:+.1f}]".format(*[100 * x for x in v]).replace("-", "$-$")


(BUILD / "tab_reversal.tex").write_text("".join(
    f"{r['label']} & {_iv(r['mean'])} & {_iv(r['max'])} & {_iv(r['rn'])} & {_iv(r['cn'])} & {r['n']} \\\\\n"
    for r in F["reversal"]))
(BUILD / "tab_famrecall.tex").write_text("".join(
    f"{r['label']} & " + " & ".join(f"{100 * r[k]:.1f} ({100 * r[k] - 1:+.1f})".replace("-", "$-$")
                                    for k in ("rules", "classical", "neural")) + " \\\\\n"
    for r in F["family_recall"]))
(BUILD / "tab_tuning.tex").write_text("".join(f"{a} & {b} & {c} & {n} \\\\\n" for a, b, c, n in F["tuning"]))
# ---- sensitivity of the first study's arm means: leave one dataset or one provider out, provider blocks
_e1 = json.loads((V2.parent / "exploratory-e1-2026-12-04/analysis/report_e1_plus_e1b.json").read_text())["arms"]
_names = {"registered": "registered", "scale": "scale $\\times$", "shift": "shift ", "level_shift": "level shift ",
          "spike": "spike "}


def _rng(a, b):
    return f"[{a:+.3f}, {b:+.3f}]".replace("-", "$-$")


_lines = []
for key, arm in _e1.items():
    proto, op, sev = key.split("|")[:3]
    a, d = arm["analysis"], list(arm["differences"].values())
    lodo = [(sum(d) - x) / (len(d) - 1) for x in d]
    label = _names[op] + ("" if op == "registered" else f"{float(sev):g}")
    _lines.append(f"{proto} {label} & {a['n']} & {a['curators']} & {a['mean']:+.3f} & {_rng(min(lodo), max(lodo))} & "
                  f"{_rng(*a['loco_range'])} & {_rng(*a['curator_block_ci95'])} \\\\".replace("& -", "& $-$"))
(BUILD / "tab_sensitivity.tex").write_text("\n".join(_lines) + "\n")
# ---- detection-stage time at all six synthetic sizes (the slope uses every completed size)
_cs = {}
for _p in ("cost_study", "full_registry/cost"):
    _cs.update(json.loads((V2.parent / _p / "cost_study.json").read_text())["summary"])
_SIZES = (1000, 3000, 10000, 30000, 100000, 300000)
_lab = [("Z-score", "zscore"), ("IQR", "iqr"), ("Isolation Forest", "isolation_forest"), ("Autoencoder (MLP)", "autoencoder"),
        ("LSTM autoencoder", "lstm_autoencoder"), ("LOF", "lof"), ("One-Class SVM", "ocsvm"), ("ECOD", "ecod"),
        ("COPOD", "copod"), ("HBOS", "hbos"), ("PCA", "pca"), ("KNN", "knn"), ("VAE", "vae"), ("Deep SVDD", "deep_svdd"),
        ("DIF", "dif"), ("AE1SVM", "ae1svm"), ("LUNAR", "lunar")]
_lines = []
for _n, _k in _lab:
    _m = _cs[_k]
    _cells = []
    for _size in _SIZES:
        _pt = _m["points"].get(str(_size))
        _cells.append(f"{_pt['detect_s_median']:.3g}" if _pt else
                      ("$>300$" if _size == min(s for s in _SIZES if s > _m["largest_measured"]) and _m["failures"].get("TIMEOUT") else "--"))
    _done = sum(str(z) in _m["points"] for z in _SIZES)
    _mem = _m["points"][str(_m["largest_measured"])]["rss_delta_bytes_median"] / 2**20
    _lines.append(f"{_n} & " + " & ".join(_cells) + f" & {_done} & {_m['growth_exponent']:.3f} & {_mem:.0f} \\\\")
(BUILD / "tab_costfull.tex").write_text("\n".join(_lines) + "\n")

# ---- protocol by detector: what was implemented and what was run
_app = json.loads((V2.parent / "dataset_registry_v2/detector_applicability.json").read_text())["matrix"]
_cell = {(r["detector"], r["protocol"]): r for r in _app}
_PROT = ("P-TAB", "P-TS", "P-SEQ", "P-REL", "P-NEST")
_classical = ("isolation_forest", "hbos", "ecod", "copod", "pca", "knn", "lof")
_neural = ("autoencoder", "vae", "deep_svdd", "dif", "ae1svm", "lunar")
_native = ("sequence_constraints", "fk_integrity", "schema_path_rules")


def _mark(det, prot):
    r = _cell.get((det, prot))
    if r is None:
        return ""
    if r["status"] == "scientifically_inappropriate":
        return "$\\times$"
    value = det in ("zscore", "iqr")
    if (prot in ("P-TAB", "P-TS") and (value or det in _classical)) or (
            prot in ("P-SEQ", "P-REL", "P-NEST") and (det in _classical or det in _native)):
        return "E"
    if prot == "P-TAB" and (det in _neural or det == "great_expectations"):
        return "L"
    return "--"


_names = [("Z-score", "zscore"), ("IQR", "iqr"), ("Great Expectations", "great_expectations"),
          ("Isolation Forest", "isolation_forest"), ("HBOS", "hbos"), ("ECOD", "ecod"), ("COPOD", "copod"),
          ("PCA", "pca"), ("KNN", "knn"), ("LOF", "lof"), ("One-Class SVM", "ocsvm"), ("Autoencoder", "autoencoder"),
          ("VAE", "vae"), ("Deep SVDD", "deep_svdd"), ("DIF", "dif"), ("AE1SVM", "ae1svm"), ("LUNAR", "lunar"),
          ("Sequence constraints", "sequence_constraints"), ("Foreign-key integrity", "fk_integrity"),
          ("Schema-path rules", "schema_path_rules")]
assert {d for _, d in _names} == {r["detector"] for r in _app}
_marks = [[_mark(d, p) for p in _PROT] for _, d in _names]
assert sum(m == "E" for row in _marks for m in row) == 42
(BUILD / "tab_coverage.tex").write_text("\n".join(
    f"{n} & " + " & ".join(row) + " \\\\" for (n, _), row in zip(_names, _marks)) + "\n")
# bundle every generated body into one macro file (an \input inside a tabular breaks the row lookahead)
# ---- later studies: batch replay at matched false-alert rates and family selection outside the test table
def _pair(x):
    return f"{x['recall']:.3f} & {x['false_alert_rate']:.3f}"


(BUILD / "tab_matched.tex").write_text("".join(
    f"{r['label']} & {_pair(r['constraint_rules'])} & {_pair(r['isolation_forest'])} & "
    f"{r['difference']['mean']:.3f} [{r['difference']['low']:.3f}, {r['difference']['high']:.3f}] \\\\\n"
    for r in F["matched"]))
(BUILD / "tab_selection.tex").write_text("".join(
    f"{r['label']} & " + " & ".join("--" if r[k] is None else _iv(r[k])
                                   for k in ("registered_rc", "registered_cn", "injected_rc", "injected_cn")) + " \\\\\n"
    for r in F["selection"]))
out = ["% generated by gen/tables.py; do not edit"]
for f in sorted(BUILD.glob("tab_*.tex")):
    name = "tab" + "".join(w.capitalize() for w in f.stem[4:].split("_"))
    out.append("\\newcommand{\\%s}{%%\n%s}" % (name, f.read_text()))
(BUILD / "tables.tex").write_text("\n".join(out))
print("tables ok")

# ---- isolated cost (exploratory): cells measured on all six tables
_cost = json.loads((V2.parent / "isolated-cost-2026-12-24/report.json").read_text())["cells"]
_six = [t for t in _cost if t.startswith("openml_")]
L = []
for _c, _n in (("rule_baseline", "constraint rules"), ("zscore", "z-score"), ("iforest", "isolation forest"),
               ("knn", "nearest neighbours"), ("autoencoder_cap5000", "autoencoder, capped"), ("vae_cap5000", "VAE, capped"),
               ("deep_svdd_cap5000", "Deep SVDD, capped"), ("lunar_cap5000", "LUNAR, capped")):
    _v = [_cost[t][_c] for t in _six]
    _s = [x["end_to_end"]["median"] for x in _v]
    _m = [x["footprint_mib"]["end_to_end_above_baseline"]["median"] for x in _v]
    _one = _cost["openml_47059"][_c]["serving"]["1"]["median_ms"]["median"]
    L.append(f"{_n} & {min(_s):.2f}--{max(_s):.2f} & {min(_m):.0f}--{max(_m):.0f} & {_one:.2f} \\\\")
(BUILD / "tab_cost.tex").write_text("\\newcommand{\\tabIsolatedCost}{%\n" + "\n".join(L) + "}\n")
