# Execution runbook for authorized runs (prepared 2026-12-02; nothing here is an authorization)

Every command below exists today. The freeze is active, so only the first block can run now.

## Allowed now (no benchmark data fitting)

```
make env                                         # locked uv environment, Python 3.11.17 and pandas 3.0.6
source .venv/bin/activate
python research/protocol_engine.py synthetic-check --seed 0      # all five protocols on synthetic fixtures
python research/protocol_engine.py plan --protocol P-NEST --units 1000   # partition plan, no data
python research/unit_dry_run.py --output /tmp/unit_dry_run.json  # read-only structural pass over the real views
python research/corpus_utilization.py                            # rebuilds verification/utilization_ledger.*
python research/pilot_panel_design.py --output /tmp/pilot_panel_alternatives.json
python research/detector_applicability.py --output /tmp/detector_applicability.json
```

## Executor (implemented in `research/unit_executor.py`)

`protocol_engine.py run ...` now delegates to `unit_executor.py --mode real`; a refused request exits 2 with the reason on stderr, never a silent success.

```
# synthetic software validation: no authorization, never a scientific result
python research/unit_executor.py --protocol P-TS --detector zscore --output experiments/results/engine_runs
python research/unit_executor.py --protocol P-NEST --detector rule_baseline --seed 3 --faults 2 --budget 0.15
# real run (refused while the freeze holds): one group per invocation, schedule groups sequentially
python research/unit_executor.py --mode real --protocol P-TAB --detector iforest --purpose pilot \
  --study <study-id> --groups <group> --category <C1..C6> --authorization <file> \
  --evidence verification/evidence/dataset_registry_v2 --views data/experimental --output <dir>
```

Detectors: `rule_baseline` (P-TAB, P-SEQ, P-REL, P-NEST), `zscore`, `iqr`, `iforest`, `hbos`, `ecod`, `copod`, `pca`, `knn`, `lof`.
Purposes: `pilot`, `confirmatory`, `exploratory`, `descriptive`, `sensitivity`, `batch`. Each run directory
`<output>/<config-sha256[:16]>/` holds `config.json`, `scores.csv`, `ground_truth.json`, `ledger_event.json` and, written last,
`result.json` (its presence marks completion; a rerun with the same configuration is skipped and returns it with
`resumed: true`). A failed run writes `failure.json` and exits non-zero. Runtime seconds and peak RSS are recorded.

Gate for a real run, checked before any registered view is opened: the freeze must be lifted, the protocol's unit must be in
`APPROVED_UNITS` (D-13), and the authorization JSON must name the protocol, unit, every group, the study, the purpose, the
detector and the configuration digest (`config_sha256`, the SHA-256 of the sorted-key JSON of the run configuration):

```
{"protocol": "P-TAB", "unit": "row", "groups": ["..."], "study": "...", "purpose": "pilot",
 "detectors": ["iforest"], "config_sha256": "<digest>"}
```

Real views are digest-checked against `experimental_views.json`, ground-truth-named columns are never read, and at most
200,000 rows or documents are loaded per group. Loaders canonicalize each view into the protocol shape (P-TAB table,
P-TS wide numeric series sorted by the parsed time axis, P-SEQ case/event traces chosen by a cardinality heuristic, P-REL
first single-column declared foreign key, P-NEST the most common nested path); the S03 amendment (D-13) must approve
these choices before they are used scientifically.

## Known limits

The executor loads one group per run and does not log to MLflow. It does not enforce an OS memory cap beyond the row bound
(use `ulimit -v` or run sequentially). Seeds come from `--seed`; the owner's recorded seed (D-11) must be passed, never
generated at run time. The temporal-batch pathway keeps its own registered pipeline.

## Order after approvals

1. D-14 and D-17 recorded, then the owner seed (D-11) recorded once.
2. Select the pilot panel from `pilot_panel_design.py` with that seed; commit the panel before any run.
3. Run the pilot per protocol with the authorization file above; keep all raw artifacts, including failures.
4. Analyse variance and dependence; compute the confirmatory size with the D-04 rule; wait for D-15.
5. Separately authorized exploratory, descriptive and sensitivity cohorts follow their own authorization files.
6. Rebuild `utilization_ledger`, `publication_facts`, then the Paper and slides.
