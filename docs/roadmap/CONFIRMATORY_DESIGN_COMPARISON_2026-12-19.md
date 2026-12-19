# Confirmatory preparation: why 0.10, and a comparison of designs (2026-12-19)

Tool: `tools/confirmatory_designs.py` (grid fixed in its docstring and committed before the run). Record:
`confirmatory_designs_2026-12-19.json`. It opens no reserve cluster and uses no outcome of any benchmark unit: the standard
deviation is the registered planning value 0.318, and the effect sizes, cluster counts and scenarios are the grid written in
the tool. This note authorizes nothing; the reserve stays sealed and the confirmatory run is not authorized.

## 1. Why 0.10 and not only "because it fits"

The sizing note shows that 0.10 is what the corpus can support (107 effective clusters at design effect 1.3; 416 at 0.05).
That is a feasibility reason. Three reasons that do not depend on feasibility, none of which uses an outcome:

1. Measurement resolution of the registered unit. The registered rule sets the number of injected positives per cluster to
   at least 20 (`registered_positives`, `research/tests/test_registered_fault_rule.py`), so recall at the 1 percent budget
   moves in steps of 0.05 or larger inside one cluster. An effect of 0.05 is one additional detected fault out of twenty;
   with 20 positives the binomial standard deviation of one recall figure is already about 0.11 at recall 0.5. Averaging
   over clusters recovers it statistically, but the effect is then smaller than what any single cluster can show. 0.10 is
   two detections out of twenty.
2. Standardised size. Against the planning standard deviation 0.318, 0.10 is a standardised difference of 0.31 and 0.05 is
   0.16, below the conventional "small" benchmark of 0.2. Such benchmarks are a weak argument alone; they are a consistency
   check that 0.10 is a small effect, not a trivial one.
3. Operational reading. At a 1 percent alert budget a reviewer inspects a fixed small number of units; one more fault caught
   in ten of the faults present is a difference that changes which detector an operator would choose, whereas one in twenty
   is within what the choice of random seed or injection draw changes in a single run (not measured here: the repeat
   variability of one cluster is not available and needs the authorized pilot repeats).

What 0.10 does not claim: a result at 0.10 says nothing about an effect of 0.05, and a failure to confirm at 0.10 is not
evidence of equivalence. The registered 0.05 stays the exploratory target and is reported in every analysis. Registering
0.10 is a power-driven concession to what the corpus supports, declared as such, and needs the dated amendment before any
reserve cluster is opened.

## 2. Designs compared (two-sided familywise level 0.05, standard deviation 0.318)

Single primary contrast; Bonferroni and Holm over three; fixed-order sequence over three; conjunctive (all three must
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
no design confirms all three more than 13 percent of the time (Holm 0.13, correlation 0) and even 416 gives 0.69.

## 3. What follows (design only, not a result)

- Holm over three is kept. It dominates Bonferroni (per-contrast power 0.87 against 0.79 at 107 effective clusters) at the
  same familywise error, and unlike the fixed sequence it does not depend on an order chosen before the data. The fixed
  sequence is as good only when the order matches the true effect sizes.
- The registered "power 0.80 per contrast" does not mean 0.80 that the whole family is confirmed. At the registered
  109 effective clusters the chance of confirming all three true effects of 0.10 is about 0.7 to 0.76. The protocol should say
  so, so that a partial confirmation is not read as a failure of the study.
- The conjunctive design answers a different question (all three contrasts positive) and is not an alternative to a family.
- The candidate list (145 cautious, 176 best-case raw clusters) gives 111 and 135 effective clusters at design effect 1.3,
  and 91 and 110 at 1.6. The study is therefore sized for one design-effect assumption; the amendment should state the
  design effect it assumes and treat 1.6 as a sensitivity result.
- No design was selected by its performance on an outcome; the comparison would not change the registered rule unless a
  dated amendment says so before any reserve cluster is opened.

## 4. Not done

Unequal true effects across the three contrasts beyond the one mixed scenario; non-normal cluster differences; a
curator-block resampling simulation (the design-effect planning value stands in for it); estimating the repeat variability
of a cluster (needs the authorized pilot).
