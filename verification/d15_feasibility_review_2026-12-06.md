# D-15 feasibility review (2026-12-06)

Evidence class: review of an existing sizing; no confirmatory data were read, no assumption was changed and the confirmatory lock stays
active. Sources: `verification/d15_application_2026-12-04.md`, `research/target_framework.py`, and the E1 and E3 arm reports
(`verification/evidence/exploratory-e3-new-clusters-2026-12-05/analysis/extension_report_e3_2026-12-05.json`).

## Is the sizing correct?

Recomputed with `target_framework.paired_sources` from the inputs registered in D-15 (delta 0.05, alpha 0.05, power 0.80, one contrast,
sigma-hat 0.181, upper variance ratio 1.755, planning sigma 0.318):

| Design effect | Recomputed clusters | Registered |
|---:|---:|---:|
| 1.0 | 319 | 320 |
| 1.3 | 415 | 416 |
| 1.6 | 511 | 512 |
| 2.0 | 638 | 640 |

The one or two cluster difference comes from rounding the planning sigma to 0.318 in the note; the sizing is retained at 416 (design effect
1.3). No methodological error was found in the formula, the t correction, the variance inflation or the design effect, each applied once.

## Does the sizing match the question?

The sigma-hat comes from a merged primary contrast of the pilot. The exploratory arms show that the rule-minus-ML contrast is mechanism
dependent: its cluster mean ranges from about -0.07 to +0.36 across arms and changes sign. Per-arm cluster standard deviations (E1 and E3)
are 0.10 to 0.23, which is consistent with the pilot value 0.181 and does not make the sizing optimistic:

| Arm (P-TAB) | E1 sd (n) | E3 sd (n) | Clusters for delta 0.05, design effect 1.3, no variance inflation |
|---|---:|---:|---|
| registered x10 | 0.221 (21) | 0.214 (14) | 190 to 203 |
| scale x3 | 0.226 (21) | 0.225 (14) | 211 to 212 |
| scale x30 | 0.226 (21) | 0.224 (14) | 208 to 212 |
| shift 2 SD | 0.100 (22) | 0.109 (14) | 45 to 51 |
| shift 8 SD | 0.222 (22) | 0.174 (14) | 127 to 205 |

These are descriptive, do not redefine the registered contrast and must not be used to lower the requirement. They show a scientific
limit of the registered design: a single pooled confirmatory contrast would average mechanisms whose effects have opposite signs, so a
confirmed pooled difference (or its absence) would say little about any mechanism. The exploratory evidence supports mechanism-specific
statements; the registered pooled contrast does not.

## Availability

After E1, E2 and E3, the usable unexposed reserve is 23 groups in 22 clusters (9 further reserved clusters are outcome-exposed and excluded by
D-02). The deficit at the registered design effect is 416 - 22 = 394 clusters. Two thirds of the whole acquired corpus (231 clusters) would
have to be added again, outcome-blind, with new exposure audits.

## Recommendation

| Category | Statement |
|---|---|
| Supported by exploratory evidence | Mechanism- and severity-dependent rule-versus-ML contrasts on injected anomalies; large between-cluster heterogeneity; a recurrence of arm signs in E3 (one curator); negative plain rank-fusion result at an equal alert budget; low typical cost. |
| Needs substantially more independent data | Any confirmatory claim on the registered pooled contrast (about 416 clusters), or per-arm claims (about 45 to 210 clusters per arm depending on the arm). |
| Future research | A prospective, outcome-blind acquisition of new clusters; a mechanism-specific confirmatory question with its own sizing; natural-anomaly evaluation. |
| Requires a prospective protocol amendment and owner approval | Changing the contrast from pooled to mechanism-specific, changing delta, power, alpha, the floors or the design effect, or counting exposed clusters. None is done here. |

A 416-cluster confirmatory study is not feasible within the scope of a master's thesis: the entire acquisition of this program produced 231
clusters, and only 22 remain usable and unexposed. The thesis therefore reports the program as exploratory, which the evidence supports, and
presents confirmation as future work with the sizing above.
