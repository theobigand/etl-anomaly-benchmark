# Row-by-row streaming evaluation protocol on annotated telemetry (exploratory, registered 2026-12-23 before any run)

Datasets, labels, digests and evidence class as in `NATURAL_BATCH_PROTOCOL_2026-12-23.md`. IBM and MetroPT-3 only. Synthetic streaming evidence (`TEMPORAL_PILOT_PROTOCOL_2026-12-22.md`) stays separate.

- **Unit and arrival.** One interval row; rows arrive and are scored one at a time.
- **Scoring time.** As soon as the row's interval has closed; no later row is used.
- **Applicability.** Same detectors as the micro-batch protocol. A frozen detector scores a row identically in batch, micro-batch and streaming mode; only the adaptive arms and the latency can differ.
- **State and retraining.** Periodic refits every 7 days of rows; the running z-score updates after every row; the drift monitor is evaluated once per day of rows. No label is ever used.
- **Threshold, features, seed, checkpointing, failures.** As in the micro-batch protocol; a failed row raises no alert.
- **Metrics.** As there, with per-row latency at the median and 99th percentile and rows per second, loaded-machine and indicative.
