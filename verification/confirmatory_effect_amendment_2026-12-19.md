# Amendment: smallest effect of interest of the confirmatory tabular contrast (2026-12-19)

The owner approved this amendment on 2026-12-19. It is dated before any reserve cluster is opened and it takes effect only when the conditions in section 3 hold.

## 1. What changes

For the primary confirmatory contrast (rule-based minus classical machine-learning recall at the 1 percent unit-level alert budget, tabular units), the smallest effect of
interest changes from 0.05 recall points to 0.10. Nothing else in the registered rule changes: the assurance level, the planning ratio floor 1.55, the design effect, the
family (at most three comparisons, Holm) and the pilot standard deviation 0.181 stay as registered. A difference of 0.05 stays a reported, exploratory estimate with its interval.

## 2. Why, and what the choice does not rest on

- Feasibility only (the three further reasons of an earlier draft were withdrawn after review, see `docs/roadmap/CONFIRMATORY_DESIGN_COMPARISON_2026-12-19.md` section 1): at 0.05 the registered rule needs 416 clusters at design effect 1.3 (clusters taken as independent for planning; the design effect has not been estimated for the list), and the corpus offers 145 to 176 (`docs/roadmap/CONFIRMATORY_SIZING_STATUS_2026-12-19.md`).
  At 0.10 it needs 107, which the corpus meets on both readings of independence (146 and 177, after the second Zenodo draw).
- The pilot outcome (primary mean difference 0.044, interval -0.056 to 0.145) and the planning standard deviation derived from it were known when 0.10 was proposed, and the registered rule of 2026-12-04 forbids redefining the effect after outcomes; this amendment reverses that for feasibility reasons only. No confirmatory data exist and no reserve cluster was read. The amendment covers the single primary contrast; carrying the family of three (142 clusters) is a separate decision of the selection rule and needs its own effect and planning standard deviation in the freeze record. It is a concession to what the corpus can support, stated as such, not a claim that
  0.10 is the effect that matters.
- Consequence for interpretation: a confirmatory result that is inconclusive at 0.10 does not show that differences between 0.05 and 0.10 are absent; the equivalence analysis
  (a margin fixed separately, `verification/studies/equivalence_comparison_note_2026-12-19.md`) is the only route to a statement of that kind.

## 3. Conditions before it takes effect

1. The list of eligible independent clusters is frozen in a dated record with the digest of each view, at least 107 clusters after the origin reading, and every cluster
   still unopened (no label, score or detector result read; outcome-blind content readings are disclosed in `docs/roadmap/CONFIRMATORY_FREEZE_PACKAGE_2026-12-20.md`).
2. The time order and the upstream licence terms of the clusters in the list were read, or their absence is recorded for each cluster.
3. The freeze is lifted and an authorization record binds the study, groups, detectors and configuration digest.

On counts alone condition 1 holds today on both readings; what is missing is the dated freeze record, condition 2 and condition 3. Until they hold, the registered effect remains 0.05 and no confirmatory claim is supported.

## 4. Not changed

The reserve stays sealed. Acquisition continues toward the freeze. The three other units (time windows, relationships, nested paths) and the batch contrast are untouched; the
batch contrast stays exploratory (`verification/studies/batch_pilot_results_2026-12-19.md`).
