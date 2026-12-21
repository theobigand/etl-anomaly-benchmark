# Detector coverage proposal and Deep SVDD note, 2026-12-21

Follows the approved decisions of 2026-12-21: coverage follows scientific relevance and methodological diversity, with no target count. This is a proposal from the repository's own audit and evidence; the families named as missing were not checked against a source-level literature reading in this milestone, so no detector is added.

## Covered set (20 registered, `DETECTOR_AUDIT_2026-12-21.md`)

| Mechanism of detection | Covered by |
|---|---|
| Declared or training-derived constraints | zscore, iqr, great_expectations, three unit-specific rule sets |
| Distance and density | knn, lof, lunar |
| Isolation | isolation_forest, dif |
| Boundary and one-class | ocsvm (pool study only), deep_svdd, ae1svm |
| Projection, histogram, tail probability | pca, hbos, ecod, copod |
| Reconstruction | autoencoder, vae |

## Candidate gaps, in order of relevance to the injected fault classes

| Gap | Why it matters here | Applicability rule before adding | Condition |
|---|---|---|---|
| Exact and near-duplicate matching (record linkage) | The mechanism study shows no current detector finds duplicate rows under either mechanism | Tabular unit with a declared key or all columns; output is a score per row | Highest priority; simple and deterministic |
| Text-cell and format models (character n-grams or pattern profiles) | Categorical, format and typo faults are invisible to numeric-only representations | Columns of string type | Second |
| Dependency and cross-column constraint mining | A joint shift favoured training-derived rules over learned detectors | Numeric or categorical column pairs | Third |
| Sequence, time-window or graph detectors | Order and relational units have rules only | Units with an order or a key | Depends on the streaming protocols issue |

A detector is added only with the applicability rule, a named gap and a registered study.

## Deep SVDD

Recommendation, already approved: future studies use the seeded variant `deep_svdd_seeded`, because the historical implementation never gives bit-identical reruns (unseeded generators). Historical configurations, results and fingerprints keep the unseeded one. Seeding fixes reproducibility only: recall still varies across seeds (rank correlation 0.36 to 0.70), so report several seeds.

## Human rule cost

A documented limitation. The protocol `HUMAN_RULE_COST_PROTOCOL_2026-12-21.md` is ready; no figure is measured or assumed.
