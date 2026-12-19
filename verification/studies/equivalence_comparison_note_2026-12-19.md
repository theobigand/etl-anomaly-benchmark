# Equivalence comparison of the rule and classical detector families (analysis note, 2026-12-19)

Evidence class exploratory. Issue: frequentist and hierarchical Bayesian comparison with a region of practical equivalence. Code:
`research/equivalence_comparison.py` (module, tested to full mutation score) and `tools/equivalence_report.py` (applies it to stored differences).

## What is compared and the prespecified margin

The quantity is the existing cluster-level contrast, recall of the best rule detector minus recall of the best classical detector at the 1 percent
alert budget, per tabular arm. The region of practical equivalence is plus or minus 0.05 recall (five recall points). The margin was fixed before
this analysis was run and is not tuned to its output; it was chosen after the results of the earlier studies were known, so it is a design choice
of this exploratory note, not a registration made before any data. A different margin needs a new note.

## Two approaches, both reported

- Frequentist: two one-sided t tests (equivalence declared when both reject at 5 percent), on the clusters and, as the dependence-aware reading,
  on the curator means.
- Bayesian: a hierarchical normal model with clusters nested in curators, weakly informative inverse-gamma priors scaled by the margin, a flat prior
  on the overall mean, Gibbs sampling (20,000 draws after 2,000 burn-in, seed 207645263). Decision: equivalent when the 95 percent credible interval
  lies inside the region, different when it lies wholly outside, undecided otherwise. The wording "probability" is used only for the Bayesian mass in
  the region.

Provenance dependence enters twice: curator means for the frequentist test, and the curator level of the hierarchy. It is shown under both registered
readings of curators for the newly acquired tables (each table its own curator; all tables of unstated origin one curator).

## Result (first panel plus the newly acquired tables, 46 or 47 clusters)

No arm is declared equivalent by any approach under either reading. Rule minus classical recall:

| Arm | Mean | Bayesian 95% interval (one curator each) | Decision (one curator each / one block) | Posterior mass inside the region |
|---|---|---|---|---|
| registered, pooled | 0.161 | 0.100 to 0.220 | different / different | 0.00 |
| scale x3 | 0.023 | -0.037 to 0.082 | undecided / undecided | 0.82 |
| scale x30 | 0.238 | 0.173 to 0.300 | different / different | 0.00 |
| shift 2 SD | -0.055 | -0.082 to -0.028 | undecided / undecided | 0.36 |
| shift 8 SD | 0.017 | -0.047 to 0.080 | undecided / undecided | 0.83 |

The two arms with large multiplicative faults are practically different, not equivalent. For the other three the data neither show equivalence nor
exclude a difference larger than five recall points; the intervals are too wide for the margin. The tests on clusters and on curator means agree with
the Bayesian decisions (no equivalence anywhere). Equivalence cannot be claimed for any arm.

## Sensitivity to the margin (post hoc, added after the main result)

The same differences, one curator per table, with two other margins. The margin changes the conclusion, which is why it must be registered before a
confirmatory use; these rows describe sensitivity only and are not an alternative registration.

| Arm | Margin 0.02 | Margin 0.05 (main) | Margin 0.10 |
|---|---|---|---|
| registered, pooled | different | different | different |
| scale x3 | undecided | undecided | equivalent (mass 0.99) |
| scale x30 | different | different | different |
| shift 2 SD | different | undecided | equivalent (mass 1.00) |
| shift 8 SD | undecided | undecided | equivalent (mass 0.99) |

At 0.10 recall (ten points) the three small-fault arms are equivalent under all three readings (tests on clusters, on curator means, and the
hierarchical model); at 0.02 none is. Whether ten recall points is a practically negligible difference between detector families is a domain judgement
that this note does not make.

## Not done

Sensitivity to the prior scale, the structural protocols, the confirmatory contrast (no confirmatory data exists), and the update of
the paper, slides and Explorer with this analysis (the manuscript currently makes no equivalence claim, so it does not change).
