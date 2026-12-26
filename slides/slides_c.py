"""Backup slides: accounting, statistics, full tables. Final states only (no sequences)."""
from kit import *

TBL = """<style>
table.t{border-collapse:collapse;width:100%;font:500 24px var(--text)}
table.t th{font:700 18px var(--head);letter-spacing:.12em;text-transform:uppercase;color:var(--mut);text-align:right;padding:10px 14px;border-bottom:3px solid var(--fg)}
table.t th:first-child,table.t td:first-child{text-align:left}
table.t td{text-align:right;padding:11px 14px;border-bottom:1px solid #b5b8dc;font-variant-numeric:tabular-nums}
table.t.l th,table.t.l td{text-align:left}
table.t.dense td{padding:6px 12px}
table.t tr.tot td{border-top:3px solid var(--fg);border-bottom:none;font-weight:700}
.mono{font-family:var(--mono);font-size:21px}
</style>"""


def table(hdr, rows, cls="", style="top:240px"):
    th = "".join(f"<th>{esc(h)}</th>" for h in hdr)
    tr_ = "".join(("<tr class='tot'>" if r and r[0] == "__tot__" else "<tr>") + "".join(f"<td>{c}</td>" for c in (r[1:] if r and r[0] == "__tot__" else r)) + "</tr>" for r in rows)
    return f'{TBL}<div class="abs" style="left:80px;right:80px;{style}"><table class="t {cls}"><tr>{th}</tr>{tr_}</table></div>'


def build(deck, d):
    R, F = d.R, d.F
    L = d.LEDGER
    g, c = R["groups_acquired"], R["clusters_total"]
    A2 = F["aiops_v2"]
    V = F["verification"]
    bk = lambda key, theme, section, title, body, notes, layout: deck.add(key, theme, section, title, body, notes, layout=layout, backup=True)

    body = ('<div class="abs" style="left:80px;top:140px;font:700 260px/.9 var(--head);letter-spacing:-.04em">B</div>'
            '<div class="abs" style="left:80px;top:500px;width:1400px"><div style="font:700 72px/1.03 var(--head)">Backup: accounting, statistics and full tables</div>'
            '<div class="lead" style="margin-top:24px">Stage definitions, readiness, cohorts, the statistical design, fusion metrics, costs and evidence scope.</div></div>')
    deck.add("b0", "sun", "Backup", None, body, ["Backup material for questions. Nothing here adds a claim beyond the main slides."], layout="section", backup=True, kicker="Backup", status=False)

    # stages
    T_ = L["summary"]["total"]
    stg = L["stages"]
    sv = ""
    for i, st in enumerate(stg):
        y = i * 62
        gv, cv = T_["stages"][st], T_["stage_clusters"][st]
        sv += T(0, y + 36, st.replace("_", " "), 26) + (rect(420, y + 6, 700 * gv / g, 40, "data") if gv else rect(420, y + 6, 700, 40, "fault", hollow=True, dash=True, sw=3)) + \
            T(420 + 700 * max(gv / g, 1) + 16 if False else 420 + 700 * (gv / g if gv else 1) + 16, y + 38, f"{gv}" + ("  none" if not gv else ""), 26, "t-fault" if not gv else "") + T(1300, y + 38, f"{cv} clusters", 22, "tx m")
    sv += T(0, len(stg) * 62 + 30, "A later stage is refused unless the earlier one it needs is recorded. Ingestion and loading are never counted as evaluation.", 22, "tx m")
    bk("b1", "paper", "Backup: accounting", "Seven stages per group, counted from the ledger", svg(1440, 560, sv, "Groups per ledger stage", 80, 240), [
        "Each group moves through seven stages in the ledger: from acquired to evaluated. A group can be technically executable while nothing is scientifically authorised.",
        "Counts come from the utilisation ledger of 2026-11-26, before the exploratory studies of 2026-12-05; the empty bars were empty at that date. Current dispositions are on slide 34."], "bar list")

    # per category
    bc = L["summary"]["by_category"]
    rows = [[f"{k} <span style='color:var(--mut)'>{d.CAT_NAME[k]}</span>", bc[k]["groups"], bc[k]["clusters"], bc[k]["stages"]["executable"], bc[k]["previous_exposure"], bc[k]["natural_labels"]] for k in d.CATS]
    rows.append(["__tot__", f"Participations / groups", f"{R['participations']} / {g}", c, R["groups_executable"], L["summary"]["total"]["previous_exposure"], L["summary"]["total"]["natural_labels"]])
    bk("b2", "paper", "Backup: accounting", "Per-category ledger", table(["Category", "Groups", "Clusters", "Batch path", "Plumbing exposure", "Natural labels"], rows) +
       '<div class="abs mut" style="left:80px;top:770px;width:1400px;font-size:22px">Totals are not column sums: categories overlap through multi-category groups and clusters. Batch path: groups accepted by the temporal-batch dry run, not executed.</div>', [
        "The per-category ledger. Batch-path acceptance is a dry-run outcome. Natural labels count groups whose source publishes fault labels, all equipment faults."], "table")

    # cohorts
    co = R["allocation_cohorts"]
    order = [("strict_confirmatory_holdout", "Strict confirmatory holdout"), ("outcome_exposed_exploratory", "Outcome-exposed, exploratory"), ("below_floor_descriptive_or_sensitivity", "Below floor, descriptive or sensitivity"),
             ("unit_pilot_candidate", "Unit pilot candidate"), ("technical_plumbing_calibration", "Technical plumbing and calibration")]
    rows = [[lab, co[k]["groups"], co[k]["clusters"], co[k]["temporal_batch_overlap_groups"]] for k, lab in order]
    rows.append(["__tot__", "Corpus", g, c, sum(co[k]["temporal_batch_overlap_groups"] for k, _ in order)])
    bk("b3", "paper", "Backup: accounting", "Five disjoint cohorts (design-time allocation)", table(["Cohort", "Groups", "Clusters", "Overlap with temporal batch"], rows) +
       '<div class="abs mut" style="left:80px;top:700px;font-size:22px;width:1400px">Policy: a balanced unit-level pilot excluding outcome-exposed clusters, a strict unexposed confirmatory holdout, a disjoint plumbing panel and a separate outcome-exposed cohort.</div>', [
        "The cohort table behind the stacked bar."], "table")

    # statistics
    items = [("Estimand", "Mean over source groups, within a stratum, of the paired difference of a metric between two detector families at a matched alert budget."),
             ("Unit of inference", "The source group, with independence judged at the linked cluster. Rows, windows and batches are repeated measures."),
             ("Sample size", "For one paired two-sided comparison at 5 percent significance and 80 percent power, about 7.85 (sigma / delta)^2 source groups; the design computes it exactly from the non-central t distribution."),
             ("Multiplicity", "The level is divided by the number of comparisons (Bonferroni; Holm is no worse). Uncertainty is reported with every operating point.")]
    sv = ""
    for i, (a, b) in enumerate(items):
        y = i * 150
        sv += f'<path d="M0 {y}H1440" class="k2 s-mut" style="stroke-width:2"/>' + T(0, y + 56, a, 30, "t-data") + TW(380, y + 50, b, 26, 70, "tx", lh=34)
    bk("b4", "paper", "Backup: statistics", "Statistical design in four lines", svg(1440, 620, sv, "Estimand, unit, sample size, multiplicity", 80, 240), [
        "Statistical design, as in the thesis. The sample-size approximation is a planning guide; the exact computation uses the non-central t distribution."], "ruled rows")

    # fusion
    cols = [("auprc", "AUPRC", 3), ("f1", "F1", 3), ("precision", "Precision", 3), ("recall", "Recall", 3), ("coverage", "Coverage", 3), ("detection_latency_s", "Latency s", 2), ("false_alert_burden_per_100", "False / 100", 1)]
    cfg = ["data_only", "logs_only", "metrics_traces", "all_telemetry", "hybrid"]
    rows = [[f"<span class='mono'>{k}</span>"] + [format(A2["fusion_test"][k][kk] + (1e-9 if dd == 3 else 0), f".{dd}f") for kk, _, dd in cols] for k in cfg]
    # trivial policies on the same 138 incidents and 64 healthy episodes, at the hybrid's alert count
    inc, ok = 138, 64
    assert inc + ok == A2["episodes"]["test"]
    h = A2["fusion_test"]["hybrid"]
    n = round(h["recall"] * inc) + round(h["fpr"] * ok)
    tp = n * inc / (inc + ok)
    base = inc / (inc + ok)
    rows.append(["always alert", f"{base:.3f}", f"{2 * inc / (2 * inc + ok):.3f}", f"{base:.3f}", "1.000", "-", "-", "100.0"])
    rows.append([f"random, {n} alerts", f"{base:.3f}", f"{2 * tp / (n + inc):.3f}", f"{base:.3f}", f"{tp / inc:.3f}", "-", "-", f"{100 * (n - tp) / ok:.1f}"])
    mm = A2["missing_modality"]
    bk("b5", "paper", "Backup: AIOps", "Fusion configurations on the synthetic test split", table(["Configuration"] + [x[1] for x in cols], rows) +
       f'<div class="abs mut" style="left:80px;top:760px;font-size:22px;width:1400px">Corpus {A2["corpus_version"]}, {A2["episodes"]["test"]} test episodes, exploratory synthetic. Missing-modality check: recall {mm["missing_recall"]:.2f} on {mm["missing_modality_test_count"]} episodes, {mm["complete_recall"]:.2f} on {mm["complete_modalities_test_count"]} complete episodes.</div>', [
        "All fusion metrics on the synthetic test split. The missing-modality check removes one modality from some episodes and still reaches the same recall on this corpus; it is not a field claim."], "table")

    # costs
    O = F["observability"]
    B = d.BENCH
    sv = (T(0, 100, f"{O['duckdb_100k_s']:.2f} s", 100, "t-data") + T(0, 146, "DuckDB, 100,000 rows", 26, "tx m") +
          T(480, 100, f"{O['spark_100k_s']:.2f} s", 100, "t-alt") + T(480, 146, "Spark, 100,000 rows", 26, "tx m") +
          T(960, 100, f"{O['telemetry_overhead_1k_pct']:.1f} %", 100, "t-fault") + T(960, 146, "telemetry wall overhead, 1,000 rows", 26, "tx m") +
          T(0, 260, f"Measured on one machine: {B['hardware']['machine']}, {B['hardware']['cpu_count']} cores, {B['hardware']['memory_bytes']//2**30} GB, repeated {B['repeats']} times. Wall time of the whole ELT run, not of the detector stage.", 24, "tx"))
    bk("b6", "paper", "Backup: costs", "Platform costs measured on one laptop", svg(1440, 420, sv, "ELT wall times and telemetry overhead", 80, 260), [
        "Costs of the data-engineering layer, from the backend benchmark. They are single-machine measurements and say nothing about cloud-scale behaviour."], "numerals")

    # evidence scope
    ev = [("Corpus registry and ledger", "metadata and adapter dry run", f"{g} groups", "Counts and readiness, not detection"),
          ("Detector applicability matrix", "design, synthetic fixtures", f"{R['detector_cells_total']} cells", "Technical feasibility only"),
          ("Observability run", "synthetic end to end", f"{O['e2e_steps_verified']} steps, one fixture", "The platform observes faults"),
          ("AIOps corpus v2", "synthetic, exploratory", f"{A2['episodes_total']} episodes", "Machinery, not field performance"),
          ("Earlier pool studies", "archived, historical", f"{d.OLD['labelled']} labelled problems, {d.OLD['detectors']} detectors", "Answers to the research questions on that pool"),
          ("Verification", "code assurance", f"{V['mutation_total']} mutants", "Code behaviour, not validity"),
          ("Unit executor", "software validation, synthetic", "seeded fixtures", "The lifecycle runs; no scientific result"),
          ("Exploratory program", "scientific execution, exploratory", f"{d.EVALUATED} groups, cluster level", "Fault-dependent contrasts; no ranking"),
          ("Confirmatory run", "sealed, not started", f"0 of {d.PROG['reserved_cap']} clusters", "Nothing yet")]
    bk("b7", "paper", "Backup: evidence scope", "What each piece of evidence can support", table(["Evidence", "Level", "Scope", "Supports"], [[a, b, c_, d_] for a, b, c_, d_ in ev], "l dense", "top:215px;font-size:20px"), [
        "Every row names its level and what it can support. The last row is empty on purpose."], "table")
