# Leakage prevention for operational evaluation (#177)

`research/leakage.py` splits operational telemetry by **unit**, never by log line. A unit is an injected incident (a
manifest record, with all its runs) or a background run that no incident touches, so every event of one incident lands on
one side.

| Split | Train | Test | Dropped |
|---|---|---|---|
| `chronological(units, cut, embargo)` | units that ended at or before `cut` | units that start after `cut + embargo` | straddling and embargoed units, named |
| `scenario_held_out(units, kinds)` | units of the other fault kinds | units of the held-out kinds | none |

`audit(split, units)` returns every finding and an empty list means clean: a unit or a run on both sides, an empty side, a
unit in neither side and not reported dropped, a test unit that does not start after every training unit ended
(chronological), a held-out kind that also appears in training, and a test unit of another kind (held-out).

`event_split` is the forbidden random split of events, kept only so the tests can show the audit catches it: it puts the
runs of one incident on both sides. Point-in-time features are checked separately by `OPERATIONAL_FEATURES.md`.

The leakage audit must pass before an operational detector is evaluated (`AIOPS_PROTOCOL.md`). Operational telemetry only;
no benchmark data is read.

## Eight-class multimodal leakage audit (Corpus v2)

For Corpus v2 (`research/operational_corpus.py`), `research/leakage.py` adds `TASK_FEATURE_ALLOWLISTS` (per-configuration modality allowlists enforced across `data_only`, `logs_only`, `metrics_traces`, `all_telemetry`, `hybrid`) and `audit_corpus_and_features(...)`, which checks all eight `#177` leakage classes:

1. `ground_truth`: forbidden label or scenario fields in detector-visible telemetry or feature matrices.
2. `run_name`: fault-kind tokens encoded inside run or episode identifiers.
3. `path`: fault-kind tokens encoded inside source or artifact file paths.
4. `duplicate`: identical episodes or runs placed across split boundaries.
5. `window`: chronological overlap or missing embargo between `train`, `val`, and `test`.
6. `related_source`: shared upstream/source incident chains split across `train` and `test`.
7. `repeated_realization`: identical realization group split across `train` and `test`.
8. `preprocessing`: post-cutoff (`available_at_ns > decision_ns`) features or non-train-only vocabulary/scaler fits.

Negative tests injecting a deliberate violation of each of the eight classes live in `research/tests/test_multimodal_fusion.py` and `research/tests/test_operational_corpus.py`.
