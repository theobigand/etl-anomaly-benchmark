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

Two scenarios, never to be mixed. **Conservative planning** uses sigma = sigma-hat x r = 0.181 x 1.755 = 0.318, which is the
registered D-04/D-15 sizing basis. **Observed** uses sigma-hat = 0.181 without variance inflation and is optimistic. Both are
computed with `research/target_framework.py` (`paired_power`, `minimum_detectable_delta`, `paired_sources`), available n_eff =
floor(56 / design effect), and written to `verification/evidence/pilot_2026-12-04/analysis/d05_sensitivity.json`.
The variance inflation r covers uncertainty in sigma estimated from 15 clusters; the design effect covers dependence between
clusters. They are applied once each.

| Design effect | n_eff | Conservative: power at 0.05 | Conservative: MDE | Observed: power at 0.05 | Observed: MDE |
|---:|---:|---:|---:|---:|---:|
| 1.0 | 56 | 0.21 | 0.121 | 0.53 | 0.069 |
| 1.3 | 43 | **0.17** | **0.139** | 0.42 | 0.079 |
| 1.6 | 35 | 0.15 | 0.155 | 0.35 | 0.088 |
| 2.0 | 28 | 0.13 | 0.175 | 0.29 | 0.100 |

Break-even: the registered requirement fits in 56 clusters at design effect 1.3 only if the planning sigma is at most 0.114, i.e. a
pilot sigma-hat of about 0.065 at r = 1.755 (about 0.074 at the r = 1.55 floor). The pilot value 0.181 is 2.8 times larger.

## D-05 effect-size sensitivity (design effect 1.3; 0.05 stays the registered smallest effect of interest)

| Absolute recall difference | 0.025 | **0.05** | 0.075 | 0.10 | 0.15 |
|---|---:|---:|---:|---:|---:|
| Clusters required, conservative | 1657 | **416** | 188 | 107 | 50 |
| Clusters required, observed | 540 | 138 | 63 | 37 | 19 |
| Power with 56 clusters, conservative | 0.08 | **0.17** | 0.33 | 0.52 | 0.86 |
| Power with 56 clusters, observed | 0.14 | 0.42 | 0.75 | 0.94 | 1.00 |

The grid is descriptive. It does not authorize changing the smallest effect of interest after outcomes are known.

## Decision

D-15 is **not satisfied** for the rule-versus-classical-ML contrast. Remediation options examined:
- existing exclusions: none left; the 17 structural exclusions are floor failures, not a reservoir;
- targeted outcome-blind acquisition: a 360-cluster deficit cannot be closed by the corpus work still open (about 15 ungrouped
  valid records, two unresolved sources);
- relaxing the floors, lowering power or the ratio, using exposed or duplicate clusters, or redefining delta: not permitted.

Under either scenario the registered delta 0.05 is not reachable with 56 clusters (observed variance would still need 138).

Consequences: **no confirmatory authorization is issued; confirmatory remains locked** (scope registry unchanged, confirmatory never
scopable). The pilot SD is itself imprecise (11 effective clusters) and operator-specific, so a smaller sigma is possible, but
the claim cannot be assumed. The rule-versus-classical-ML question is reported as exploratory with the interval above. Paths that
remain legitimate: a larger prospective corpus acquired outcome-blind, a contrast with a smaller between-cluster SD (for example a
single protocol with a calibrated operator), or a within-cluster design whose variance is not dominated by cluster heterogeneity;
each needs a new registered amendment before any outcome is read.
