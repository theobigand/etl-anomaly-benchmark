# Principal-component runs that carried no signal (2026-12-24)

Retrospective analysis of stored runs. No detector was run and no stored result was changed.
Figures: `verification/evidence/pca-degeneracy-2026-12-24/report.json`, produced by
`tools/pca_degeneracy.py` from the artifact store.

## What goes wrong

The detector standardises its columns, keeps the components that explain 95% of the variance and
scores each row by its reconstruction error. With standardised columns every eigenvalue of an
uncorrelated table holds a share of 1 over the number of columns, so with fewer than twenty such
columns the 95% target needs all of them. The reconstruction is then exact and the score is
floating-point rounding.

## Confirmed cases

A run is counted as noise when its largest score is below 1e-18. The two groups are far apart: the
largest noise score is 2.6e-25 and the smallest other score is 3.9e-4.

**32 of 826 stored runs** are noise, on 13 groups:

| Study | Noise runs | Groups |
|---|---:|---|
| small-source study | 18 | `uci:257`, four nested-path sources, three event-sequence sources |
| study on newly acquired tables | 9 | `openml_43963`, `openml_46355` |
| structural study | 3 | one event-sequence source, one nested-path source |
| pilot | 1 (also stored in its replay) | `uci:755` |

The two tabular studies behind the main rules-against-learned contrast (the first study and its
repetition on new clusters) hold **no** noise run.

**A noise run cannot be recognised from its recall.** On `openml_46355` with a thirty-fold scale
fault it recalls 0.95 of the faults at a chance level of 0.01. Rounding error grows with the size
of the numbers being rounded, so the likely reason is that large injected values leave larger
rounding errors. That explanation was not tested. Such a ranking depends on the linear-algebra
library and is not a reconstruction result.

## Effect on contrasts (noise runs left out)

| Comparison | Stored | Without noise runs |
|---|---:|---:|
| pilot, rules minus learned, 15 clusters | +0.044 | +0.045 |
| newly acquired tables, five arms | -0.058 to +0.263 | -0.060 to +0.267 |
| small-source study, tabular arms | -0.076 to +0.267 | -0.076 to +0.268 |
| small-source study, event sequences, strong drop | +0.044 [0.003, 0.093] | +0.041 [-0.001, 0.091] |
| tabular performance map, mean ROC area of this detector | 0.82 to 0.84 | 0.82 to 0.84 (0.004 lower at most) |

Intervals are 95% cluster bootstrap intervals. **One arm changes reading:** the event-sequence
strong-drop arm of the small-source study no longer excludes zero. No other sign or
zero-crossing changes.

## Not recomputed

The rank-combination study, the selection test and the post-hoc descriptor analysis read the same
stored runs and were not recomputed. The fusion study uses only the two studies that hold no noise
run, so it is unaffected. The stored scores of the temporal studies on annotated data (254 score
archives) hold no noise run.

## Unknown

The archived development studies (synthetic generators and the 152-table pool) kept metrics and no
per-row scores, so it cannot be told how many of their principal-component results were noise.
Their principal-component figures should be read as unverified for this failure.

**Smallest experiment that would settle it:** for each archived table, fit only the preprocessing
and the decomposition and record the number of components kept against the number of columns. No
detector evaluation is needed. It was not run in this milestone.

## Decision

The detector's default and fingerprint are unchanged and every stored result stays in its
denominator. A future study that uses this detector should record the number of kept components and
report a run that keeps all of them as carrying no signal.
