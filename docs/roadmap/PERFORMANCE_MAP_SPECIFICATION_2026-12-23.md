# Performance maps: descriptor and aggregation specification (registered 2026-12-23, before any map value was computed)

**Status: exploratory and post-hoc.** Every outcome used here already existed; registering the descriptors now does not make the analysis confirmatory. Only coverage counts (which methods ran on which clusters) were read before this text. Issue #312.

## Data

The evidence ledger (`tools/evidence_ledger.py`): stored runs on tabular units (P-TAB), superseded pilot runs excluded, clean training rows, registered injected count, intended labels, registered split profile. Injected faults only; natural and measurement evidence never enter these maps.

## Metric

ROC area from the stored scores. It does not depend on the alert budget or on the share of faulty rows, so studies with different budgets are comparable. A second reading is ROC area minus the mean of the compared methods in the same cluster and mechanism (relative standing). Recall is not mapped: it depends on budgets and counts.

## Aggregation

Runs of one (cluster, mechanism, method) are averaged first (seeds, studies, severities of one mechanism). Each cluster then counts once. Failed runs have no score: a method is compared only on clusters where every method of its comparison has a value, and the number of clusters dropped is reported. Intervals: 90% bootstrap over clusters. A cell needs at least 8 clusters in the breadth map; the mechanism map shows its 5 or 6 clusters and no intervals narrower than that basis justifies.

## Maps

1. **Breadth:** mechanisms `registered` (factor 10 on the first numeric column), `scale`, `shift`; methods z-score, IQR, isolation forest, ECOD, COPOD, HBOS, PCA, LOF, k-nearest neighbours at registered settings; split by each dataset descriptor.
2. **Neural subset:** the same mechanisms on the clusters that also have the autoencoder, DIF, AE1SVM, VAE, Deep SVDD and LUNAR.
3. **Mechanism:** every injected mechanism with z-score-free learned detectors (isolation forest, k-nearest neighbours, autoencoder) and the two train-derived and generic rule sets, on the exposed tables of the mechanism studies.
4. **Configuration:** paired change of tuned, lean and extended variants against the default of the same method, cluster and mechanism.

The domain-oracle rules are left out: they read the clean table.

## Descriptors

Known at deployment without labels, computed on the training partition of each dataset:

| Name | Definition |
|---|---|
| rows | training rows |
| columns | columns |
| numeric share | numeric non-boolean columns / columns |
| missing share | missing cells / cells |
| cardinality | median over columns of distinct values / non-missing rows |
| zero share | zero cells / non-missing numeric cells |
| dependence | mean absolute Pearson correlation over pairs of non-constant numeric columns (at most 200 columns, 20,000 rows) |
| skew | median absolute skewness of numeric columns |

Each is split into thirds by the rank of its value over the mapped clusters. Not available at deployment, and therefore used only to label the maps: mechanism, severity, prevalence, contamination. Temporal structure is absent (independent rows). Experimental unit: row. Calibration: none (ranking metric). Training-size and tuning budgets: the registered settings, except in map 4.

## Dependence and limits

Clusters share curators; the curator count and the largest curator share are reported for every map. Later OpenML tables are treated as separate clusters, which is not shown. Coverage is unequal across methods and mechanisms. No test, no multiplicity adjustment, no winner is declared.
