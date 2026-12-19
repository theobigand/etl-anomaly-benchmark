# Exploratory study on newly acquired non-UCI tables (fifth exploratory study, registered 2026-12-19, before any run)

Purpose `exploratory`; evidence class exploratory. Not confirmatory. This study does not test the earlier exploratory studies and does not change the
confirmatory protocol, its sizing or the protected reserve.

## Why this study, and what influenced it

The first exploratory studies rest almost entirely on tables from one repository (UCI), so their per-arm pattern could be a property of one curation
convention. The approved confirmatory acquisition (`docs/roadmap/ACQUISITION_STATUS_2026-12-19.md`) brought in tables from other sources. This study applies
the arms and detectors of the third exploratory study to the new tables that are not part of the protected reserve, to ask whether the earlier pattern
recurs outside the repository that produced it. The results of the earlier studies were known when this one was designed. They influenced nothing but the
decision to run it: no arm, operator, severity, detector, budget or seed is changed, and no outcome of any new table was read before registration.

## Research questions

1. Recurrence: does the sign and size of the rule-family minus classical-family recall contrast per arm recur on tables from other sources (descriptive)?
2. Heterogeneity: how far do the new clusters spread around the arm means, and which are outliers?
3. Dependence: how much do the conclusions move when the tables of unstated origin are treated as one curator block instead of one curator each?
4. Cost: runtime and memory per detector on the new tables (operational analysis code unchanged).

## Population (outcome-blind; rule fixed before any run)

From the separate registry of newly acquired tables (`verification/evidence/confirmatory_registry_2026-12-19/`): tables that are not in the protected reserve
(the exploratory partition, and the reserve candidates whose description names a known benchmark collection or package), that are table-level
participations, and that meet the registered floor (`protocol_engine.meets_floor`). Result (`panel.json`): 25 tables, each its own cluster and
independent group; 20 of them have no stated origin. **81 tables are the protected reserve and are not accessed** (`reserved_holdout.json`). The 25 evaluated
tables are retired from confirmatory eligibility by exposure at launch (`exposure_ledger.json`).

## Arms and runs

The five table-level arms of the third exploratory study (registered operator; scale by 3 and by 30; shift by 2 and by 8 standard deviations; pooled
preprocessing) and its nine detectors, budget 1 percent, rule v2 and floors, unchanged. One seed per participation derived from the owner seed. 25
participations x 5 arms x 9 detectors = 1,125 runs, one subprocess per run, 900 s timeout, resumable, written straight into the durable store
(`scientific-artifacts/exploratory_e5_2026-12-19/`).

## Analysis plan (exploratory; unadjusted and Holm-adjusted p-values separate)

- Unit of inference: the cluster. Per arm: cluster-level contrast with mean, SD, t interval, cluster bootstrap and sign-flip permutation p-value (existing
  routines; Holm over the five arms).
- Curators: reported under two registered readings, each table its own curator (`group_cluster_mapping.json`) and all tables of unstated origin as one block
  (`group_cluster_mapping_worst_case.json`); both are shown, neither is preferred after the fact.
- Recurrence: per arm, new mean minus the earlier studies' mean with a cluster bootstrap interval of the difference; sign agreement; no claim of replication or
  equivalence follows from overlap.
- Failures, ineffective injections and timeouts are reported by arm and detector; nothing is dropped silently.

## Interpretation boundary

Injected anomalies only. Origin is unstated for most tables, so clusters are distinct tables but not shown to be independent curation processes. Some
tables derive from benchmark collections used elsewhere (the provenance rule catches only those whose description says so). 25 clusters; descriptive and
hypothesis-generating.

## Authorization

The `exploratory` entry of the scope registry is rebound to this panel with its frozen panel and exposure ledger bound by digest (panel digest recorded in
`panel.json`). No confirmatory source and no protected-reserve table is touched.
