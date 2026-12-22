# Adaptive detector selection: design and a small proof of concept (issues #322 and #346, registered 2026-12-23)

**Exploratory and post-hoc.** This design was written after the performance maps had been read; in particular it was already known that k-nearest neighbours leads the breadth map. Nothing here can be confirmatory.

## What is known at deployment

| Information | Available without labels | Use |
|---|---|---|
| Dataset descriptors of the training partition (the eight of the map specification) | yes | selector input |
| Detector applicability (column types, size floors, unit) | yes | filter before selection |
| Fit time and memory of a candidate on this data | yes, after fitting | budget constraint |
| Score distribution of fitted candidates, agreement between candidates | yes | future selector input; not used here |
| Fault mechanism, severity, prevalence | **no** | never a selector input; only to report regret by mechanism |
| Contamination of the training rows | not reliably | a risk to report, not an input |

## Decisions, baselines and protocol

- **Decision:** one method per dataset (selection), before any anomaly is known. Combinations and rule-then-model stages are later steps.
- **Baselines:** the single best method on the training side; each fixed method; a random method; the per-dataset best (oracle, unreachable).
- **Separation:** leave one curator out. A dataset and every dataset of its curator are never on both sides.
- **Regret:** ROC area of the oracle minus that of the chosen method, per cluster, averaged over the mechanisms; lower is better. Difference to the single-best baseline paired by cluster, 90% cluster bootstrap, also read per curator.
- **Failure and abstention:** a candidate that fails or is not applicable is removed before selection; a selector with fewer than five training neighbours falls back to the single best. No abstention in the proof of concept.
- **Computation:** the proof of concept uses stored results only.

## Proof of concept

Data: breadth-map clusters with all nine methods for all three mechanisms. Selector: the 10 nearest training clusters in the space of the eight descriptors (each scaled to ranks on the training side, missing values set to the middle), choose the method with the highest mean ROC area over those neighbours. No tuning of the number of neighbours.

**Success would mean** a regret lower than the single best with an interval excluding zero. Otherwise the finding is that these descriptors give no usable selection headroom on this corpus.

## Later stages, not implemented

1. Combinations: rank-average of stored scores for pairs chosen on the training side, compared with every component at the same alert budget.
2. Rule screening then learned detection: rows flagged by train-derived rules first, the remaining budget filled by a learned score; report incremental recall, false alerts and cost.
3. Label-free score diagnostics as selector inputs.
Each needs its own registration, unexposed sources for any claim, and a cost accounting.
