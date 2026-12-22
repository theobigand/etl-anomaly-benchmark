# Micro-batch evaluation protocol on annotated telemetry (exploratory, registered 2026-12-23 before any run)

Datasets, labels, digests and evidence class as in `NATURAL_BATCH_PROTOCOL_2026-12-23.md`. IBM and MetroPT-3 only.

- **Unit and arrival.** One interval row; rows arrive in time order in blocks of one day (288 rows).
- **Scoring time.** A block is scored when its last row has arrived; no score uses a later block.
- **Applicability.** z-score, isolation forest, k-nearest neighbours, autoencoder: frozen or periodic refit. A running z-score is the only detector that updates itself; no other detector is described as incremental.
- **State and retraining.** Frozen keeps the initial fit. Periodic refits every 7 days on a window as long as the initial fit and threshold blocks, ending before the block. Incremental adds each block after scoring it. No label is ever used.
- **Threshold.** 0.99 quantile of the threshold block; recomputed at a refit from the latest quarter of its window.
- **Features.** Raw representation, primary split, one seed.
- **Checkpointing.** One log line per finished arm; an interrupted campaign skips finished arms. Block-level checkpoints are available in the engine and not used here.
- **Metrics and failures.** As in the batch protocol, plus refits, drift alarms, blocks failed (no alert, kept in denominators), and loaded-machine latency (indicative only).
