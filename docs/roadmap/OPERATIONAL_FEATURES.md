# Operational features with point-in-time correctness (#173)

`research/operational_features.py` turns the events of a detector view into one feature row per run as it was known at a
decision time `T`. Only events with a timestamp at or before `T` are read.

| Column | Role | Meaning |
|---|---|---|
| `run_key`, `decision_ns` | key | join identifiers; never predictors |
| `available_at_ns` | key | time of the latest event the row used; never after `decision_ns` |
| `attempts`, `failures`, `transient_failures` | feature | counts of this run's attempts and failed attempts up to `T` |
| `open`, `elapsed_s` | feature | no terminal event yet; seconds since the first event while open, else `None` |
| `seconds_since_failure`, `last_failure_class` | feature | `None` until the run has failed |
| `window_failures`, `window_runs_started` | feature | failures and starts over all attributed runs in the trailing window |

`FEATURES` is the list of predictor columns. An undefined feature is `None`, never zero, and events without a run id are
ignored rather than attributed.

## Leakage check

`leak_check(extract, events, T)` runs an extractor on the full history and on the history cut at `T`, and reports any row
that differs or whose `available_at_ns` is after `T`. The tests include a deliberately leaky extractor (it reads whether the
run eventually completed) and one that claims a late availability; both are caught. This is the point-in-time part of the
leakage framework; chronological and scenario-held-out splits are #177.
