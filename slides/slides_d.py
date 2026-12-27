"""Injection protocol, generator sensitivity and isolated cost. Each slide names the key it follows."""
import json
from pathlib import Path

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
         f"form additions: all {nu['form_identities']['affected']} reports"],
        ["Values dropped by a new defect", "no row to score",
         f"previous release, input lines: {100 * rb['line_coverage']['recall']:.1f}%"],
        ["Operator written as owner", "missed by all four",
         f"entity table: {pct(cell['owner_replaced_by_operator']['recall'])} of rows"],
        ["Two balances swapped", "missed by all four",
         f"roll-forward: {pct(cell['swapped_balances']['recall'])}, {100 * cell['swapped_balances']['flagged_share_fixed']:.1f}% flagged when fixed"],
        ["Generation moved between units", "missed by all four", "nothing: totals are unchanged"],
    ]
    w = wm["summary"]["seasonal_deficit"]
    deck.add("etl-faults", "paper", "Natural faults", "Real pipeline faults persist and look plausible",
             table(["Fault found in a public pipeline", "Generic detectors", "What found it"], rows, "l")
             + '<div class="abs" style="left:80px;top:640px;font-size:24px">'
             + f"Generic detectors, mean ROC area over six wrong-value faults: {min(auc):.3f} to {max(auc):.3f} (0.5 is chance).</div>", [
                 "These are processing faults that one open pipeline fixed, rebuilt from its public releases, not injected ones. Generic detectors, fitted on the faulty table alone, mostly miss the wrong values, and cannot score a row that is not there.",
                 "Five of the six wrong-value faults were already published one release earlier. What finds a fault is a reference from outside the table: the previous release for a new loss, the input tables or the form for an old one. These checks were written after the faults were known, so they are case studies.",
                 f"A second producer documents lost loads. A volume monitor noticed {w['noticed']} of {len(wm['incidents'])} incidents; the monitors tested did not reliably detect losses of 2 to 4% in the totals. One producer of cell-level faults supports no ranking of detectors.",
             ], layout="table")
    mean = load("staged_reconciliation_2026-12-27")["mean"]
    rows = []
    for label, condition in (("Exact copy", "exact"), ("Records arrived late (5%)", "late_arrivals:0.05"),
                             ("Amounts corrected later (5%)", "corrections:0.05"),
                             ("Copy incomplete (5%)", "incomplete_copy:0.05"),
                             ("Mapping out of date (5%)", "outdated_mapping:0.05")):
        cells = [mean[condition][f"missing_random:{s}"]["record_reconciliation@calibrated"] for s in ("0.01", "0.05", "0.2")]
        rows.append([label, *(pct(c["recall"]) for c in cells), pct(cells[-1]["false_alerts"])])
    burst = min(e["record_reconciliation@calibrated"]["false_alerts_in_burst"]
                for c, v in mean.items() if c.startswith("burst") for e in v.values())
    volume = mean["any"]["missing_random:0.2"]["volume@calibrated"]
    deck.add("reference", "paper", "Injected faults", "A reconciliation is only as good as its copy of the source",
             table(["Checker's copy", "1% lost", "5% lost", "20% lost", "False alerts"], rows, "l")
             + '<div class="abs" style="left:80px;top:640px;font-size:24px">'
             + f"Records lost, share of faulted loads found. Volume monitor on the output alone, 20% lost: {pct(volume['recall'])}.</div>", [
                 "One pipeline, three transaction tables, faults placed at each stage. The check compares the output with its own copy of the source. With an exact copy it finds everything the pipeline changed, which is true by definition, and nothing that was already wrong upstream.",
                 "With a late, corrected or incomplete copy, a calibrated cutoff keeps false alerts near five percent and hides losses smaller than the usual disagreement.",
                 f"A burst of corrections then alerts on {pct(burst)} of clean loads, and a fault present since the first load is absorbed by the calibration. All faults here are injected.",
             ], layout="table")
    return {"protocol": after_partition, "generator": "recurrence", "isolated-cost": "cost1", "etl-faults": "hybrid",
            "reference": "etl-faults"}
