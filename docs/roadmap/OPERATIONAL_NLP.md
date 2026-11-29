# Operational NLP on pipeline logs without LLMs (#172)

`research/operational_nlp.py` evaluates classical, local, reproducible text representations on the expanded multimodal synthetic operational corpus (`research/operational_corpus.py`, version `2.0.0`, 960 episodes across 20 fault and complex regimes plus normal and benign-warning runs). No LLM, generative model, or external API is used (`uses_llm_or_external_api: false`). All vectorizers, template miners, and classifiers are fit strictly on the chronological training split (`train=553`, `val=205`, `test=202`, zero leakage findings).

**Evidence status:** exploratory synthetic evaluation (`docs/thesis-remediation/evidence/operational-nlp-2026-11-29/nlp_evaluation.json`). Not real-world production telemetry and not part of the frozen scientific detector benchmark.

## Preprocessing and leak prevention

* Multiline log records and Python/SQL/JVM stack traces are normalized into per-episode text documents while preserving error codes, exception names, and structural tokens, stripping volatile identifiers (timestamps, UUIDs, run hashes, memory addresses, numeric counters).
* `research/leakage.py` audits all eight leakage classes (`ground_truth`, `run_name`, `path`, `duplicate`, `window`, `related_source`, `repeated_realization`, `preprocessing`) before any model fits.
* Silent data-quality faults (`silent_null_injection`, `duplicate_key_injection`, `value_drift`, `stale_upstream_partition`, `partial_load_truncation`) deliberately emit identical nominal INFO logs to normal runs so text models cannot shortcut silent corruption.

## Fault-family classification (held-out chronological test, n=202)

| Model | Val macro-F1 | Test accuracy | Test macro-F1 | Test weighted-F1 | Fit (ms) | Predict (ms) | Notes |
|---|---:|---:|---:|---:|---:|---:|---|
| `majority_baseline` | 0.0161 | 0.2178 | 0.0163 | 0.0779 | 0.0 | 0.001 | Constant majority class |
| `keyword_rule_baseline` | 0.4206 | 0.5891 | 0.4908 | 0.4972 | 0.0 | 1.358 | Hand-written token rules |
| `template_frequency_baseline` | 0.6755 | 0.4505 | 0.4346 | 0.4134 | 9.0 | 2.926 | Train-only `log_templates.Miner` (33 templates) + linear model |
| `tfidf_word_logreg` | 0.6755 | 0.5099 | 0.4938 | 0.4561 | 45.7 | 3.349 | Word 1-2 grams (1,350 vocab), L2 logistic regression |
| `tfidf_word_linsvc` | 0.6619 | 0.4208 | 0.4207 | 0.3928 | 27.8 | 3.163 | Word 1-2 grams (1,350 vocab), linear SVM |
| `tfidf_char_logreg` | 0.6619 | 0.4208 | 0.4235 | 0.3933 | 144.9 | 19.192 | Char_wb 3-5 grams (3,000 vocab), L2 logistic regression |

### Seen vs. unseen template generalization

Corpus v2 intentionally shifts log phrasing templates in the held-out test split (`seen_templates: n=89`, `unseen_templates: n=113`) to expose brittle surface-form memorization:

| Split slice | Episodes | `tfidf_word_logreg` acc / macro-F1 | `tfidf_char_logreg` acc / macro-F1 |
|---|---:|---:|---:|
| Seen phrasing templates | 89 | 0.7753 / 0.6946 | 0.7753 / 0.6946 |
| Unseen phrasing templates | 113 | 0.3009 / 0.1989 | 0.1416 / 0.1625 |

Both classical TF-IDF classifiers generalize well when test logs share training templates (`0.6946` macro-F1), but degrade steeply under phrasing shift (`0.1989` word, `0.1625` char). In addition, silent data-quality faults cannot be distinguished from normal runs using logs alone.

## Historical incident retrieval (query-excluded)

Cosine similarity over train-fitted TF-IDF representations retrieves past incidents from the training library (`library_size=361`) for each non-normal test incident query (`query_size=114`, `query_excluded: true`):

| Granularity | P@1 | P@3 | R@5 | MRR |
|---|---:|---:|---:|---:|
| Exact fault kind | 0.4825 | 0.4971 | 0.4947 | 0.5251 |
| Fault domain | 0.7544 | 0.7690 | 0.7596 | 0.7719 |

## Unsupervised incident clustering

Clustering over train-fitted TF-IDF vectors (`n_clusters=19`) is reported strictly as exploratory structure discovery (`clusters_are_not_verified_labels: true`). Clusters are never promoted to verified incident labels.

| Method | ARI | NMI | Homogeneity | Completeness | Silhouette |
|---|---:|---:|---:|---:|---:|
| `agglomerative` | 0.3306 | 0.6833 | 0.6638 | 0.7040 | 0.4589 |
| `minibatch_kmeans` | 0.3212 | 0.6809 | 0.6542 | 0.7098 | 0.4505 |

## Reproducibility and limits

* Reproduce by generating Corpus v2 (`scale=4`, seed `2026`) and running `.venv/bin/python research/operational_nlp.py --corpus <corpus_dir> --out docs/thesis-remediation/evidence/operational-nlp-2026-11-29/nlp_evaluation.json`.
* Unit and leak tests live in `research/tests/test_operational_nlp.py` and `research/tests/test_operational_corpus.py`.
* Classical TF-IDF models are fast (under 150 ms to fit, under 20 ms to score 202 episodes on one CPU), deterministic, and require zero external services, but remain sensitive to unseen wording templates and blind to silent data corruption.
