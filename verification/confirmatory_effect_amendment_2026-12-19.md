# Amendment: smallest effect of interest of the confirmatory tabular contrast (2026-12-19)

The owner approved this amendment on 2026-12-19. It is dated before any reserve cluster is opened and it takes effect only when the conditions in section 3 hold.

## 1. What changes

For the primary confirmatory contrast (rule-based minus classical machine-learning recall at the 1 percent unit-level alert budget, tabular units), the smallest effect of
interest changes from 0.05 recall points to 0.10. Nothing else in the registered rule changes: the assurance level, the planning ratio floor 1.55, the design effect, the
family (at most three comparisons, Holm) and the pilot standard deviation 0.181 stay as registered. A difference of 0.05 stays a reported, exploratory estimate with its interval.

## 2. Why, and what the choice does not rest on

- Feasibility only: at 0.05 the registered rule needs 416 independent clusters at design effect 1.3, and the corpus offers 146 to 177 (`docs/roadmap/CONFIRMATORY_SIZING_STATUS_2026-12-19.md`).
  At 0.10 it needs 107, which the corpus meets on both readings of independence (146 and 177, after the second Zenodo draw).
- The choice does not use any outcome of an exposed study, and no confirmatory data exist. It is a concession to what the corpus can support, stated as such, not a claim that
  0.10 is the effect that matters.
- Consequence for interpretation: a confirmatory result that is inconclusive at 0.10 does not show that differences between 0.05 and 0.10 are absent; the equivalence analysis
  (a margin fixed separately, `verification/studies/equivalence_comparison_note_2026-12-19.md`) is the only route to a statement of that kind.

## 3. Conditions before it takes effect

1. The list of eligible independent clusters is frozen in a dated record with the digest of each view, at least 107 clusters after the origin reading, and every cluster
   still unopened (no label, score or detector result read).
2. The time order and the upstream licence terms of the clusters in the list were read, or their absence is recorded for each cluster.
3. The freeze is lifted and an authorization record binds the study, groups, detectors and configuration digest.

On counts alone condition 1 holds today on both readings; what is missing is the dated freeze record, condition 2 and condition 3. Until they hold, the registered effect remains 0.05 and no confirmatory claim is supported.

## 4. Not changed

The reserve stays sealed. Acquisition continues toward the freeze. The three other units (time windows, relationships, nested paths) and the batch contrast are untouched; the
batch contrast stays exploratory (`verification/studies/batch_pilot_results_2026-12-19.md`).
