# D-15 applied to the pilot (2026-12-04)

Inputs fixed before this computation: delta 0.05, alpha 0.05, power 0.80, k 1, ratio r = max(1.55, upper chi-square endpoint at
n_eff = floor(n / 1.3)), design-effect scenarios 1.0, 1.3, 1.6, 2.0. The registered figures 84 and 102 clusters are reproduced by the
planning assumption sigma 0.10 (r 1.40 and 1.55, design effect 1.3). No parameter below was relaxed.

## Pilot estimate (primary contrast, P-TAB and P-TS, merged with the registered rule-v2 rerun)

n = 15 valid independent clusters, n_eff = floor(15 / 1.3) = 11, sigma-hat = 0.181, upper ratio r = 1.755.

## Requirement and availability

| Design effect | Clusters required (r = 1.755, sigma-hat 0.181) |
|---:|---:|
| 1.0 | 320 |
| 1.3 | 416 |
| 1.6 | 512 |
| 2.0 | 640 |

Sensitivity to the registered ratio floor (sigma-hat 0.181, design effect 1.3): 267 clusters at r = 1.40, 325 at 1.55, 392 at 1.70.

Contrast-specific availability after the pilot: 56 unexposed floor-meeting clusters have a P-TAB or P-TS participation (79 clusters
in total hold-out; P-TAB 36, P-TS 20, P-REL 17, P-SEQ 6, P-NEST 3; executor-verified loadability). **Deficit at the registered
design effect: 416 - 56 = 360 clusters.** There is no surplus under any scenario.

## Descriptive power and minimum detectable effect with 56 clusters (not a redefinition of delta)

| Design effect | n_eff | Power at delta 0.05, sigma-hat 0.181 | MDE (80 percent power) |
|---:|---:|---:|---:|
| 1.0 | 56.0 | 0.53 | 0.069 |
| 1.3 | 43.1 | 0.42 | 0.079 |
| 1.6 | 35.0 | 0.35 | 0.088 |
| 2.0 | 28.0 | 0.29 | 0.100 |

With the inflated ratio (sigma 0.318) the power at delta 0.05 and design effect 1.3 is 0.17 and the MDE 0.139.
Break-even sigma-hat for 102 clusters at 56 available is about 0.074; the pilot value is 2.4 times larger.

## Decision

D-15 is **not satisfied** for the rule-versus-classical-ML contrast. Remediation options examined:
- existing exclusions: none left; the 17 structural exclusions are floor failures, not a reservoir;
- targeted outcome-blind acquisition: a 360-cluster deficit cannot be closed by the corpus work still open (about 15 ungrouped
  valid records, two unresolved sources);
- relaxing the floors, lowering power or the ratio, using exposed or duplicate clusters, or redefining delta: not permitted.

Consequences: **no confirmatory authorization is issued; confirmatory remains locked** (scope registry unchanged, confirmatory never
scopable). The pilot SD is itself imprecise (11 effective clusters) and operator-specific, so a smaller sigma is possible, but
the claim cannot be assumed. The rule-versus-classical-ML question is reported as exploratory with the interval above. Paths that
remain legitimate: a larger prospective corpus acquired outcome-blind, a contrast with a smaller between-cluster SD (for example a
single protocol with a calibrated operator), or a within-cluster design whose variance is not dominated by cluster heterogeneity;
each needs a new registered amendment before any outcome is read.
