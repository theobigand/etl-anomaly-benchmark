"""Injection protocol, generator sensitivity and isolated cost. Each slide names the key it follows."""
import csv
import gzip
import json
from pathlib import Path

import numpy as np

from kit import *
from slides_c import table


def build(deck, d):
    steps = ["Dataset selection", "Unit of evaluation", "Partitions", "Clean reference",
             "Mechanism and seed", "Injection, test only", "Validate the truth", "Fit on train, score",
             "Threshold at the budget", "Recall, false alerts", "Digests and checks", "Scores and result kept"]
    sv = ""
    for row in range(3):
        for col in range(4):
            i = row * 4 + col
            c = col if row != 1 else 3 - col
            x, y = c * 370, 20 + row * 150
            role = "fault" if i in (4, 5, 6) else "fg"
            box = rect(x, y, 320, 90, role, hollow=True) + T(x + 160, y + 40, f"{i + 1}", 22, "tx m", "middle") + T(x + 160, y + 70, steps[i], 24, "tx", "middle")
            if col < 3:
                a, b = (x + 320, x + 370) if row != 1 else (x, x - 50)
                box += arrow(a, y + 45, b, y + 45)
            elif row < 2:
                box += arrow(x + 160, y + 90, x + 160, y + 150)
            sv += G(box, row + 1, "rise", d=col * 70)
    sv += T(0, 510, "Red marks the steps that create the fault and its truth. A failed validation stops the run.", 26, "tx")
    sv += T(0, 552, "Variations: contaminated training rows (robustness study); whole batches replayed in time order.", 24, "tx m")
    deck.add("protocol", "paper", "Method", "Every injected evaluation follows the same twelve steps",
             svg(1440, 580, sv, "Twelve-step injection protocol from dataset selection to stored results", 80, 215), [
                 "This is the order of one evaluation, as the code runs it.",
                 "[step 1] The data and the unit are fixed first, and natural defects are measured so they are not counted as injected ones.",
                 "[step 2] Faults are drawn into the test partition only, repeated to check determinism, and validated independently before any detector is fitted.",
                 "[step 3] The threshold comes from the alert budget, and every run keeps its scores, truth, digest and checks.",
             ], steps=3, layout="step grid")
    after_partition = "design"

    rows = [("Additive shift replaced by a multiplicative factor", d.MS_SCALE),
            ("Column exchange replaced by a reversed ordered pair", d.MS_ORDER),
            ("Placeholder value replaced by a true blank", d.MS_BLANK)]
    sv = T(1240, 40, "Change in mean recall", 28, "tx m", "middle") + line(0, 62, 1440, 62, "fg", sw=2)
    for i, (name, value) in enumerate(rows):
        y = 140 + 110 * i
        sv += G(T(0, y, name, 30) + T(1240, y, f"{value:+.2f}", 52, "t-data", "middle"), i + 1, "rise")
    sv += T(0, 520, f"{d.MS_N} paired contrasts on six tables, two seeds, same sign in {d.MS_SAME}. Exploratory; injected faults.", 24, "tx m")
    sv += T(0, 556, "With faults from a library written by others, the four main contrasts between methods keep their sign.", 24, "tx")
    deck.add("generator", "ink", "Exploratory evidence", "The generator of a fault is part of the result",
             svg(1440, 560, sv, "Change in mean recall when only the fault generator changes", 80, 220), [
                 "The injected positions and their number were held fixed. Only the code that damages the value changed.",
                 "[step 1] A multiplicative factor instead of an additive shift raises recall.",
                 "[step 2] So does a reversed ordered pair instead of a column exchange.",
                 "[step 3] A true blank instead of a placeholder lowers it. One injector per fault type would have led to a different conclusion. The main contrasts between rules and learned detectors did survive a generator written by others, on the same six tables; that is one library, not natural faults. A legal value put in the wrong row escapes almost every method; modelling each column from the others recovers part of it.",
             ], steps=3, layout="numerals")

    cmp_ = d.COST["comparisons"]
    rows = [("Autoencoder against the z-score rule", cmp_["family"]["autoencoder / zscore"]["end_to_end"]["median"]),
            ("LUNAR against the z-score rule", cmp_["family"]["lunar / zscore"]["end_to_end"]["median"]),
            ("Tuned isolation forest against its default", cmp_["tuned_over_default"]["iforest_tuned / iforest"]["end_to_end"]["median"])]
    sv = T(1240, 40, "Times longer, end to end", 28, "tx m", "middle") + line(0, 62, 1440, 62, "fg", sw=2)
    for i, (name, value) in enumerate(rows):
        y = 140 + 110 * i
        sv += G(T(0, y, name, 30) + T(1240, y, f"{value:.0f}x", 52, "t-data", "middle"), i + 1, "rise")
    sv += T(0, 520, f"{d.COST_RUNS} runs, one at a time, one Apple M4 laptop, one thread. Cost only; exploratory.", 24, "tx m")
    deck.add("isolated-cost", "paper", "Exploratory evidence", "Neural detectors cost an order of magnitude more than a rule",
             svg(1440, 560, sv, "Median end-to-end time ratios from the isolated cost study", 80, 220), [
                 "These runs were made one at a time to measure cost, not detection.",
                 "[step 1] The capped autoencoder takes about thirteen times as long as the z-score rule.",
                 "[step 2] LUNAR takes about seventy times as long.",
                 "[step 3] Label-free tuning of isolation forest multiplies its cost and brought no detectable general gain. None of this is a production throughput figure.",
             ], steps=3, layout="numerals")
    ev = Path(__file__).resolve().parents[1] / "verification/evidence"
    load = lambda name: json.loads((ev / name / "report.json").read_text())
    rc, wm = load("pudl_reconciliation_2026-12-27"), load("wikimedia_loss_2026-12-27")
    pudl = load("pudl_detectors_2026-12-27")
    auc = [arm["mean_auc"] for arm in pudl.values()]
    nu, rb, cell = rc["non_utility_property"], rc["rate_base_dropped"], rc["cell_faults"]
    pct = lambda x: f"{100 * x:.0f}%"
    rows = [
        ["Balance-sheet line never loaded", "no row to score",
         f"the form's own totals: all {nu['form_identities']['affected']:,} affected reports"],
        ["Values dropped by a new defect", "no row to score",
         f"previous release, input lines: {100 * rb['line_coverage']['recall']:.1f}%"],
        ["Operator written as owner", "missed by all four",
         f"entity table: {pct(cell['owner_replaced_by_operator']['recall'])} of rows"],
        ["Two balances swapped", "missed by all four",
         f"opening + flows = closing: {pct(cell['swapped_balances']['recall'])}, {100 * cell['swapped_balances']['flagged_share_fixed']:.1f}% flagged even after the fix"],
        ["Generation moved between units", "missed by all four", "conservation cannot see it: totals unchanged"],
    ]
    w = wm["summary"]["seasonal_deficit"]
    deck.add("etl-faults", "paper", "Natural faults", "Real pipeline faults persist and look plausible",
             table(["Fault found in a public pipeline", "Generic detectors", "What found it (check written afterwards)"], rows, "l")
             + '<div class="abs" style="left:80px;top:640px;font-size:24px">'
             + f"Six row-level incidents of one energy pipeline: generic detectors' mean ROC area {min(auc):.3f} to {max(auc):.3f} (0.5 is chance); each passes 0.7 on only one or two, via missing values. The first two rows are lost records, outside the six. Labels are differences between releases.</div>", [
                 "These are processing faults that one open pipeline fixed, rebuilt from its public releases, not injected ones. Generic detectors, fitted on the faulty table alone, mostly miss the wrong values, and cannot score a row that is not there. Fitting on corrected values, which a detector in use would not have, helps on three of the six. Where an operator was written in place of an owner, the wrong row looks more normal than the right one.",
                 "Five of the six wrong-value faults were already published one release earlier. What found the lost records was a reference from outside the table: the previous release for a new loss, the input tables or the form for an old one. These checks were written after the faults were known, so they are case studies.",
                 f"A second producer documents lost loads. A volume monitor noticed {w['noticed']} of {len(wm['incidents'])} incidents; the monitors tested did not reliably detect losses of 2 to 4% in the totals. At other producers, a check saw a fault while it was partial or broke a bound. It was missed where history or computed fields carried it: on a statistics office's 32 incidents, detectors ranked wrong cells weakly, worst where the previous release already held them, and its accounting identities broke for only two. Unread incidents could not settle it: relations covered too few values. The small lead of learned detectors there came from a feature comparing quarters with their year. An injected study shows the condition: a check sees a complete fault only through something not changed with it. Isolated cases, no ranking.",
             ], layout="table")
    mean = load("staged_reconciliation_2026-12-27")["mean"]
    with (ev / "clustered_revisions_2026-12-27" / "over_pairs.csv").open() as handle:
        replay = {(r["table"], r["method"], r["point"]): r for r in csv.DictReader(handle)
                  if not r["world"] and float(r["tau"]) == 1e-3 and r["fault"] == "missing_random" and float(r["share"]) == 0.01}
    rows = []
    got = mean["corrections:0.05"]["missing_random:0.01"]
    rows.append(["Simulated: corrections in every load", *(pct(got[f"record_reconciliation@{point}"][k])
                 for point in ("zero_tolerance", "calibrated") for k in ("recall", "false_alerts"))])
    for label, table_ in (("Energy generation", "core_eia923__monthly_generation_fuel"),
                          ("Energy boiler fuel", "core_eia923__monthly_boiler_fuel")):
        rows.append([label, *(pct(float(replay[table_, "record", point][k]))
                              for point in ("strict", "all_earlier") for k in ("recall", "far"))])
    with gzip.open(ev / "producer_replication_2026-12-28" / "over_pairs.csv.gz", "rt") as handle:
        others = [r for r in csv.DictReader(handle) if not r["world"] and float(r["tau"]) == 1e-3
                  and r["method"] == "record" and r["fault"] == "missing_random" and float(r["share"]) == 0.01]
    for label, producer in (("Workforce indicators", "LEHD"), ("COVID counties", "JHU"), ("COVID provinces", "DPC")):
        rows.append([label, *(pct(np.mean([float(r[k]) for r in others if (r["producer"], r["point"]) == (producer, point)]))
                              for point in ("strict", "percentile_5") for k in ("recall", "far"))])
    deck.add("reference", "paper", "Injected faults", "How revisions decide where to alert",
             table(["1% of records lost", "Any difference: found", "False alerts", "Calibrated: found", "False alerts"], rows, "l")
             + '<div class="abs" style="left:80px;top:700px;font-size:22px">'
             + "Top: simulated disagreement. Below: published revisions of four producers, replayed.</div>", [
                 "The check compares the output with its own copy of the source. If every load disagrees a little, alerting on any difference alerts on everything, so a calibrated cutoff is needed, and it hides losses smaller than the usual disagreement.",
                 "Real sources do not revise alike. Two publishers revise few loads, so alerting on any difference works. Two revise almost every load: then it alerts on everything, and the calibrated cutoff misses its budget and finds little. On the workforce data, comparing totals by age group still finds the loss, because revisions cancel in totals. The size of a change reveals zeroed values, not moderate ones.",
                 "A log of revised keys lets the check say it cannot tell, but it can never call a fault on a revised record, and one producer's published list covers under a quarter of the changes. All faults here are injected.",
             ], layout="table")
    return {"protocol": after_partition, "generator": "recurrence", "isolated-cost": "cost1", "etl-faults": "hybrid",
            "reference": "etl-faults"}
