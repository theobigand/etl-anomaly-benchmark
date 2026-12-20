# Confirmatory program: protocol draft (issue #331), 2026-12-18

Status: draft for owner decision. It is not registered, it is not approved, and it authorizes no run, no acquisition and no opening of the reserve.
Every number below is quoted from a committed source and marked as provisional where the source marks it so. Nothing here uses an outcome of the exposed
studies (E1 to E4, F1, X1) to choose an estimand, an effect size, a variance or a family; X1 states that its numbers are never used to size anything
confirmatory, and this draft keeps that rule.

## 1. Purpose and scope

The thesis question that a confirmatory study can answer is narrow: at a matched, registered alert budget, does the rule-based family recall more injected
defects than the classical machine-learning family on tabular units, measured on clusters that no earlier study has touched? Everything else (per-category
claims, ranking quality, neural detectors, the other four units) stays exploratory unless the owner widens the family under D-06. The program keeps the
416-cluster record and the sealed reserve intact and changes no earlier threshold, partition or result.

## 2. Estimands (one per primary contrast)

- Unit of inference: the provenance cluster, never the group, the batch or the run (`docs/roadmap/D01_COVERAGE_TABLE_2026-12-18.md`, section 1).
- Contrast A (registered primary, D-06): for each cluster, the difference between the recall of the best rule-based detector and the best classical
  machine-learning detector at the registered unit-level alert budget (1 percent, D-12), after injecting the registered fault operators at the registered
  intensities. The estimand is the mean of this difference over the population of eligible clusters.
- Contrast set B (D-06, used only if its required clusters fit the contrast-specific eligible clusters): the three F1 contrasts (rules against classical,
  classical against neural, rules against neural) at an equal alert budget.
- Smallest effect of interest: 0.05 recall points at the matched 1 percent budget, provisionally (D-05). It is fixed before any outcome and is not a claim.
- Explicitly exploratory, with their own multiplicity treatment: AUPRC, AUROC, false-positive burden and cost, fit and score time, per-category contrasts.
- Per mechanism: each registered operator is analysed as its own exploratory arm; a mechanism is confirmatory only if the owner registers it as a member of the
  family before any reserve cluster is opened. The taxonomy v0.2 has 32 leaves, of which 20 have an operator; the protocol does not rely on the other 12.

## 3. Family and selection rule

At most three primary comparisons (D-06). The selection rule is fixed in advance: carry B if its required clusters fit the contrast-specific eligible
clusters, otherwise A, otherwise make no confirmatory claim. Adding a comparison afterwards, or dropping a detector or dataset, is not allowed; it needs an
amendment dated before any reserve cluster is opened. Multiplicity: Holm over the primary family.

## 4. Sizing rule

D-04 and D-15 fix the rule and defer the number: after the authorized pilot, use the one-sided assurance (97.5 percent, provisional), compute the effective
number of clusters from the usable pilot clusters and the observed dependence, and size with the pilot standard deviation times the planning ratio r (1.55
provisionally, 1.4 and 1.7 as sensitivity).

Required independent clusters, as a function of the inputs, for a paired mean difference tested one-sided at level alpha / k with power 1 - beta:

    n = DE * ((z(1 - alpha / k) + z(1 - beta)) * r * sigma / delta)^2

with DE = 1 + (m - 1) * rho for curator blocks of average size m and intra-curator correlation rho, and delta = 0.05 (D-05). The formula is the planning
approximation of D-04 (independent normal differences); the realized sigma-hat is random and the assurance rule is what protects against an
underestimate.

What exists now, from `OWNER_DECISIONS.md` and the coverage table, and what it does not give:

- Design-only requirements at delta 0.05 and a hypothetical sigma of 0.10 (no DE, no r): 34 clusters for k = 1, 45 for Holm k = 3, 52 for k = 6; they fit
  the 95-cluster protected reserve. With r = 1.55 and sigma 0.10 the requirement is 78 (k = 1) and 104 (k = 3).
- (Superseded by `CONFIRMATORY_SIZING_STATUS_2026-12-19.md`: the figures of the next line use a planning ratio near 1.4; at the stated 1.55 the single contrast needs 102 and does not fit 95.)
- With DE 1.3: one primary contrast fits (84 of 95), a family of three does not (111 of 95) unless the 52 earlier-study groups are kept as a mandatory
  unexposed-only sensitivity (111 of 119).
- sigma-hat is not known for the protocol-defined units: it must come from the authorized pilot (D-14), not from the exposed studies. Until then the
  required reserve is a range, not a number, and this draft fixes no size.

## 5. Dependence and heterogeneity

The effective number of curators is the binding constraint, not the number of clusters. In the exposed arms it is small (exploratory X1: 3.7 effective curators in
E1 and E3, 1.6 in E4, where one curator holds 78 percent of the clusters), which is a reason to plan curator-block resampling and a design effect, not a result
to size with. The confirmatory analysis reports the cluster bootstrap and the curator-block bootstrap side by side, with a random-intercept model for curator as
a sensitivity analysis, and the primary interval is the more conservative of the two. Acquisition for the confirmatory reserve should maximize independent
curators (stratum C1 is 100 percent one curator; coverage table section 5).

## 6. Protection of the sealed reserve

- The reserve is the 95-cluster strict holdout of the balanced 24-cluster allocation; the nine outcome-exposed clusters and every cluster of the 57
  outcome-exposed groups are excluded from confirmation and stay available for external validity and sensitivity only.
- No reserve cluster is read, profiled, loaded or described by outcome until the freeze is lifted (D-17), the unit is approved and a bound authorization record
  names the study, purpose, groups, detectors and configuration digest (`research/unit_executor.py` binds these; a mismatch refuses the run).
- Sealed archives and fingerprints are preserved; a replay is a reproduction check, never a restamp. Raw outputs live in the durable store with its manifest.
- Confirmatory acquisition of new sources (needed for C1 and C5) is a separate owner authorization; metadata-only discovery is engineering work and does not
  admit anything to the reserve.

## 7. Analysis plan (primary)

The primary statistic per contrast is the mean over eligible clusters of the paired difference, with the interval and test chosen as in section 5, Holm over the
family, and the decision rule "the lower bound exceeds 0" for a superiority claim. Equivalence-style statements use a region of practical equivalence fixed
from the metric scale before any reserve data are seen (issue #347); both the frequentist and the Bayesian summaries are reported, and neither replaces the
other. Pooling across units or with temporal-batch results is not allowed (D-16). Negative or inconclusive results are reported as such and are not used to
support or refute anything beyond the registered contrast.

## 8. Approval path

1. Owner decisions D-01 (pilot size and allocation), D-04, D-05, D-06 and D-12 recorded, with the model-assisted methodological review of `REVIEW_POLICY.md`.
2. D-14 (pilot execution) and D-17 (lifting the freeze for the pilot): separate gates; they authorize a pilot, not a confirmatory run.
3. The pilot runs on its 24 balanced clusters; sigma-hat, the dependence and the contrast-specific eligible counts are computed from it only.
4. D-15 records the confirmatory size from section 4; the protocol is then frozen with its content hash and registered before any reserve cluster is opened.
5. A separate owner authorization for acquisition, if the reserve is short, and for the confirmatory run itself.
Any change after step 4 is an amendment that carries its date, reason and the statement that no reserve outcome had been seen.

## 9. Not decided here, and limits

Not decided: the effect size (D-05), the planning ratio and assurance level (D-04), the family (D-06), the pilot design (D-01), the sample size (D-15). The draft
does not estimate power from exposed outcomes. It does not claim that a confirmatory study is feasible: with a family of three and a design effect of 1.3 it does
not fit the reserve unless an unexposed-only sensitivity is accepted or new sources are acquired. Methodological review of this draft, when it happens, is
model-assisted and is recorded under `docs/roadmap/council/`.
