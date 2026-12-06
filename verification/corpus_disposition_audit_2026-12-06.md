# Corpus disposition audit (2026-12-06)

Evidence class: audit of committed registries. Derivation: `verification/evidence/coverage/corpus_disposition_2026-12-05.json`
(built by `research/corpus_disposition.py`), `group_coverage_matrix_2026-12-05.{json,md}`, `dataset_registry_v2/corpus_technical_audit.json`
and `unit_pilot_panel.json`. The disposition counts are unchanged by the fail-closed exposure rule added on 2026-12-06.

## Completeness of the technical audit

All 235 groups have an audit entry with identity, cluster, curator, generating system, domain, schema, applicable mechanisms and
detectors, exposure restrictions, confirmatory and structural eligibility, execution pathways, authorization blockers and
utilization status; no field is missing. `technical_blockers` is empty for 234 groups (no blocker) and set for one. Exposure classes:
178 unexposed, 52 outcome-exposed, 5 plumbing.

## The 24 pending-probe groups

Resolved before this audit: 15 were evaluated in E3 (14 P-TAB, 1 P-TS) and 9 were reserved by the E3 split rule but are
outcome-exposed (`reserved_outcome_exposed`). No `pending_selection` or `pending_executor_probe` group remains.

## The 84 profile-only groups

| Reason | Groups | Evidence |
|---|---:|---|
| Total units below the registered floor (a 70/15/15 split needs about 6,667 units for 1,000 test units) | 82 | units 310 to 6,598: 20 below 1,000, 50 from 1,000 to 3,999, 14 from 4,000 to 6,666 (the bands count all 84 profile-only groups, including the two groups of the next row) |
| Floor undetermined, recorded unit count also below the floor | 2 | `loghub_collection` (2,000 units, a sampled collection) and `openalex` (4,477 units from a much larger source) |

By category: C1 29, C6 20, C4 13, C2a 8, C2b 7, C3 3, C5 2, two multi-category groups. The floor is a registered protocol
parameter of the unit executor (recall at a 1 percent alert budget needs at least 10 alerts and a stable test partition); lowering
it would be a protocol amendment and is not done here. The disposition is therefore a valid scope restriction, not unfinished
readiness work. Profile-only groups keep descriptive use (size, structure, exposure) and are not promoted.

One candidate is recorded for a future corpus extension, not started: `openalex` could meet the floor with a larger acquisition
of the same source; acquiring it needs an owner decision and a new exposure-audit entry.

## Count discipline

- Records, groups, clusters and participations are different units: 338 records, 235 groups, 231 clusters. Two groups can share
  one cluster (the clusters column of the matrix sums to 232 because one cluster holds an E2 group and its represented sibling).
- Acquisition breadth is not experimental breadth: 96 groups were run exploratorily, in 96 clusters.
- Independence is claimed per cluster only; groups from one curator are not treated as independent sources, and the E3 clusters
  (one curator) are said to share it.
- The four historical datasets (cardio, creditcard, synthetic, water_quality) are not groups of the 235-group corpus and carry no
  weight in any panel; panels follow the registered category-balanced rule over groups.
- 20 Monash records and `openfda_drug_label` stay outside the counts for the reasons in the licence register and in
  `docs/thesis-remediation/evidence/monash-upstream-terms-2026-12-06/`.
