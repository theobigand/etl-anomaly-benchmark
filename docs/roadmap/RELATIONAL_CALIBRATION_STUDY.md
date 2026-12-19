# Calibrating the relational load rule: false-alert control and validation size (2026-12-19)

Tool: `tools/relational_calibration_study.py` (procedures, scenarios and loads fixed in its docstring and committed before the
run). Records: `relational_calibration_2026-12-19.json` and the first pass `relational_calibration_first_pass_2026-12-19.json`.
Seeded synthetic tables only; no real source and no detector. 200 seeds per cell, 100 rows per load, budget 0.05.

## Question

The registered label-free rule alerts when a load's orphan share exceeds the 95th percentile of the clean validation loads,
which at the registered 40 loads means eight loads. Does it keep the clean false-alert rate near 0.05, and what do other
calibrations and larger validation samples change?

## Amendment

The first pass used the two stronger registered severities and recall was 1.00 in nearly every cell, which cannot separate
procedures. The weakest registered severity was added and the full study rerun; no procedure, scenario or load count changed.
The first-pass record is kept.

## Results (clean false-alert rate averaged over the three severities; recall at the weakest severity)

| Natural orphans | Loads | Procedure | Mean false-alert rate | Seeds above 0.10 | Recall, weakest severity |
|---|---|---|---|---|---|
| constant 3% | 40 | registered | 0.135 | 39% | 0.92 |
| constant 3% | 40 | pooled quantile | 0.078 | 22% | 0.90 |
| constant 3% | 40 | conformal | 0.026 | 5% | 0.60 |
| constant 3% | 40 | binomial bound | 0.016 | 1% | 0.60 |
| constant 3% | 200 | registered | 0.050 | 14% | 0.84 |
| constant 3% | 200 | conformal | 0.034 | 4% | 0.78 |
| varying, mean 3% | 40 | registered | 0.135 | 38% | 0.56 |
| varying, mean 3% | 40 | conformal | 0.036 | 8% | 0.15 |
| varying, mean 3% | 200 | registered | 0.063 | 20% | 0.32 |
| varying, mean 3% | 200 | conformal | 0.042 | 7% | 0.22 |
| varying, mean 3% | 200 | binomial bound | 0.113 | 60% | 0.54 |

With no natural orphans every procedure has false-alert rate 0 and recall 1.00 at every load count. At the two stronger
severities recall is at least 0.98 in every cell.

## What it shows

- At the registered 40 loads the rule's false-alert rate is about 2.7 times its budget on average (0.135 against 0.05), and in
  four of ten seeds above 0.10. The cause is the small validation sample: the 95th percentile of eight loads is close to their
  maximum and varies a lot between seeds. Moving to 200 loads brings the mean to the budget (0.050) but not the spread (14% of
  seeds still above 0.10).
- Pooling the reference loads into the calibration (the first 60 percent instead of the 20 percent now used) cuts the excess over
  the budget by about two thirds at 40 loads (0.078) at almost no cost in recall (0.90).
- The conformal threshold controls the false-alert rate at every size (0.026 to 0.042), but needs at least 19 clean loads to
  produce any finite threshold at all, and it buys that control with recall at the weakest severity (0.60 against 0.92 at 40
  loads). Part of the registered rule's recall is the price of its excess false alerts; recall at a matched false-alert rate
  was not computed, so the procedures are not ranked by sensitivity here.
- The parametric binomial bound fails once natural orphan rates vary between loads: its false-alert rate is 0.10 to 0.11 at every
  size, 60 percent of seeds above 0.10 at 200 loads. Real tables will vary, so an assumption of identical loads is not safe.

## What follows (design only)

No change is made to the registered rule by this note. A dated amendment before any relational run could (a) require at least
100 clean loads for calibration and pool the reference loads, and (b) report the false-alert rate on clean loads beside
recall in every relational result, because the budget is not guaranteed at the registered size. The conformal threshold is the
conservative option when a guarantee matters more than sensitivity. Real tables decide the load size: the 29 transit feeds
registered today have at least 188 test units each, so a requirement of 100 loads of a fixed size would exclude
many of them (the loads would have to shrink instead, which this study did not vary).

## Not done

Load sizes other than 100 rows, drifting natural rates, injected loads that share structure, recall at a matched false-alert
rate, and any real table.
