# Performance maps and first selection test: results (exploratory, post hoc)

Specification registered before any value was computed: `docs/roadmap/PERFORMANCE_MAP_SPECIFICATION_2026-12-23.md` (issue #312). Selection design: `docs/roadmap/ADAPTIVE_SELECTION_DESIGN_2026-12-23.md`. Outputs: `verification/evidence/performance-maps-2026-12-23/`. 12,017 stored runs, injected faults only. Intervals are 90% bootstrap over clusters. No test, no multiplicity adjustment, no winner declared.

## Breadth map (ROC area)

| Method | registered (71 cl., 20 cur.) | scale (60 cl., 14 cur.) | shift (61 cl., 15 cur.) |
|---|---|---|---|
| zscore | 0.84 [0.80, 0.88] | 0.84 [0.81, 0.88] | 0.79 [0.76, 0.81] |
| iqr | 0.86 [0.82, 0.89] | 0.82 [0.79, 0.85] | 0.75 [0.71, 0.78] |
| iforest | 0.67 [0.64, 0.69] | 0.65 [0.63, 0.68] | 0.67 [0.64, 0.69] |
| ecod | 0.78 [0.75, 0.81] | 0.78 [0.75, 0.81] | 0.77 [0.74, 0.79] |
| copod | 0.77 [0.74, 0.80] | 0.76 [0.73, 0.79] | 0.76 [0.73, 0.78] |
| hbos | 0.63 [0.60, 0.66] | 0.62 [0.60, 0.65] | 0.62 [0.60, 0.65] |
| pca | 0.84 [0.81, 0.88] | 0.84 [0.80, 0.87] | 0.82 [0.78, 0.85] |
| lof | 0.88 [0.84, 0.92] | 0.88 [0.83, 0.91] | 0.85 [0.81, 0.89] |
| knn | 0.92 [0.90, 0.95] | 0.91 [0.89, 0.94] | 0.91 [0.89, 0.93] |

## Neural subset (ROC area)

Every cluster here comes from one curator.

| Method | registered (25 cl., 1 cur.) | scale (25 cl., 1 cur.) | shift (25 cl., 1 cur.) |
|---|---|---|---|
| zscore | 0.89 [0.84, 0.94] | 0.87 [0.83, 0.91] | 0.80 [0.78, 0.82] |
| iqr | 0.84 [0.78, 0.88] | 0.79 [0.74, 0.83] | 0.69 [0.65, 0.74] |
| iforest | 0.64 [0.60, 0.69] | 0.63 [0.59, 0.67] | 0.63 [0.60, 0.68] |
| ecod | 0.78 [0.73, 0.83] | 0.76 [0.72, 0.81] | 0.75 [0.71, 0.79] |
| copod | 0.75 [0.70, 0.81] | 0.74 [0.69, 0.79] | 0.73 [0.69, 0.77] |
| hbos | 0.60 [0.57, 0.65] | 0.60 [0.57, 0.64] | 0.60 [0.56, 0.63] |
| pca | 0.83 [0.76, 0.89] | 0.80 [0.74, 0.86] | 0.76 [0.70, 0.82] |
| lof | 0.93 [0.89, 0.96] | 0.90 [0.87, 0.94] | 0.87 [0.83, 0.90] |
| knn | 0.92 [0.87, 0.96] | 0.90 [0.86, 0.94] | 0.85 [0.81, 0.89] |
| autoencoder | 0.93 [0.89, 0.96] | 0.88 [0.84, 0.92] | 0.83 [0.78, 0.87] |
| dif | 0.87 [0.81, 0.93] | 0.83 [0.78, 0.88] | 0.77 [0.73, 0.82] |
| ae1svm | 0.88 [0.84, 0.93] | 0.85 [0.81, 0.89] | 0.78 [0.76, 0.80] |
| vae | 0.89 [0.85, 0.94] | 0.86 [0.82, 0.90] | 0.78 [0.74, 0.82] |
| deep_svdd | 0.92 [0.88, 0.95] | 0.86 [0.82, 0.90] | 0.80 [0.75, 0.84] |
| lunar | 0.90 [0.84, 0.95] | 0.87 [0.81, 0.92] | 0.82 [0.76, 0.87] |

## Mechanism map (ROC area, means)

Five or six exposed tables from one curator; descriptive only.

| Mechanism | Tables | iforest | knn | autoencoder | rules:train_constraints | rules:ge_generic |
|---|---|---|---|---|---|---|
| collective_shift | 6 | 0.57 | 0.77 | 0.79 | 0.78 | 0.64 |
| disguised_missing | 6 | 0.61 | 0.96 | 0.97 | 0.91 | 0.82 |
| duplicate_row | 6 | 0.56 | 0.63 | 0.76 | 0.91 | 0.51 |
| invalid_category | 6 | 0.61 | 0.76 | 0.83 | 0.91 | 0.49 |
| malformed_format | 6 | 0.58 | 0.73 | 0.81 | 0.90 | 0.49 |
| misaligned_fields | 5 | 0.65 | 0.84 | 0.86 | 0.78 | 0.74 |
| misaligned_fields_v2 | 6 | 0.59 | 0.81 | 0.85 | 0.77 | 0.69 |
| missing_conditional | 6 | 0.61 | 0.82 | 0.97 | 0.88 | 0.84 |
| missing_random | 6 | 0.55 | 0.80 | 0.96 | 0.84 | 0.81 |
| near_duplicate_row | 6 | 0.50 | 0.54 | 0.53 | 0.59 | 0.57 |
| order_violation | 6 | 0.61 | 0.98 | 0.99 | 0.96 | 0.86 |
| representation_variant | 6 | 0.59 | 0.81 | 0.96 | 0.91 | 0.50 |
| scale | 6 | 0.61 | 0.94 | 0.94 | 0.88 | 0.79 |
| shift | 6 | 0.59 | 0.83 | 0.84 | 0.81 | 0.73 |
| shift_correlated | 6 | 0.59 | 0.80 | 0.84 | 0.88 | 0.82 |
| text_typo | 6 | 0.58 | 0.76 | 0.94 | 0.90 | 0.49 |

## Descriptors

43 of 216 comparisons of the low and high third of a descriptor have non-overlapping intervals. With that many comparisons and no correction, some separate by chance.

| Mechanism | Descriptor | Method | Low third | High third |
|---|---|---|---|---|
| registered | cardinality | ecod | 0.85 [0.81, 0.89] | 0.72 [0.66, 0.77] |
| registered | cardinality | knn | 0.98 [0.97, 0.99] | 0.87 [0.81, 0.92] |
| registered | cardinality | pca | 0.90 [0.85, 0.96] | 0.76 [0.69, 0.84] |
| registered | columns | copod | 0.83 [0.78, 0.88] | 0.70 [0.65, 0.74] |
| registered | columns | ecod | 0.84 [0.79, 0.89] | 0.72 [0.67, 0.77] |
| registered | columns | hbos | 0.68 [0.63, 0.73] | 0.58 [0.56, 0.61] |
| registered | columns | iforest | 0.75 [0.70, 0.80] | 0.60 [0.57, 0.62] |
| registered | rows | lof | 0.95 [0.91, 0.97] | 0.85 [0.77, 0.91] |
| registered | skew | copod | 0.80 [0.75, 0.85] | 0.69 [0.64, 0.75] |
| registered | skew | ecod | 0.83 [0.78, 0.88] | 0.69 [0.64, 0.75] |
| registered | skew | knn | 0.97 [0.96, 0.98] | 0.84 [0.79, 0.89] |
| registered | skew | lof | 0.97 [0.96, 0.98] | 0.79 [0.71, 0.87] |
| registered | skew | pca | 0.90 [0.84, 0.95] | 0.75 [0.68, 0.82] |
| registered | skew | zscore | 0.95 [0.93, 0.97] | 0.71 [0.64, 0.78] |
| scale | cardinality | copod | 0.81 [0.77, 0.86] | 0.70 [0.65, 0.76] |
| scale | cardinality | ecod | 0.86 [0.82, 0.89] | 0.70 [0.64, 0.75] |
| scale | cardinality | knn | 0.97 [0.95, 0.98] | 0.87 [0.81, 0.92] |
| scale | cardinality | zscore | 0.92 [0.87, 0.95] | 0.81 [0.75, 0.87] |
| scale | columns | copod | 0.85 [0.81, 0.88] | 0.68 [0.63, 0.73] |
| scale | columns | ecod | 0.85 [0.81, 0.89] | 0.70 [0.65, 0.75] |
| scale | columns | hbos | 0.70 [0.65, 0.75] | 0.58 [0.55, 0.61] |
| scale | columns | iforest | 0.74 [0.69, 0.79] | 0.58 [0.55, 0.60] |
| scale | rows | lof | 0.94 [0.91, 0.97] | 0.83 [0.74, 0.90] |
| scale | skew | copod | 0.79 [0.74, 0.84] | 0.68 [0.63, 0.73] |
| scale | skew | ecod | 0.82 [0.78, 0.87] | 0.70 [0.65, 0.75] |
| scale | skew | knn | 0.95 [0.94, 0.97] | 0.84 [0.79, 0.90] |
| scale | skew | lof | 0.95 [0.94, 0.97] | 0.81 [0.73, 0.88] |
| scale | skew | zscore | 0.92 [0.90, 0.94] | 0.75 [0.68, 0.82] |
| shift | cardinality | ecod | 0.84 [0.79, 0.87] | 0.70 [0.66, 0.74] |
| shift | columns | copod | 0.85 [0.82, 0.88] | 0.68 [0.64, 0.73] |
| shift | columns | ecod | 0.85 [0.82, 0.88] | 0.70 [0.65, 0.74] |
| shift | columns | hbos | 0.70 [0.65, 0.75] | 0.58 [0.55, 0.61] |
| shift | columns | iforest | 0.76 [0.71, 0.82] | 0.58 [0.55, 0.60] |
| shift | columns | knn | 0.96 [0.95, 0.98] | 0.84 [0.79, 0.88] |
| shift | dependence | hbos | 0.57 [0.53, 0.61] | 0.65 [0.61, 0.69] |
| shift | dependence | knn | 0.81 [0.76, 0.86] | 0.96 [0.95, 0.97] |
| shift | dependence | lof | 0.77 [0.71, 0.83] | 0.95 [0.92, 0.97] |
| shift | dependence | pca | 0.75 [0.69, 0.81] | 0.89 [0.83, 0.93] |
| shift | dependence | zscore | 0.72 [0.68, 0.77] | 0.82 [0.78, 0.86] |
| shift | numeric_share | copod | 0.84 [0.80, 0.88] | 0.73 [0.69, 0.76] |
| shift | numeric_share | ecod | 0.86 [0.82, 0.89] | 0.74 [0.70, 0.77] |
| shift | numeric_share | knn | 0.96 [0.94, 0.97] | 0.91 [0.89, 0.94] |
| shift | skew | zscore | 0.83 [0.81, 0.85] | 0.74 [0.69, 0.79] |

## Configuration (paired change in ROC area against the default)

| Method | Variant | Clusters | Change |
|---|---|---|---|
| autoencoder | lean | 16 | -0.037 [-0.049, -0.025] |
| autoencoder | tuned | 16 | -0.018 [-0.036, -0.003] |
| deep_svdd | lean | 16 | -0.056 [-0.089, -0.027] |
| deep_svdd | tuned | 16 | -0.066 [-0.105, -0.028] |
| hbos | extended | 25 | -0.002 [-0.009, +0.004] |
| hbos | tuned | 25 | -0.006 [-0.015, +0.001] |
| iforest | extended | 25 | +0.057 [+0.038, +0.076] |
| iforest | tuned | 25 | +0.055 [+0.038, +0.071] |
| knn | extended | 25 | +0.007 [+0.001, +0.013] |
| knn | tuned | 25 | +0.004 [-0.002, +0.010] |
| lof | extended | 25 | -0.013 [-0.022, -0.004] |
| lof | tuned | 24 | -0.010 [-0.018, -0.002] |
| lunar | lean | 16 | -0.026 [-0.034, -0.018] |
| lunar | tuned | 16 | -0.026 [-0.034, -0.017] |
| vae | lean | 16 | -0.036 [-0.045, -0.025] |
| vae | tuned | 16 | -0.005 [-0.016, +0.004] |

## Selection from label-free descriptors

Leave one curator out, 60 clusters, 14 curators, 10 neighbours. Regret is the ROC area lost against the best method on each cluster.

| Policy | Regret |
|---|---|
| selector | 0.026 [0.014, 0.041] |
| single_best | 0.019 [0.013, 0.025] |
| random | 0.147 [0.137, 0.157] |
| fixed:zscore | 0.102 [0.077, 0.128] |
| fixed:iqr | 0.126 [0.103, 0.149] |
| fixed:iforest | 0.274 [0.247, 0.302] |
| fixed:ecod | 0.156 [0.135, 0.178] |
| fixed:copod | 0.172 [0.150, 0.195] |
| fixed:hbos | 0.314 [0.292, 0.336] |
| fixed:pca | 0.098 [0.072, 0.128] |
| fixed:lof | 0.062 [0.030, 0.098] |
| fixed:knn | 0.019 [0.013, 0.025] |

Selector minus single best: +0.0068 [-0.0027, +0.0218]. The selector does not improve on always using k-nearest neighbours; the learned-model and ensemble stages of the design are not justified by this result.

## Coverage limits

Clusters share curators (largest share in the breadth map 42%); independence of later OpenML tables is assumed, not shown; methods are compared only where all have a value, so the neural subset drops most clusters; no temporal, relational or natural data enter these maps.
