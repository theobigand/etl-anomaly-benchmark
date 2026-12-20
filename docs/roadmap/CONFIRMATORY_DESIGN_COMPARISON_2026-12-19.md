# Confirmatory preparation: why 0.10, and a comparison of designs (2026-12-19)

Tool: `tools/confirmatory_designs.py` (grid fixed in its docstring and committed before the run). Record:
`confirmatory_designs_2026-12-19.json`. It opens no reserve cluster and uses no outcome of any benchmark unit: the standard
deviation is the registered planning value 0.318, and the effect sizes, cluster counts and scenarios are the grid written in
the tool. This note authorizes nothing; the reserve stays sealed and the confirmatory run is not authorized.

## 1. Why 0.10: a feasibility concession, with disclosures (revised 2026-12-20 after a model-assisted methodological review)

The sizing note shows that 0.10 is what the corpus can support (107 effective clusters at design effect 1.3; 416 at 0.05). That is the only reason for registering 0.10. An earlier version of this section gave three
further reasons (recall resolution at 20 positives, a standardised effect against 0.318, an operational reading). The review found them not to hold and they are withdrawn:

- Resolution: positives per cluster are max(20, k) and the floor binds only on small tables; the estimand is a mean over clusters, so the step of one detection within one cluster does not limit what a mean over
  clusters resolves. An effect of 0.05 is measurable in principle; it is unaffordable, not unresolvable.
- Standardised size: 0.318 is an upper planning bound (0.181 times the planning ratio 1.755). Against the pilot estimate 0.181, 0.05 is 0.28 and 0.10 is 0.55, so the comparison with "small" does not support the choice.
- Operational reading: it rested on seed variability that has not been measured.

Disclosures that the earlier text did not make:

- The pilot outcome was known when 0.10 was proposed. The pilot primary mean difference was 0.044 (median 0.013, t interval -0.056 to 0.145; `verification/evidence/pilot_2026-12-04/analysis/report_merged_with_rule_v2_rerun.json`).
  The planning standard deviation is itself a pilot statistic, so the statement "uses no outcome" is wrong; what is true is that no confirmatory data exist and no reserve cluster was read. At a true difference of 0.044 and
  about 111 effective clusters, power at 0.05 level is low (about 0.3 by hand calculation, not simulated here), so a confirmatory result may well be inconclusive.
- A recorded prohibition on redefining the smallest effect after seeing outcomes (`verification/d15_application_2026-12-04.md`) is being reversed. The reversal is justified only as a feasibility concession, and the
  amendment is registered, if at all, with that statement and not with a claim that 0.10 is the effect that matters.
- The design effect 1.3 has not been estimated for this candidate list and the simulation does not model the curator-block bootstrap that the protocol uses for the interval (the protocol takes the more conservative
  of the two intervals), so the quoted power is optimistic.

What 0.10 does not claim: a result at 0.10 says nothing about an effect of 0.05, and a failure to confirm at 0.10 is not evidence of equivalence. The registered 0.05 stays the exploratory target and is reported in
every analysis.

## 2. Designs compared (two-sided familywise level 0.05, standard deviation 0.318)

Single primary contrast; Bonferroni and Holm over three (two-sided tests at the stated level, equivalent to one-sided tests at half that level); fixed-order sequence over three; conjunctive (all three must
reject at 0.05). Contrasts share clusters, so correlations of 0 and 0.5 were simulated; 4000 repetitions per cell. The
cluster counts are effective clusters, that is the raw count divided by the design effect.

Checks of the simulation: with no effect every design that adds an adjustment keeps the familywise error between 0.041 and
0.051 (conjunctive 0.000 to 0.003); a single contrast at 82 effective clusters has power 0.80 at 0.10, matching the registered
requirement of 82 at design effect 1.0; Bonferroni over three at 107 effective clusters gives per-contrast power 0.79, matching
the registered 109.

Effect 0.10, all three contrasts truly 0.10, correlation 0: probability that every true effect is confirmed.

| Effective clusters | Bonferroni | Holm (registered) | Fixed sequence | Conjunctive |
|---|---|---|---|---|
| 82 | 0.28 | 0.50 | 0.52 | 0.52 |
| 107 | 0.49 | 0.70 | 0.72 | 0.72 |
| 142 | 0.74 | 0.88 | 0.88 | 0.88 |
| 175 | 0.87 | 0.95 | 0.95 | 0.95 |

With correlation 0.5 the corresponding Holm values are 0.61, 0.76, 0.90, 0.96. At an effect of 0.05 and 175 effective clusters
Holm at correlation 0 confirms all three 0.13 of the time (the fixed-sequence and conjunctive designs 0.16 in the same cells; Holm at correlation 0.5, 0.26), and even 416 gives 0.69 for Holm at correlation 0.

## 3. What follows (design only, not a result)

- Holm over three is kept. It dominates Bonferroni (per-contrast power 0.87 against 0.79 at 107 effective clusters) at the
  same familywise error, and unlike the fixed sequence it does not depend on an order chosen before the data. The fixed
  sequence is as good only when the order matches the true effect sizes.
- The registered "power 0.80 per contrast" does not mean 0.80 that the whole family is confirmed. At the registered
  109 effective clusters the chance of confirming all three true effects of 0.10 is about 0.7 to 0.76. The protocol should say
  so, so that a partial confirmation is not read as a failure of the study.
- The conjunctive design answers a different question (all three contrasts positive) and is not an alternative to a family.
- The candidate list (145 cautious, 176 best-case raw clusters) gives 111 and 135 effective clusters at design effect 1.3,
  and 90 and 110 at 1.6 (rounded down). The study is therefore sized for one design-effect assumption; the amendment should state the
  design effect it assumes and treat 1.6 as a sensitivity result.
- No design was selected by its performance on an outcome; the comparison would not change the registered rule unless a
  dated amendment says so before any reserve cluster is opened.

## 4. Not done

Unequal true effects across the three contrasts beyond the one mixed scenario; non-normal cluster differences; a
curator-block resampling simulation (the design-effect planning value stands in for it); estimating the repeat variability
of a cluster (needs the authorized pilot).

The three contrasts of the family are linearly dependent (rules minus neural equals rules minus classical plus classical minus neural on the same clusters), so the scenario "all three true effects 0.10" is
not attainable; the table reads as a bound for a family whose contrasts are only partly correlated.
