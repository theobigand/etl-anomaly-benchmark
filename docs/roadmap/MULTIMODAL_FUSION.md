# Multimodal operational fusion comparison (#180)

`research/multimodal_fusion.py` compares five modality configurations on identical chronological train/validation/test splits of Corpus v2 (`research/operational_corpus.py`, version `2.0.0`, 960 episodes; `train=553`, `val=205`, `test=202`, zero leakage findings). Every modality configuration enforces strict feature-family isolation via `TASK_FEATURE_ALLOWLISTS` in `research/leakage.py` (verified with bit-for-bit cross-modality perturbation invariance tests in `research/tests/test_multimodal_fusion.py`).

**Evidence status:** exploratory synthetic evaluation (`docs/thesis-remediation/evidence/multimodal-fusion-2026-11-29/fusion_evaluation.json`). Not real-world production telemetry and not a scientific benchmark claim.

## Five modality configurations

1. `data_only`: `data_quality` signals only (null rate, duplicate keys, schema drift, freshness lag, row-count ratio, GX failure flags).
2. `logs_only`: `logs_structured` and `logs_text` (train-fitted TF-IDF + template counts, severity counts).
3. `metrics_traces`: `metrics` and `traces` (CPU, memory, I/O wait, duration, error-span counts, latency ratios, retry counts).
4. `all_telemetry`: `logs_structured`, `logs_text`, `metrics`, `traces` (all operational telemetry, excluding data-quality checks).
5. `hybrid`: `data_quality`, `logs_structured`, `logs_text`, `metrics`, `traces` (full multimodal fusion).

Three fusion strategies are evaluated per configuration, with alert thresholds calibrated on the validation split at a 5% validation false-positive budget (`alert_budget_val_fpr: 0.05`):

* `calibrated_score_mean`: mean of modality-level validation-calibrated anomaly scores.
* `rule_or`: logical union of per-modality calibrated alerts.
* `logistic_stacking`: train-fitted L2 logistic meta-learner over per-modality out-of-fold scores.

## Held-out test comparison (`calibrated_score_mean`)

| Configuration | Recall | Precision | F1 | AUPRC | False alerts / 100 | Coverage | Mean latency (s) | Fit (ms) | Silent DQ recall | Transform recall | Infra/ops recall | Complex recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `data_only` | 0.4275 | 0.9219 | 0.5842 | 0.8476 | 7.81 | 1.0000 | 11.21 | 0.2 | 1.0000 | 1.0000 | 0.0952 | 0.1458 |
| `logs_only` | 0.8043 | 0.7603 | 0.7817 | 0.9139 | 54.69 | 0.9109 | 8.36 | 103.0 | 0.5278 | 0.9167 | 0.9048 | 0.8958 |
| `metrics_traces` | 0.7246 | 1.0000 | 0.8403 | 0.9128 | 0.00 | 1.0000 | 7.95 | 0.2 | 0.0000 | 1.0000 | 0.9524 | 1.0000 |
| `all_telemetry` | 0.8768 | 0.7756 | 0.8231 | 0.9316 | 54.69 | 1.0000 | 8.27 | 101.1 | 0.5278 | 1.0000 | 1.0000 | 1.0000 |
| `hybrid` | 1.0000 | 0.7931 | 0.8846 | 0.9918 | 56.25 | 1.0000 | 8.87 | 103.0 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |

### Strategy comparison on `hybrid`

| Strategy | Recall | Precision | F1 | AUPRC | False alerts / 100 |
|---|---:|---:|---:|---:|---:|
| `calibrated_score_mean` | 1.0000 | 0.7931 | 0.8846 | 0.9918 | 56.25 |
| `rule_or` | 1.0000 | 0.8070 | 0.8932 | 0.9864 | 51.56 |
| `logistic_stacking` | 1.0000 | 0.7977 | 0.8875 | 1.0000 | 54.69 |

## Key findings and negative trade-offs

1. **Modality complementarity is structural, not cosmetic.** `metrics_traces` achieves `1.0000` precision and `0.00` false alerts per 100 non-incident runs, yet has `0.0000` recall on silent data-quality corruption (`silent_data_quality`). Conversely, `data_only` achieves `1.0000` recall on silent data-quality and transform faults, yet misses almost all infrastructure faults (`0.0952` infra/ops recall, `0.1458` complex multi-stage recall).
2. **Unseen log phrasing templates drive false-alert drift.** Any configuration that includes `logs_text` (`logs_only`, `all_telemetry`, `hybrid`) holds `6.25` false alerts per 100 runs on the validation split, but jumps to `51.56` to `56.25` false alerts per 100 runs on the held-out test split because test episodes introduce unseen benign phrasing templates. The apparent `0.5278` silent-DQ recall of `logs_only` and `all_telemetry` is an artifact of that same elevated false-alarm rate on nominal INFO logs, not true silent-DQ sensitivity.
3. **Ablation cost of dropping each channel from `hybrid` (`calibrated_score_mean`).** Dropping data quality (`all_telemetry`) cuts recall by `-0.1232` (`-0.0615` F1). Dropping telemetry (`data_only`) cuts recall by `-0.5725` (`-0.3004` F1) while reducing false alerts by `-48.44 / 100`. Dropping logs and data quality (`metrics_traces`) cuts recall by `-0.2754` (`-0.0443` F1) while eliminating false alerts (`-56.25 / 100`).
4. **Missing-modality sensitivity.** On the 30 held-out test episodes with dropped log or span records, `hybrid` maintains `1.0000` recall (matching `1.0000` on the 172 complete test episodes), whereas `logs_only` drops to `0.9109` overall coverage.

## Reproducibility

* Reproduce with `.venv/bin/python research/multimodal_fusion.py --output docs/thesis-remediation/evidence/multimodal-fusion-2026-11-29/fusion_evaluation.json`.
* Isolation, leakage, ablation, and missing-modality tests live in `research/tests/test_multimodal_fusion.py`.
