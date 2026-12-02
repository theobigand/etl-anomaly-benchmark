# Execution runbook for authorized runs (prepared 2026-12-02; nothing here is an authorization)

Every command below exists today. The freeze is active, so only the first block can run now.

## Allowed now (no benchmark data fitting)

```
conda activate etl-benchmark                       # pandas 3.0.6, Python 3.11; never the drifted .venv for views
python research/protocol_engine.py synthetic-check --seed 0      # all five protocols on synthetic fixtures
python research/protocol_engine.py plan --protocol P-NEST --units 1000   # partition plan, no data
python research/unit_dry_run.py --output /tmp/unit_dry_run.json  # read-only structural pass over the real views
python research/corpus_utilization.py                            # rebuilds verification/utilization_ledger.*
python research/pilot_panel_design.py --output /tmp/pilot_panel_alternatives.json
python research/detector_applicability.py --output /tmp/detector_applicability.json
```

## Gate that a real run must pass

`protocol_engine.py run --protocol <P> --authorization <file> --groups <ids...>` calls `check_unit_authorization`. It
refuses while `SCIENTIFIC_FREEZE_ACTIVE` is true, while the protocol's unit is not in `APPROVED_UNITS` (D-13), and when
the authorization JSON does not name the same protocol, unit and every group. The authorization file is
`{"protocol": "P-TAB", "unit": "row", "groups": ["..."]}` written by the owner after D-14 and D-17.

## Known gap (tracked, not hidden)

After the gate passes, `run` returns 0 and executes nothing: there is no executor that loads a real view, injects faults,
fits detectors on the train partition, scores the test partition and writes artifacts. `evaluate_synthetic` is the only
evaluation path and it runs on synthetic fixtures. Building that executor (per-protocol view loading from
`data/experimental/<view>`, seeded injection from `research/fault_protocols.py`, detector selection from
`detector_applicability.json`, checkpointed per-group result files, MLflow logging, resource limits for a 16 GB machine)
is the first engineering step after D-13 and can be validated on synthetic fixtures before the freeze lifts. Required
properties: one group at a time, results written to `experiments/results/<run>/<group>.json` and skipped on rerun,
`ulimit`/memory cap per group, deterministic seeds from the owner's recorded seed, no outcome-based selection.

## Order after approvals

1. D-14 and D-17 recorded, then the owner seed (D-11) recorded once.
2. Select the pilot panel from `pilot_panel_design.py` with that seed; commit the panel before any run.
3. Run the pilot per protocol with the authorization file above; keep all raw artifacts, including failures.
4. Analyse variance and dependence; compute the confirmatory size with the D-04 rule; wait for D-15.
5. Separately authorized exploratory, descriptive and sensitivity cohorts follow their own authorization files.
6. Rebuild `utilization_ledger`, `publication_facts`, then the paper, slides and Thesis Explorer.
