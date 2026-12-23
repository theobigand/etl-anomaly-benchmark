# Multi-detector combination on stored scores: protocol (post hoc, exploratory, registered 2026-12-23 before any combined value was computed)

Every member outcome already existed, so this analysis is post hoc. The label-free selector of 2026-12-23 did not beat nearest neighbours; that result stands. Combination is a separate hypothesis. Issues #322 and #346.

## Data

Evidence ledger, tabular units, clean training rows, registered split, mechanisms `registered`, `scale`, `shift`. A block is one (dataset, mechanism, severity, seed) with the stored scores of every member on the same test rows; blocks whose ground truth differs between members, or that miss a member, are counted and left out.

Members (classical, broad coverage): z-score, IQR, isolation forest, ECOD, COPOD, HBOS, PCA, LOF, nearest neighbours.

## Combinations

Scores are turned into ranks within the scored batch (label-free, batch mode only; this reads the whole batch).

mean rank; median rank; maximum rank; trimmed mean (without the lowest and highest); agreement weighting (weight = mean rank correlation with the other members, floored at 0); decorrelated mean (greedy removal of the later member of any pair with rank correlation above 0.9); rule then neighbours (rows outside the training-fitted rules ranked first, others by nearest neighbours), where the rule run exists.

## Comparisons

Nearest neighbours; the best single member chosen on other curators only (leave one curator out); the uniform mean rank; each member; the existing selector; the best member per cluster with labels (upper bound, not deployable).

## Measures

ROC area, average precision, recall at an alert budget of 1% of rows; regret against the upper bound; false alerts at that budget; summed member seconds. Runs are averaged within (cluster, mechanism), each cluster counts once, 90% bootstrap over clusters, curator counts reported. No test, no multiplicity adjustment.

## What would count as an advantage

A positive paired difference in ROC area or average precision against nearest neighbours whose interval excludes zero. Otherwise no advantage is claimed.
