# What the hidden annual-quarter relation contributed (#565, 2026-12-29)

Plan `docs/roadmap/ONS_ABLATION_PLAN_2026-12-29.md`, written after the results of #560 and #563 and committed before
these runs. Tool `tools/ons_ablation_study.py`; output `verification/evidence/ons_ablation_2026-12-29/report.json`.
Exploratory, on incidents already read. The arm with the registered features reproduces the earlier figures (0.571 and
0.605).

## AUC from the publication alone, 32 incidents

| Features | Rules | Classical | Classical minus rules [95%] |
|---|---:|---:|---|
| semantic-free | 0.555 | 0.565 | +0.010 [-0.014, +0.031] (post hoc) |
| with the annual-quarter gap (as registered in #560) | 0.571 | 0.605 | +0.034 [+0.005, +0.062] |
| semantic-free plus five relation residuals | 0.572 | 0.584 | |
| all | 0.579 | 0.603 | |

| Planned contrast, classical | AUC [95%] | Higher / lower |
|---|---|---|
| quarter gap against semantic-free | +0.041 [+0.001, +0.091] | 13 / 19 |
| residuals against semantic-free | +0.019 [-0.013, +0.068] | 8 / 24 |
| all against quarter gap | -0.002 [-0.015, +0.012] | 10 / 22 |

- **The earlier family difference depended on the relation.** Without it the two families are not distinguished. The
  statement in `ons_detectors_results_2026-12-29.md` that classical detectors ranked wrong values better from the
  publication alone holds only for features that include that relation.
- **The gain is concentrated.** It is negative in more incidents than positive; four incidents carry most of it, led by
  the wrong annual consumption figures (0.35 without the gap, 0.96 with it) and the annual labour-market fault
  (0.75 to 0.99). These are the faults that break the relation, or sit on annual values that it reads.
- Residuals show no clear average gain over semantic-free features, though they raise the two consumer-expenditure
  incidents that break a relation.
- On the stricter subset (9 incidents) the quarter gap adds nothing (-0.008 [-0.048, +0.058]) and the residual arms
  rank slightly lower.
