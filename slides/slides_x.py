"""Exploratory programme slides (pilot, first study, fusion, repetition): group coverage, E1 against E3 recurrence, fusion, cost, limits.

Every number is read from committed evidence through data.py; the figure on the recurrence slide is drawn from
the E3 extension report. All results here are exploratory and cluster-level.
"""
import json
from pathlib import Path

from kit import *

AX0, AX1, VMIN, VMAX = 400, 1380, -0.15, 0.5


RANKING_FOOT = "25 tables from one platform (OpenML), injected ten-fold scale error, 1 percent alert budget, 95 percent cluster-bootstrap intervals. Two value rules against seven classical detectors. Domain rules, which also read the clean table, are in neither family. With two members per family, rules lead under every choice. Exploratory."

def _x(v):
    return AX0 + (v - VMIN) / (VMAX - VMIN) * (AX1 - AX0)


def _arm(arm):
    _, op, sev, _ = arm.split("|")
    if op == "registered":
        return "Registered fault"
    return f"Scale x{float(sev):g}" if op == "scale" else f"Shift {float(sev):g} SD"


def build(deck, d):
    M, P = d.MATRIX, d.PROG
    cnt, clu = dict(M["counts"]), dict(M["clusters_by_disposition"])
    for table in (cnt, clu):  # both reserve dispositions are shown as one unevaluated reserve
        table["reserved_holdout"] += table.pop("reserved_outcome_exposed")
    n_g = M["groups"]

    # ------------------------------------------------------------ coverage: 235 groups by disposition
    order = [("pilot_evidence", "Pilot", "data", "solid", 1), ("exploratory_evaluation_e1", "First study", "ok", "solid", 1),
             ("exploratory_evaluation_e2", "Structural study", "fg", "solid", 1),
             ("exploratory_evaluation_e3", "Repetition, new clusters", "alt", "solid", 1),
             ("exploratory_evaluation_e4", "Small sources", "data", "solid", 1),
             ("reserved_holdout", "Unevaluated reserve", "fault", "solid", 2),
             ("attempted_without_result", "Attempted, no result", "fault", "hollow", 3),
             ("excluded_with_evidence", "Excluded, below every floor", "fg", "hollow", 3),
             ("descriptive_profile_only", "Profile only, reason recorded", "fg", "hollow", 3)]
    sv, x = "", 0
    sv += G(T(0, 70, f"{d.EVALUATED} of {n_g}", 110, "t-data") + T(690, 52, "groups evaluated exploratorily", 34) +
            T(690, 92, "pilot and four unit-level studies; cluster-level inference", 26, "tx m"), 1, "rise")
    narrow = 0
    for number, (key, lab, role, kind, st) in enumerate(order, 1):
        w = 1440 * cnt[key] / n_g
        label_y = 142
        if w < 40:  # stagger the numbers of narrow segments so neighbours do not collide
            label_y, narrow = (142, 120)[narrow % 2], narrow + 1
        sv += G(rect(x, 150, w - 3, 70, role, hollow=(kind == "hollow"), dash=(kind == "hollow"), sw=3) +
                T(x + w / 2, label_y, str(number), 22, "tx m", "middle"), st, "gx")
        x += w
    for i, (key, lab, role, kind, st) in enumerate(order):
        col, row = divmod(i, 5)
        lx, ly = col * 720, 266 + row * 50
        sv += G(shape("s", lx + 16, ly - 8, 14, role, hollow=(kind == "hollow")) + T(lx + 48, ly, f'{i + 1}  {lab}', 26) +
                T(lx + 560, ly, f"{cnt[key]}", 28, "t-data", "end") + T(lx + 690, ly, f"{clu[key]} cl.", 22, "tx m", "end"), st, "rise")
    sv += G(T(0, 540, f"{cnt['reserved_holdout']} groups in {P['reserved_cap']} clusters stay unevaluated; {P['usable_cap']} clusters are usable for confirmation, which needs {P['required']} clusters.", 26, "tx"), 2, "rise")
    sv += G(T(0, 578, "Counts are groups and clusters from the coverage matrix; each group has exactly one disposition.", 22, "tx m"), 3, "rise")
    body = svg(1440, 600, sv, f"{d.EVALUATED} of {n_g} groups evaluated exploratorily, {cnt['reserved_holdout']} reserved", 80, 236)
    deck.add("program", "ink", "Exploratory evidence", f"Exploratory studies cover {d.EVALUATED} of {n_g} groups", body, [
        f"An exploratory programme has run on part of the corpus. {d.EVALUATED} of the {n_g} groups were evaluated, with the cluster as the unit of inference.",
        f"[step 1] A pilot, a first multi-mechanism study, a structural study (descriptive for two protocols), a repetition and a small-source study. The repetition ran the first design on clusters made eligible later; it checks recurrence and is not a test. The small-source study gave the groups below the registered size floors an exploratory pathway under a separate small-source profile, never pooled with the registered studies.",
        f"[step 2] {cnt['reserved_holdout']} groups in {P['reserved_cap']} clusters are unevaluated, but nine clusters are outcome-exposed and excluded from confirmation, so {P['usable_cap']} are usable. The sizing asks for {P['required']} clusters, so that capacity is not met.",
        "[step 3] The rest is reserved, excluded with a recorded reason (load failure, below even the small-source floor, no fault could be injected) or represented by a larger group of its cluster. Everything on this slide is exploratory.",
    ], steps=3, layout="stacked bar")

    # ------------------------------------------------------------ recurrence: rule minus ML, E1 against E3
    sv = ""
    for v in (-0.1, 0.0, 0.1, 0.2, 0.3, 0.4, 0.5):
        sv += T(_x(v), 500, f"{v:+.1f}" if v else "0", 22, "tx m", "middle") + line(_x(v), 20, _x(v), 470, "mut", sw=1)
    sv += line(_x(0), 10, _x(0), 475, "fg", dash=True, sw=3)
    sv += T(AX0, 540, "Rule minus ML recall at the 1 percent alert budget; cluster mean and 95 percent bootstrap interval", 22, "tx m")
    for i, (arm, body_) in enumerate(d.TAB_ARMS):
        y = 60 + i * 88
        sv += T(0, y + 6, _arm(arm), 28)
        for off, key, kind, role, st in ((-16, "old", "c", "data", 1), (18, "new", "s", "alt", 2)):
            a = body_[key]["analysis"]
            lo, hi = a["bootstrap_ci95"]
            sv += G(line(_x(lo), y + off, _x(hi), y + off, role, sw=5) + shape(kind, _x(a["mean"]), y + off, 11, role), st, "rise", d=i * 60)
    sv += G(shape("c", 990, 0, 10, "data") + T(1014, 8, "First", 24) + shape("s", 1100, 0, 10, "alt") + T(1124, 8, "Repetition, one curator", 24), 2, "fade")
    exc = [a for a, b in d.TAB_ARMS if not b["recurrence"]["same_sign"]]
    sv += G(T(0, 590, f"Same sign in {len(d.TAB_ARMS) - len(exc)} of {len(d.TAB_ARMS)} arms; the exception, {_arm(exc[0])}, has a first-study mean near zero.", 24, "tx"), 3, "rise")
    body = svg(1440, 620, sv, "Rule minus ML recall per tabular arm, first study against repetition, with bootstrap intervals", 80, 215)
    deck.add("recurrence", "paper", "Exploratory evidence", "The rule-minus-ML contrast is not one number, and it recurs", body, [
        "This is the clearest figure of the exploratory programme. Each row is a fault arm on tabular data; the dot is the mean over source clusters of the average recall of the value rules minus the average recall of the classical learned detectors, at a one percent alert budget. These are family averages: judging each family by its best member can change the sign.",
        "[step 1] The first study: large multiplicative faults favour the rule detectors, small shifts favour machine learning. The sign depends on the fault mechanism, so there is no universal ranking.",
        "[step 2] The repetition reruns the design on new clusters, all from one curator. The intervals are unadjusted bootstrap intervals.",
        f"[step 3] The sign matches in {len(d.TAB_ARMS) - len(exc)} of {len(d.TAB_ARMS)} arms. After Holm correction over the five arms only the registered fault and scale times thirty are distinguishable from zero. Exploratory; an interval that contains zero is not equivalence.",
        "Reference for questions, not spoken:",
        f"Later check on other sources (exploratory): the same arms and detectors, unchanged, on {d.E5_PANEL} newly acquired tables from another repository (OpenML) give the same sign in {d.E5_SAME} of {d.E5_ARMS} arms; every difference from the first panel has an interval that includes zero, so no replication is claimed. The {d.E5_RESERVED} protected-reserve tables were not opened.",
        f"Neural detectors on the same tables (exploratory, library defaults): six neural detectors were added to the {d.E5_PANEL} tables before any neural result existed. Three runs timed out (one detector, one table) and stay counted as failures, and that table is left out of the contrasts it is incomplete for ({d.E6_TIMEOUTS} timeouts). The variability ratio of the neural contrasts to the rule-minus-classical contrast is {d.E6_K:.2f} with an upper limit of {d.E6_KUP:.2f}, above the registered threshold of 1.5, so the single rule-versus-classical contrast stays the planning basis of any confirmatory design and the neural contrasts are secondary ({d.E6_PASSING} of five arms would have passed the rule).",
        f"Tuned detectors on the same tables (exploratory): four classical detectors at library defaults, with eight label-free configurations and with the full grid, three predefined random seeds. On the registered arm tuning changes mean recall by {d.E7_TUNED:+.3f} and the full grid by a further {d.E7_EXT:+.3f}; only isolation forest gains clearly ({d.E7_IFOREST:+.3f}). Thirty-five local-outlier-factor runs on two large tables timed out and count as failures. Tuning costs several times the run time and leaves the planning contrast unchanged.",
        f"Cap, tuned neural detectors and factorial pilot (exploratory, three studies registered before their runs): on the eight largest exposed tables a cap of 5,000 training rows changes the classical detectors' mean recall by {d.E8_CLASS_FIVE:+.3f}; the detector explains {d.E8_DET_SHARE:.0f} percent of the variance and the cap {d.E8_CAP_SHARE:.1f} percent. Label-free tuning of four neural detectors changes mean recall by {d.E9_TUNED:+.3f} on the registered arm and {d.E9_SHIFT:+.3f} on the small-shift arm, without showing the best achievable neural performance. In the factorial pilot classical minus neural is {d.E10_CN_EQ:+.3f} at equal resources and {d.E10_CN_BEST:+.3f} at best achievable, and {d.E10_CHANGES} pairs of families change reading between the two. Rules are train-derived in this pilot; the domain-informed comparison is the next note and human cost is not measured.",
        f"Rules versus models with domain knowledge (exploratory, injected faults on six real tables, registered before the runs): at equal resources (5,000 training rows, defaults) mean recall at the 1% budget is {d.CMP_GENERIC:.2f} for generic rules, {d.CMP_NUMERIC:.2f} and {d.CMP_ENCODED:.2f} for numeric-only and encoded learned detectors, and {d.CMP_ORACLE:.2f} for domain-oracle rules. The oracle reads its constraints from the complete clean table, so its contrast with generic rules ({d.CMP_DOM:+.2f}) is an information-advantaged upper bound, not a fair comparison, and the human cost of writing such rules is not measured. A later registered study read the same constraints from training rows only: recall {d.KS_TRAIN:.2f} against {d.KS_FULL:.2f}, so the lead does not come mainly from reading test rows, but from 100 rows it falls to {d.KS_HUNDRED:.2f}. The encoded representation changes mean recall by {d.CMP_REP:+.2f} net: it lets learned detectors see text faults at all and slightly lowers recall on numeric faults. Tuning inside bounded spaces keeps the ordering.",
        f"A check of stored runs found {d.PCA_NOISE['noise']} of {d.PCA_NOISE['runs']} principal-component runs that returned rounding noise; the two studies behind this figure hold none of them.",
        f"Cost and reliability (exploratory): {d.COST_RUNS} isolated cost runs, one process at a time under a registered quiet-machine protocol on a machine with ambient load, so {d.COST_UNSTABLE} runs were flagged by the calibration probe and ratios are more reliable than seconds. Deep SVDD reruns were never bit-identical ({d.NR_DSVDD_ID} of {d.NR_DSVDD_N} pairs) and all were identical once the Python and numpy generators were also seeded ({d.NR_SEEDED_ID} of {d.NR_SEEDED_N}), so the cause is unseeded generators, not threads; its rankings and recall were stable between reruns. Not a statement about real ETL faults.",
        f"Sensitivity to the fault-generation mechanism (exploratory, injected faults on six real tables, registered before the runs): {d.MS_N} paired contrasts that change only how the fault is generated. A multiplicative factor instead of an additive shift changes mean recall by {d.MS_SCALE:+.2f}, an ordered-pair reversal instead of a column exchange by {d.MS_ORDER:+.2f}, a true blank instead of a placeholder by {d.MS_BLANK:+.2f}; the sign agrees under a replicate seed in {d.MS_SAME} of {d.MS_N} contrasts. Injected faults only: prevalence, training contamination and label definition were not varied, and nothing here speaks to natural anomalies or incidents.",
        f"Robustness extension and annotated telemetry (exploratory): {d.RX_RUNS} injected-fault runs varied severity, prevalence and training contamination one at a time; contamination with the same fault removes much of the detection, and which family suffers depends on the mechanism. On IBM Cloud Console telemetry ({d.IBM_ARMS} arms, one system, operations data rather than ETL data) average precision is at most {d.IBM_AP:.3f} against a positive share of {d.IBM_SHARE:.3f}: the producer's marked windows are barely separable with these features, and no detector ranking is claimed.",
        f"Event windows on real logs (exploratory): the proposed event-window unit was calibrated on {d.EW_LOGS} real event logs with injected faults. At 1,000 events the nearest-neighbour detector's median clean false-alert rate is {d.EW_KNN_TIME:.3f} in time order against {d.EW_KNN_RANDOM:.3f} when the windows are shuffled, so the excess belongs to the order of the windows (drift). The unit stays proposed; nothing is said about real faults.",
        f"Post hoc robustness note (exploratory): for the registered arm the mean contrast is {d.X1_E13['mean']:.3f} over {d.X1_E13['n_clusters']} clusters in the first study and its repetition and {d.X1_E4['mean']:.3f} over {d.X1_E4['n_clusters']} in the small-source study, and the sign survives removing any cluster, curator or domain. No label-free descriptor survives Holm correction, so no moderator is claimed. Curators are concentrated: {d.X1_E13['diversity']['effective_curators']:.1f} effective curators in the first two and {d.X1_E4['diversity']['effective_curators']:.1f} in the small-source study, so the intervals understate uncertainty about new sources.",
    ], steps=3, layout="dot plot")

    # ------------------------------------------------------------ the central family-ranking result
    fam = json.loads((Path(__file__).resolve().parents[1] / "verification/evidence/family_selection_2026-12-26/report.json").read_text())["registered"]
    est = {r["scheme"]: r for r in fam if r.get("contrast") == "rules - classical"}
    # the two headline figures and intervals are the ones the manuscript quotes
    head = json.loads((d._E5 / "analysis/campaign_report_best_case.json").read_text())["arms"]["P-TAB|registered|0.0|pooled"]["analysis"]
    best = d._E6C["registered:0.0"]["means"]["a"]
    for key, (mean, low, high) in (("average", (head["mean"], *head["bootstrap_ci95"])), ("retrospective_best", best)):
        assert abs(est[key]["mean"] - mean) < 1e-9
        est[key] = dict(est[key], low=low, high=high)
    px = lambda v: 560 + (v + 0.10) / 0.40 * 700
    sv = ""
    for v in (-0.1, 0.0, 0.1, 0.2, 0.3):
        sv += T(px(v), 420, f"{100 * v:+.0f}" if v else "0", 22, "tx m", "middle") + line(px(v), 10, px(v), 385, "mut", sw=1)
    sv += line(px(0), 0, px(0), 390, "fg", dash=True, sw=3)
    for i, (key, name, sub_) in enumerate((("average", "Family averages", "every member counts equally"),
                                           ("nested", "Member chosen on other tables", "what a deployment could do"),
                                           ("retrospective_best", "Best member, chosen afterwards", "reads the test table; diagnostic only"))):
        r, y = est[key], 60 + i * 130
        sv += G(T(0, y - 4, name, 30, w=700) + T(0, y + 30, sub_, 22, "tx m") +
                line(px(r["low"]), y, px(r["high"]), y, "data", sw=6) + shape("c", px(r["mean"]), y, 13, "data") +
                T(1440, y + 2, f"{100 * r['mean']:+.1f}", 46, "t-data", "end") +
                T(1440, y + 34, f"{100 * r['low']:+.1f} to {100 * r['high']:+.1f}", 22, "tx m", "end"), i + 1, "rise")
    sv += T(px(0.1), 460, "Rules minus classical recall, percentage points; right of zero favours rules", 22, "tx m", "middle")
    sv += G(TW(0, 530, RANKING_FOOT, 24, 112, "tx m"), 3, "rise")
    body = svg(1440, 610, sv, "Rules minus classical recall under three ways of choosing the member that stands for a family", 80, 215)
    deck.add("ranking", "paper", "Central result", "Which family leads depends on how its member is chosen", body, [
        f"This is the central result, on one set of 25 tables and the same stored runs.",
        f"[step 1] Averaging every member, rules lead classical detectors by {100 * est['average']['mean']:.1f} points, interval {100 * est['average']['low']:.1f} to {100 * est['average']['high']:.1f}.",
        f"[step 2] Choosing each family's member on the other tables, the difference is {100 * est['nested']['mean']:+.1f} points, interval {100 * est['nested']['low']:+.1f} to {100 * est['nested']['high']:+.1f}. No lead is found. This is not evidence that the two families are equal.",
        f"[step 3] Taking the best member after seeing the test results gives {100 * est['retrospective_best']['mean']:+.1f}. That reading is optimistic and no deployment can use it. The reversal is partly a matter of family size: seven candidates against two. With two members each, the choice on other tables gives {100 * est['nested_of_two']['mean']:+.1f}.",
    ], steps=3, layout="dot plot", small=True)

    # ------------------------------------------------------------ fusion
    cells = [(f"{P['fusion_arms']} of {P['fusion_arms']}", "arms where rank fusion is below the member picked without the evaluated cluster's labels", "fault"),
             (f"{P['fusion_excl_zero']} of {P['fusion_arms']}", "of those, the interval excludes zero", "data"),
             (f"{P['holm_survive']} of {P['holm_total']}", "planned fusion contrasts survive Holm correction (exploratory)", "alt"),
             (P["neither_range"].replace(" to ", " to "), "share of injected tabular units that neither family detects", "ok")]
    sv = ""
    for i, (big, txt, role) in enumerate(cells):
        cx = (i % 2) * 720
        cy = (i // 2) * 250
        sv += G(T(cx, cy + 120, big, 96, f"t-{role}") + TW(cx, cy + 170, txt, 26, 40, "tx"), i + 1, "rise")
    sv += G(T(0, 560, "Fusion removes most of the loss against the weaker family and gives up most of the gain of the stronger one.", 26, "tx"), 4, "rise")
    body = svg(1440, 620, sv, "Rank fusion results: below the label-free member in 10 of 10 arms", 80, 230)
    deck.add("fusion1", "blue", "Exploratory evidence", "Rule and ML detectors miss different units, and plain rank fusion does not recover the difference", body, [
        "Rule and machine-learning detectors miss different faults, so combining them looks attractive. The fusion study tested the simplest combination: reciprocal-rank fusion at the same alert budget.",
        f"[step 1] In all {P['fusion_arms']} arms fusion is below the member chosen without the labels of the evaluated cluster.",
        f"[step 2] In {P['fusion_excl_zero']} of them the interval excludes zero.",
        f"[step 3] Only {P['holm_survive']} of {P['holm_total']} co-primary contrasts survive Holm correction.",
        f"[step 4] 'Neither detects' is the largest share of injected units in most arms, from {P['neither_range']} for tabular faults. Later pipelines and separate alert channels were tested afterwards and showed no gain at equal false alerts, or were not compared there. The repetition shows the same pattern: fusion beats the ML member where rules dominate and stays below the best member everywhere.",
    ], steps=4, layout="numerals")

    # ------------------------------------------------------------ cost
    sv = (T(0, 110, f"{P['typical_s']} s", 100, "t-data") + T(0, 156, "median time of a typical run, MacBook Air M4, 16 GB", 26, "tx m") +
          T(720, 110, f"{P['nest_median_s']} s", 100, "t-fault") + T(720, 156, "median of nested pooled runs, the cost outlier", 26, "tx m"))
    sv += G(T(720, 300, f"{P['nest_peak_gb']} GB", 100, "t-fault") + T(720, 346, "peak memory; every timeout is in kNN or LOF", 26, "tx m"), 2, "rise")
    sv += G(TW(0, 250, "Runs are cheap for classical detectors on tables and time series. Cost grows with the units scored, not with the number of detectors.", 28, 46), 1, "rise")
    sv += G(T(0, 450, "Time and memory are single-machine measurements from a replay of the registered studies.", 24, "tx m"), 2, "rise")
    body = svg(1440, 480, sv, "Median run time and peak memory", 80, 260)
    deck.add("cost1", "paper", "Exploratory evidence", "Typical runs are cheap; nested pooled tables are the cost outlier", body, [
        "Cost is the cost question. These figures come from a replay of the first three registered studies, because the raw run directories of the original execution were lost.",
        f"[step 1] A typical run takes between {P['typical_s']} seconds on a MacBook Air.",
        f"[step 2] Nested pooled tables are the outlier, with a median of {P['nest_median_s']} seconds and {P['nest_peak_gb']} gigabytes at peak, and all timeouts in the neighbour methods kNN and LOF. One machine only; this is not a statement about cloud scale.",
    ], steps=2, layout="numerals")

    # ------------------------------------------------------------ annotated telemetry: three datasets in time order
    R = json.loads((Path(__file__).resolve().parents[1] / "verification/evidence/natural-temporal-2026-12-23/report.json").read_text())
    auc = {(r["dataset"], r["detector"], r["representation"]): r["ranking"]["auroc"]["mean"]
           for r in R["single_series"] if r["split"] == "primary" and r["ranking"]}
    auc |= {("predist", r["detector"], r["representation"]): r["auroc"]["mean"] for r in R["predist"] if r["kind"] == "fault"}
    cols = [("ibm", "Cloud telemetry"), ("metropt3", "Metro compressor"), ("predist", "District heating")]
    sv = "".join(T(520 + 320 * i, 40, name, 28, "tx m", "middle") for i, (_, name) in enumerate(cols))
    sv += line(0, 62, 1440, 62, "fg", sw=2)
    rows = [("autoencoder", "Autoencoder"), ("knn", "Nearest neighbours"), ("iqr", "Interquartile range")]
    for j, (det, name) in enumerate(rows):
        y = 140 + 120 * j
        row = T(0, y, name, 30)
        for i, (key, _) in enumerate(cols):
            row += T(520 + 320 * i, y, f"{auc[key, det, 'raw']:.2f} to {auc[key, det, 'temporal']:.2f}", 34, "t-data", "middle")
        sv += G(row, 1, "rise", d=j * 80)
    far = max(r["false_alert_rate"] for r in R["streaming"])
    sv += G(T(0, 520, f"A threshold set on past rows aims at 0.01 false alerts; the worst observed share is {far:.2f}.", 30), 2, "rise")
    sv += T(0, 590, "ROC area, raw signals to signals with lags and rolling statistics. Never pooled; none is ETL data.", 24, "tx m")
    body = svg(1440, 620, sv, "ROC area of three detectors on three annotated datasets, raw and temporal representation", 80, 215)
    deck.add("natural", "paper", "Exploratory evidence", "On annotated telemetry the dataset decides more than the detector", body, [
        "A second registered study ran the same detectors in time order on three annotated datasets from different producers: cloud service telemetry, a metro air compressor and district heating substations. Each cell shows the ROC area with raw signals and then with lags and rolling statistics added.",
        "[step 1] The temporal representation helps the substations and hurts the compressor. Adopting it from a single dataset would have been wrong for another.",
        "[step 2] Thresholds calibrated on a past block do not keep their false-alert rate. The cloud telemetry intervals include chance, the compressor has only three failures in its evaluation block, and these are operations data, not data-quality faults. Judged as events, onsets or states, the same alerts score very differently; a different detector order at equal false alerts is not shown.",
    ], steps=2, layout="table")

    # ------------------------------------------------------------ recalibration
    sv = T(570, 40, "Fixed threshold", 28, "tx m", "middle") + T(1050, 40, "Recalibrated from past rows", 28, "tx m", "middle") + line(0, 62, 1440, 62, "fg", sw=2)
    lines_ = [("Cloud telemetry, false alerts", f"{d.CAL['ibm']['fixed_far']:.3f}", d.CAL["ibm"]["far"], ".3f"),
              ("Cloud telemetry, recall", f"{d.CAL['ibm']['fixed_recall']:.2f}", d.CAL["ibm"]["recall"], ".2f"),
              ("Metro compressor, false alerts", f"{d.CAL['metropt3']['fixed_far']:.3f}", d.CAL["metropt3"]["far"], ".3f"),
              ("Metro compressor, recall", f"{d.CAL['metropt3']['fixed_recall']:.2f}", d.CAL["metropt3"]["recall"], ".2f")]
    for i, (name, fixed, (lo, hi), fmt) in enumerate(lines_):
        y = 130 + 92 * i
        sv += G(T(0, y, name, 28) + T(570, y, fixed, 34, "t-data", "middle") + T(1050, y, f"{lo:{fmt}} to {hi:{fmt}}", 34, "t-data", "middle"), i // 2 + 1, "rise", d=(i % 2) * 70)
    sv += T(0, 540, "Target false-alert share 0.01. Stored scores, no refit; exploratory; none is ETL data.", 24, "tx m")
    body = svg(1440, 580, sv, "False alerts and recall with a fixed and a recalibrated threshold on two annotated datasets", 80, 215)
    deck.add("recalibration", "paper", "Exploratory evidence", "Recalibration lowers false alerts, and on one dataset the recall with them", body, [
        "The stored scores were recalibrated with rules that only read earlier rows. No detector was refitted.",
        "[step 1] On the cloud telemetry false alerts drop sharply, and most of the detections go with them: the scores barely separate the marked windows.",
        "[step 2] On the compressor the result is mixed. No rule held the target week after week.",
    ], steps=2, layout="table")

    # ------------------------------------------------------------ calendar splits
    heads = ((700, "Cloud, service signals"), (1000, "Compressor, residual"), (1300, "Heating, residual"))
    sv = "".join(T(x, 40, h, 24, "tx m", "middle") for x, h in heads) + line(0, 62, 1440, 62, "fg", sw=2)
    for i, (name, key) in enumerate((("z-score", "zscore"), ("Interquartile rule", "iqr"), ("Principal components", "pca"),
                                     ("Nearest neighbours", "knn"), ("Isolation forest", "iforest"), ("Linear forecast", "linear_forecast"))):
        y = 112 + 66 * i
        sv += G(T(0, y, name, 26) + "".join(T(x, y, f"{d.TEMPORAL[ds][key]:+.2f}", 32, "t-data", "middle") for (x, _), ds in zip(heads, ("ibm", "metropt3", "predist"))), 1 + i // 3, "rise", d=(i % 3) * 70)
    sv += T(0, 540, "Change in ROC area against raw signals, splits by calendar month or producer. Exploratory; none is ETL data.", 24, "tx m")
    body = svg(1440, 580, sv, "Change in ROC area from two new representations on three annotated datasets", 80, 215)
    deck.add("calendar", "paper", "Exploratory evidence", "Neither new representation improved ranking on calendar splits", body, [
        "The splits were fixed by calendar month, without looking at where the anomalies are, and both improvements were declared before computing.",
        "[step 1] Aggregating the cloud telemetry into service signals does not help.",
        "[step 2] Removing the past seven-day mean usually hurts, most on the compressor. These datasets had visible outcomes before the study.",
    ], steps=2, layout="table")

    # ------------------------------------------------------------ hybrid load pipelines
    heads = ((650, "Average precision"), (920, "Recall at matched 5%"), (1170, "Recall"), (1340, "False alerts"))
    sv = "".join(T(x, 40, h, 24, "tx m", "middle") for x, h in heads) + line(0, 62, 1440, 62, "fg", sw=2)
    for i, (name, key) in enumerate((("Declared rules", "constraint_rules"), ("Nearest neighbours", "knn"),
                                     ("Rules and nearest neighbours", "rules+knn"), ("Rules, distance and neighbours", "rules+distance+knn"))):
        y, row = 140 + 92 * i, d.FOLLOWUP[key]
        sv += G(T(0, y, name, 28) + "".join(T(x, y, f"{row[m]:.2f}", 34, "t-data", "middle") for (x, _), m in zip(heads, ("ap", "matched_5", "recall", "false_alert_rate"))), i // 2 + 1, "rise", d=(i % 2) * 70)
    sv += T(0, 540, f"Injected faults, 24-row loads, {d.FOLLOWUP_CLUSTERS} exposed source clusters. Matched recall uses the evaluation labels; exploratory.", 24, "tx m")
    body = svg(1440, 580, sv, "Average precision, matched recall, recall and false alerts of rules, a learned detector and two hybrid pipelines", 80, 215)
    deck.add("hybrid", "paper", "Exploratory evidence", "Hybrid pipelines were not better than the rules at equal false alerts", body, [
        "A registered follow-up gave each pipeline the same reference and validation loads and alert budget as each of its parts.",
        "[step 1] The declared rules rank faulty loads far better than the learned detector alone.",
        "[step 2] Hybrids raise more alerts and so find more faulty loads, but at a matched false-alert rate they find fewer. No method held the nominal budget. An earlier pilot's recall gain came from a threshold set too low.",
    ], steps=2, layout="table")

    # ------------------------------------------------------------ what it supports
    rows = [("Supported", "The family contrast depends on fault mechanism and severity, in the first study and its repetition (one curator).", "ok"),
            ("Supported", "Complementarity exists; plain rank fusion at an equal budget does not recover it.", "ok"),
            ("Not supported", "Any universal ranking of detectors, or equivalence where an interval contains zero.", "fault"),
            ("Not supported", f"A confirmatory claim: only {P['usable_cap']} unexposed clusters remain and the sizing asks for {P['required']}.", "fault")]
    sv = ""
    for i, (tag, txt, role) in enumerate(rows):
        y = i * 110
        sv += G(f'<path d="M0 {y}H1440" class="k2 s-mut" style="stroke-width:2"/>' + T(0, y + 62, tag, 28, f"t-{role}") + TW(300, y + 50, txt, 27, 68, "tx", lh=34), i // 2 + 1, "rise", d=(i % 2) * 70)
    sv += G(T(0, 470, "Replay of the pilot and the first runs reproduces the committed analysis quantities exactly; the original raw files are lost.", 22, "tx m"), 3, "rise")
    body = svg(1440, 520, sv, "What the exploratory programme supports and does not support", 80, 250)
    deck.add("program_limits", "ink", "Exploratory evidence", "What the exploratory programme supports, and what it does not", body, [
        "Two things are supported and two are not.",
        "[step 1] Supported, exploratory: the family contrast depends on the fault mechanism and severity, and this recurs on new clusters from one curator. Complementarity exists, and plain rank fusion does not recover it.",
        f"[step 2] Not supported: a universal ranking of detectors, equivalence from an interval that contains zero, and any confirmatory claim. Only {P['usable_cap']} unexposed clusters remain unevaluated, and the sizing asks for {P['required']}.",
        "[step 3] One caveat on provenance: the raw files of the first runs were lost with a work directory and replayed at the registering commits. The replay reproduces the committed analysis quantities exactly, but a byte-level comparison with the originals is not possible.",
    ], steps=3, layout="ruled rows")
