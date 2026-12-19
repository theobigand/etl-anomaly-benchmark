# Batch-level variance pilot: design addendum (approved 2026-12-19, before any run)

The owner approved the design proposal of `verification/batch_pilot_addendum_proposal.md` (revision 2) with the decisions below. Evidence class of the pilot:
exploratory pilot; it is not confirmatory evidence and ranks no detector. Nothing in this addendum fixes the confirmatory sample size; that needs the pilot
result and a later dated record.

## Decisions

1. **Primary contrast.** Paired difference in recall at the 5 percent budget between `constraint_rules` and `isolation_forest`. The learned detector was named
   before any batch result was read, as the most widely used unsupervised baseline in the benchmarking literature the project reviewed; it was not chosen
   from any outcome. **Secondary contrasts:** `constraint_rules` against `volume_freshness` and against `distribution_distance`, reported with Holm inside the
   secondary family.
2. **Sizing sigma** is the between-source standard deviation of the primary contrast. The decision uses the upper end of its 95 percent interval (with the
   effective number of independent clusters), and the point estimate and the interval are both reported.
3. **Pilot size and panel.** 12 provenance clusters, minimum one per category, seed 20261121, the five groups already seen by the plumbing pilot included
   (`--reuse-exposed`). The panel is `verification/evidence/batch_pilot_2026-12-19/pilot_plan.json`, written before any run. The other 34 clusters are the
   confirmatory frame and are not opened. The pilot variance is reported with and without the five exposed groups.
4. **Population option.** The registered numeric batch unit only (option A of the proposal): timestamped numeric tables, 47 groups, 46 clusters. Other units
   (event window, relational load, document batch) are not entered by this addendum; they stay provisional. The unit-level study stays the confirmatory
   study for the wider corpus.
5. **Decision rule.** The batch study is run as confirmatory only if the confirmatory size required from the sizing sigma (upper end of the interval, one
   primary contrast, delta 0.05, alpha 0.05, power 0.80, paired t search of `target_framework.paired_sources`) is at most the 34 clusters left; otherwise it is
   reported as exploratory with intervals and "confirmatory contrast not supported in this stratum" is the recorded result. The pilot is never enlarged with
   confirmatory clusters.
6. **Analysis.** Primary: mean of the per-cluster paired differences with a cluster bootstrap interval; no mixed model and no new dependency. Sensitivity:
   category-balanced weights, leave-one-category-out, leave-one-curator-out for the largest curator, and variance components with the within-source
   intraclass correlation. Registered seeds 42, 1, 2, 3, 4, clean and contaminated arms, full (not compact) learned detector set.
7. **Linked sources.** Cincinnati calls and fire dispatch are treated as linked. A cluster is drawn as one unit.
8. **Alert budget wording.** The 5 percent budget is a target; the achieved false-alert rate on clean test batches is reported beside every recall.

## Authorization

Step `T424-pilot`, the twelve groups of the panel. The record is `authorization.json` in the evidence folder. A group that fails to run is recorded with its
reason and is not replaced. Held-out outcomes are not inspected.

## Interpretation boundary

Timestamped numeric tabular loads, mainly sensor and operational series (the frame is 45 percent C3). Injected anomalies only. Twelve clusters give a wide
interval for the standard deviation (about 0.71 to 1.70 times the estimate).
