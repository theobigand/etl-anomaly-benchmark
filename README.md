# etl-anomaly-benchmark

![ci](https://github.com/theobigand/etl-anomaly-benchmark/actions/workflows/ci.yml/badge.svg)

Code and evidence for my master's thesis at ESILV, *Controlled Batch-Level and Protocol-Aware Data-Quality Fault Detection and Operational Observability in ETL-Style Data Loads*.

It asks when learned anomaly detectors find data-quality faults in ETL-style loads better than rules, for which kinds of faults, and at what cost. Faults are injected under fixed protocols, the unit of analysis is the group of related sources, and every result so far is **exploratory**: no confirmatory study has been run.

> Theo Bigand, ESILV M2 Data and AI, 2026-2027

## Publications

- **Manuscript (version-controlled, not a release):** [`paper/`](paper/) (IEEEtran), built PDF [`paper/main.pdf`](paper/main.pdf); numbers and tables are generated from the archived evidence (`paper/build.sh`, `make paper`).
- **Defence deck (version-controlled, not a release):** [`slides/`](slides/) (cobalt identity), runnable [`slides/deck.html`](slides/deck.html) and [`slides/deck.pdf`](slides/deck.pdf) (`make slides`, `make verify-slides`); technical companion deck [`slides/tech/`](slides/tech/).
- Build, maintenance and storage commands: [`docs/maintenance/THESIS_DELIVERABLES.md`](docs/maintenance/THESIS_DELIVERABLES.md). Tracking the manuscript and the deck is not a release, a DOI or a deployment.
<!-- corpus-state: written by tools/generate_reference.py -->
- **Corpus and evidence state (2026-12-24):** 235 registered dataset records (231 provenance units); exploratory studies have stored runs on 183 records (182 units) and, separately, on 25 newly acquired tables; 23 records are reserved, unexposed and never evaluated. No confirmatory study has been run. See [`docs/roadmap/EXPLORATORY_EVIDENCE_BASELINE_2026-12-24.md`](docs/roadmap/EXPLORATORY_EVIDENCE_BASELINE_2026-12-24.md).
<!-- /corpus-state -->

## Status

The manuscript, both decks and the engineering platform are built. The thesis is not submitted: the author's reading, the school's submission rules and the signed declarations remain.

- What the results do and do not support: the [manuscript](paper/main.pdf) and the [claim-to-evidence map](docs/roadmap/CLAIM_EVIDENCE_MAP_2026-12-24.md)
- Frozen list of studies and run counts: [exploratory evidence baseline](docs/roadmap/EXPLORATORY_EVIDENCE_BASELINE_2026-12-24.md)
- How to reproduce: [reproduction record](docs/roadmap/REPRODUCTION_2026-12-24.md)
- What is left: [remaining obligations](docs/roadmap/REMAINING_OBLIGATIONS_2026-12-24.md) and the open [issues](https://github.com/theobigand/etl-anomaly-benchmark/issues)

## Datasets

One logical catalog covers every dataset (`data/README.md`, `research/dataset_catalog.py`): the 152 UCI
and ADBench tables of the pool, the naturally labelled time series (SKAB, NAB), and the four historical
files. General comparisons rest on the pool and on independent sources, not on the three worked examples.
`cardio.csv` and `creditcard.csv` are duplicate representations of the pool tables `adbench:cardio` and
`adbench:fraud` (same rows, verified) and add no independent source. `water_quality.csv` is a supplementary
dataset outside the rare-anomaly regime. `synthetic.csv` is generated and is not a real-world source.
`python research/coverage_matrix.py` reports the populations without double counting.

## Install

```bash
make env
source .venv/bin/activate
```

`make env` uses uv's managed Python 3.11.17 and the committed `uv.lock`. It installs the package in editable mode, the development and mutation extras, and the research dependency group. The uv constraints preserve the observed scientific versions from the former `etl-benchmark` Conda environment, including PyTorch 2.14.1 and PyArrow 25.0.0. `environment.yml` and the platform-specific files under `verification/environment/` remain the immutable restoration record for earlier sealed results.

`research/` (acquisition and experimental views) needs `pyarrow>=21,<27` for parquet and feather files. It is declared in the `research` dependency group of `pyproject.toml`, outside `[project]`, because that table is part of the scientific fingerprint of the archived runs. `make env` installs the group automatically.

The research and operational warehouse (`make warehouse`, `docs/roadmap/WAREHOUSE.md`), its service levels
(`docs/roadmap/SLO.md`) and the project workflows with and without Airflow (`docs/roadmap/ORCHESTRATION.md`) read committed
facts, the project's own job records and synthetic data; they produce no scientific result.

The optional platform components (DuckDB, dbt, Airflow, MLflow, observability, Spark, PostgreSQL, Kafka) have their own environments and commands: `docs/architecture/GETTING_STARTED.md`. Ingestion connectors: `docs/roadmap/CONNECTORS.md`; processing engine comparison: `docs/roadmap/ENGINE_COMPARISON.md`; event transport: `docs/architecture/decisions/DR-0005-event-transport.md`; metrics, traces and the investigation path: `docs/roadmap/OBSERVABILITY_E2E.md`; operational model, incident diagnosis, console and MLflow: `docs/roadmap/AIOPS_SYSTEM.md`. Research governance (experiment vs. code-change DoR/DoD, audited verification layers, certification semantics, and continuous publication maintenance) is consolidated in `docs/thesis-remediation/GOVERNANCE_DOR_DOD.md`.

## Platform demonstration

```bash
platform/demo.sh env    # once
platform/demo.sh        # lists the stages: ingestion, warehouse, events, orchestration, observability, BI
```

Synthetic data only. Architecture: [`docs/architecture/PLATFORM.md`](docs/architecture/PLATFORM.md); technologies and where to inspect each: [`docs/reference/TECHNOLOGIES.md`](docs/reference/TECHNOLOGIES.md).

## Data

The Credit Card Fraud dataset (~150 MB) is not committed. Download it and drop the CSV in `data/`:

1. https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud
2. put `creditcard.csv` in `data/`

The synthetic dataset is generated locally (deterministic, not committed). The Water
Quality CSV is a small download, also not committed (see `data/README.md`).

```bash
make synthetic   # writes data/synthetic.csv from src/etl_benchmark/synthetic.py
```

## Usage

```bash
make help              # list every target
make pipeline          # ETL demo: run one detector through the pipeline
make aiops             # operational model, gates and incident records on synthetic data
make incident-drill    # injected faults on a real Kafka to PostgreSQL pipeline (needs Docker)
make benchmark         # Credit Card Fraud, 5 seeds, stratified split
make benchmark-water   # Water Quality
make benchmark-cardio  # fetch + benchmark the rare-anomaly Cardio dataset
make synthetic         # generate the per-anomaly-type dataset
make heatmap           # multi-seed per-type benchmark -> paper/figures/heatmap_synthetic.png
make curves            # precision-recall curves + Isolation Forest contamination sweep
make severity          # detection-rate versus injection-severity curves
make paper             # rebuild the manuscript from the archived evidence
make verify-slides     # layout, motion and accessibility checks on the defence deck
make test              # pytest
make lint              # ruff check + format check
make verify-fast       # offline tests, coverage and evidence
make verify-gate       # lint and governance tests (seconds)
make verify-affected   # only the tests the change can affect (docs/roadmap/CI.md)
make test-failed       # rerun the tests that failed last time
make verify-deep       # managed four-root mutation campaign with per-risk thresholds
make verify-faults     # deliberate defects on a temporary copy must fail a test
make verify-real       # all three research datasets must match the manifest
make verify-release    # certify the evidence required by verification/release_policy.json (local report, not an attestation)
make clean             # remove generated artifacts
```

The demo runs Z-score by default and accepts any registered detector:

```bash
python -m etl_benchmark --detector iqr
python -m etl_benchmark --detector isolation_forest
```

Registered detectors: `zscore`, `iqr`, `great_expectations`, `isolation_forest`, `lof`,
`ocsvm`, `ecod`, `copod`, `hbos`, `knn`, `pca` (the default sweep), `drift` (time-aware, opt-in,
synthetic dataset only) and the opt-in neural ones `autoencoder`, `vae`, `deep_svdd`, `dif`, `ae1svm`, `lunar`.
The [comparable detector inventory](verification/detector_inventory.md) records the family,
implementation and version, input and preprocessing contract, training cap, score direction,
threshold and any protocol adaptation for the 17 row-level entries.

Every benchmark uses a 70/15/15 split (fit on train, metrics on the held-out
test set), repeats over the seeds in `config.BENCHMARK_SEEDS`, and reports mean ± std.
Real datasets are stratified by label; the synthetic dataset groups rows by
`customer_id` before stratification so copies cannot cross partitions. The ML
contamination is set to the train-set anomaly prevalence, a label-informed
operating-point choice. The real-data CLI also accepts
`--calibration fixed --fixed-contamination 0.02` as a label-free preset. This
setting is chosen before evaluation and does not use the training, validation
or test labels to set the flag threshold. It is a separate comparator: the
tables below retain the train-prevalence policy. The synthetic benchmark and
the main curves use that same baseline; the contamination sweep deliberately
varies the threshold on a fixed grid to show sensitivity, without choosing a
winner from the test scores. `AP` is average precision.

The fixed 0.02 comparator has now been run on the three example datasets with
the same seeds and splits. Its tables are archived in
`verification/evidence/fixed_benchmark_*.csv`. The value was fixed before
these runs, but after the baseline results were known; this is an exploratory
sensitivity check, not an independent confirmatory test. For Isolation
Forest, F1 changes from 0.203 to 0.102 on Credit Card Fraud, 0.618 to 0.406
on Cardio, and 0.512 to 0.023 on Water Quality. The score ranking and AP
do not change with the threshold.

The [verification protocol](verification/README.md) records current coverage,
the mutation campaign and the checks required before a thesis release. The
repository-wide verification status is currently **INCOMPLETE**.

```bash
python experiments/run_benchmark.py --dataset water_quality --seeds 42
python experiments/run_synthetic_benchmark.py --seeds 42 --rows 3000   # quick
```

## First study: three worked examples

These tables are the first study of the project, kept as archived. They do not summarise the thesis: the current results, over the whole corpus and with their limits, are in the [manuscript](paper/main.pdf). Mean over 5 seeds on the 15% held-out test split.

### Credit Card Fraud (283,726 rows, 0.167% fraud)

| Detector | Prec | Rec | F1 | ROC-AUC | AP | Flag % | detect |
|---|---|---|---|---|---|---|---|
| Z-score | 0.011 | 0.870 | 0.021 | 0.926 | 0.078 | 13.4 | 0.03 s |
| IQR | 0.003 | 0.966 | 0.007 | 0.911 | 0.018 | 48.6 | 0.12 s |
| Great Expectations | 0.037 | 0.676 | 0.070 | 0.830 | 0.182 | 3.1 | 1.26 s |
| Isolation Forest | 0.202 | 0.206 | 0.203 | 0.934 | 0.120 | 0.2 | 1.70 s |
| ECOD | 0.260 | 0.268 | 0.262 | 0.930 | 0.175 | 0.2 | 3.04 s |
| COPOD | 0.310 | 0.299 | 0.303 | 0.927 | 0.213 | 0.2 | 3.04 s |
| HBOS | 0.337 | 0.318 | 0.326 | 0.931 | 0.216 | 0.2 | 0.97 s |
| PCA | 0.139 | 0.132 | 0.135 | 0.831 | 0.105 | 0.2 | 0.70 s |
| Autoencoder | 0.083 | 0.141 | 0.103 | 0.892 | 0.066 | 0.3 | n/m |
| VAE | 0.162 | 0.237 | 0.191 | 0.929 | 0.142 | 0.2 | n/m |
| Deep SVDD | 0.261 | 0.546 | 0.346 | 0.918 | 0.289 | 0.4 | n/m |
| DIF | 0.287 | 0.355 | 0.317 | 0.922 | 0.242 | 0.2 | n/m |
| AE1SVM | 0.184 | 0.223 | 0.201 | 0.937 | 0.144 | 0.2 | n/m |
| LUNAR | 0.138 | 0.535 | 0.216 | 0.941 | 0.136 | 0.7 | n/m |

With contamination set to the prevalence, Isolation Forest flags only 0.17% of rows and
reaches a precision of 0.20 (the first usable operating point), at a recall of 0.21 and
with real seed variance (F1 = 0.20 ± 0.07). HBOS, COPOD and ECOD do better on this dataset
(F1 0.33, 0.30, 0.26) and Deep SVDD has the best F1 (0.35 ± 0.08). LOF, KNN and One-Class SVM
do not scale to 284k rows in the pipeline. `n/m`: the neural models were run in parallel, so their
times are not published; the cost study measures them alone.

### Cardio (1,831 raw rows; 1,822 after deduplication, 9.6% anomalies)

| Detector | Prec | Rec | F1 | ROC-AUC | AP | Flag % |
|---|---|---|---|---|---|---|
| Z-score | 0.49 | 0.81 | 0.61 | 0.93 | 0.61 | 16.6 |
| IQR | 0.21 | 0.90 | 0.33 | 0.78 | 0.30 | 43.4 |
| Great Expectations | 0.50 | 0.21 | 0.29 | 0.59 | 0.19 | 4.6 |
| Isolation Forest | 0.64 | 0.61 | 0.62 | 0.94 | 0.70 | 9.9 |
| LOF | 0.25 | 0.27 | 0.26 | 0.62 | 0.24 | 10.7 |
| One-Class SVM | 0.56 | 0.61 | 0.58 | 0.94 | 0.63 | 10.7 |
| ECOD | 0.57 | 0.59 | 0.57 | 0.95 | 0.69 | 10.2 |
| COPOD | 0.61 | 0.61 | 0.60 | 0.93 | 0.69 | 9.9 |
| HBOS | 0.52 | 0.52 | 0.51 | 0.86 | 0.57 | 10.2 |
| KNN | 0.40 | 0.47 | 0.43 | 0.78 | 0.47 | 11.7 |
| PCA | 0.33 | 0.39 | 0.36 | 0.73 | 0.37 | 11.4 |
| Autoencoder | 0.32 | 0.38 | 0.35 | 0.74 | 0.35 | 11.7 |
| VAE | 0.41 | 0.46 | 0.43 | 0.87 | 0.45 | 11.2 |
| Deep SVDD | 0.26 | 0.41 | 0.32 | 0.69 | 0.29 | 15.8 |
| DIF | 0.53 | 0.69 | 0.59 | 0.94 | 0.67 | 13.1 |
| AE1SVM | 0.58 | 0.64 | 0.61 | 0.94 | 0.64 | 10.9 |
| LUNAR | 0.41 | 0.39 | 0.29 | 0.65 | 0.33 | 18.8 |

When the anomalies are genuinely rare and distributionally distinct, the unsupervised
detectors work: Isolation Forest reaches F1 ≈ 0.62 and AP ≈ 0.70. This is the
counterpoint to Credit Card Fraud (0.17% mixed-defect label) and Water Quality (61%
majority target).

### Synthetic dataset, mean recall by anomaly type

| Method | missing | duplicate | univ. outlier | multiv. outlier | drift | invalid fmt |
|---|---|---|---|---|---|---|
| Z-score | 0.00 | 0.00 | 0.93 | 0.00 | 0.00 | 0.24 |
| IQR | 0.05 | 0.04 | 0.99 | 0.04 | 0.25 | 1.00 |
| Great Expectations | 1.00 | 0.00 | 0.21 | 0.00 | 0.00 | 0.00 |
| Isolation Forest | 0.09 | 0.11 | 0.99 | 0.89 | 0.33 | 0.60 |
| LOF | 0.28 | 0.16 | 0.70 | 0.21 | 0.50 | 0.67 |
| One-Class SVM | 0.07 | 0.10 | 1.00 | 0.90 | 0.29 | 0.54 |
| ECOD | 0.10 | 0.13 | 0.68 | 0.52 | 0.26 | 0.36 |
| COPOD | 0.09 | 0.13 | 0.89 | 0.51 | 0.34 | 0.30 |
| HBOS | 0.00 | 0.00 | 0.90 | 0.00 | 0.00 | 0.32 |
| KNN | 0.09 | 0.10 | 1.00 | 0.39 | 0.41 | 0.81 |
| PCA | 0.10 | 0.12 | 1.00 | 0.48 | 0.23 | 0.58 |
| Autoencoder | 0.12 | 0.10 | 0.81 | 0.83 | 0.29 | 0.53 |
| VAE | 0.07 | 0.11 | 0.99 | 0.92 | 0.30 | 0.66 |
| Deep SVDD | 0.19 | 0.18 | 0.33 | 0.13 | 0.16 | 0.32 |
| DIF | 0.09 | 0.07 | 1.00 | 1.00 | 0.33 | 1.00 |
| AE1SVM | 0.09 | 0.11 | 0.97 | 0.79 | 0.26 | 0.59 |
| LUNAR | 0.44 | 0.39 | 1.00 | 0.63 | 0.65 | 0.90 |
| LSTM autoencoder | 0.08 | 0.09 | 0.97 | 0.68 | 0.25 | 0.53 |
| drift | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| transform dedup | 0.00 | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 |

The PCA row rests on a full-rank reconstruction (the 95 % variance rule keeps all six components), so its scores are rounding noise and the row depends on the linear-algebra back end: these values match a NumPy build linked to the reference BLAS, while a wheel linked to Accelerate gives 0.35 instead of 0.48 on multivariate outliers (`docs/thesis-remediation/PCA_REPRODUCIBILITY_2026-11-12.md`).

Per-type precision (clean rows as the only negatives) is also reported: Z-score has
precision 1.00 on its two columns, Great Expectations 0.94 on missing values, while
Isolation Forest catches 89% of multivariate outliers at only 0.23 precision. The
row-level `drift` detector scores 0 throughout the tested severity sweep; IQR,
Isolation Forest and One-Class SVM respond more as the shift grows. `make curves`
draws the precision-recall curves and the contamination sweep.

### Water Quality (3,276 rows, 61% "not potable")

Every ROC-AUC is 0.45–0.51 and every AP sits at the 0.61 base rate: the target class
is common, not rare, so the unsupervised detectors are at chance. A useful negative
result, and it exercises the pipeline on real missing data.

## Layout

Besides the package below: `research/` holds the studies and their executor, `verification/` the registrations, reports and archived evidence, `contracts/` the shared data contracts, `platform/` the optional services, and `docs/` the roadmap and architecture records. The pipeline is split into reusable stages. The demo (`make pipeline`) and the benchmark (`make benchmark`) share them: the benchmark sends each detector through the same `detect()` stage, which is what lets it measure latency on the real pipeline path.

```
etl-anomaly-benchmark/
├── pyproject.toml            # metadata and deps (PEP 621)
├── environment.yml           # historical Conda restoration recipe
├── uv.lock                   # active project environment lock
├── Makefile                  # shortcuts
├── src/
│   └── etl_benchmark/        # main package (src layout)
│       ├── __main__.py       # python -m etl_benchmark (demo)
│       ├── config.py         # paths and default thresholds
│       ├── logging_setup.py
│       ├── extract.py        # extract stage (read_csv)
│       ├── transform.py      # transform stage (dedup)
│       ├── load.py           # load stage (write_csv)
│       ├── pipeline.py       # composable stages + detect() + run_pipeline()
│       ├── split.py          # stratified train/val/test split
│       ├── registry.py       # detector registry + contamination handling
│       ├── datasets.py       # real-dataset specs (Credit Card, Cardio, Water Quality)
│       ├── synthetic.py      # per-anomaly-type dataset generator (severity knob)
│       └── quality/
│           ├── base.py       # Detector ABC (fit/predict/score)
│           ├── rules.py      # ZScoreDetector, IQRDetector
│           ├── gx.py         # GreatExpectationsDetector
│           ├── ml.py         # Isolation Forest, LOF, OC-SVM, ECOD, COPOD, HBOS, KNN, PCA (PyOD)
│           ├── deep.py       # VAE, Deep SVDD, DIF, AE1SVM, LUNAR (PyTorch, imported on fit)
│           ├── _torch_models.py # PyOD neural models with scores that depend on the fit rows only
│           ├── autoencoder.py # AutoencoderDetector (CPU reconstruction error, opt-in)
│           ├── drift.py      # TemporalDriftDetector (time-aware)
│           ├── window_drift.py # WindowDriftMonitor (chronological windows)
│           └── windows.py    # causal sliding windows for sequence models
├── experiments/
│   ├── run_benchmark.py           # real-dataset benchmark (--dataset)
│   ├── fetch_cardio.py            # download data/cardio.csv
│   ├── generate_synthetic.py      # write data/synthetic.csv
│   ├── run_synthetic_benchmark.py # multi-seed per-type + heatmap
│   ├── run_curves.py              # precision-recall curves + contamination sweep
│   └── run_severity.py            # detection-vs-severity curves
├── .github/workflows/ci.yml       # checks, test shards, fault injection (docs/roadmap/CI.md)
├── slides/                   # living thesis presentation (HTML + PDF), rules in the repository instructions
├── tests/                    # pytest
├── data/                     # raw datasets (gitignored)
├── experiments/results/      # generated output (gitignored)
└── paper/                    # LaTeX IEEE paper + figures/
```

## Adding a detector

Every detector subclasses `etl_benchmark.quality.base.Detector` and implements `fit` and `predict`. The `score` method returns a continuous anomaly score (higher means more anomalous); it has a binary default, and you override it when a graded score is available so ROC-AUC and AP mean something.

```python
from etl_benchmark.quality.base import Detector


class MyDetector(Detector):
    name = "my_detector"

    def fit(self, df):
        # learn parameters
        return self

    def predict(self, df):
        # boolean Series, True where anomalous
        ...

    def score(self, df):  # optional
        # continuous score Series
        ...
```

Then add one line to `src/etl_benchmark/registry.py`, and both the demo and the benchmark pick it up. The PyOD wrappers (`quality/ml.py`) follow this interface through a small `PyODDetector` base; `AutoencoderDetector` reuses that base, and the LSTM-AE will do the same through `quality/windows.py`. A detector listed in the registry is checked by `tests/test_registry_contract.py`, so a new one cannot be added without passing the common fit / predict / score and leakage checks. Learned models stay opt-in (`DEEP_NAMES`) until `verification/deep_models.md` is satisfied. A PyOD neural model goes through `TorchDetector` in `quality/deep.py`, which fixes the seed and the arguments the protocol needs; if PyOD's scoring depends on the other scored rows (as it did for ECOD, COPOD, DIF and the VAE), a subclass in `quality/_torch_models.py` or a model in `quality/ml.py` fixes it, and the batch-independence contract test must pass.

## License

MIT (to add before any publication).
