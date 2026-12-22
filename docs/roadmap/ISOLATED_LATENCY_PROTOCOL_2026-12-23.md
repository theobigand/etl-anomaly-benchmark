# Isolated latency campaign on annotated telemetry: registered protocol (2026-12-23)

Registered before any isolated latency measurement; the owner approved the milestone that contains it on 2026-12-23. It adds what the isolated cost campaign of 2026-12-21 did not measure (single-row and micro-batch scoring latency and throughput). Fit, batch cost, training-size caps and default versus tuned settings stay as measured there.

- **Data.** IBM Cloud Console and MetroPT-3, raw signals, primary split; the evaluation block is cut to its first 2,016 rows. No detection result is read or reported.
- **Cells.** Micro-batch (288 rows) and row-by-row scoring of the streaming detectors of the micro-batch protocol, frozen state, first seed.
- **Order and repetitions.** Seeded random order (20261223); the first run of each cell is a discarded warm-up; three measured repetitions; one fresh process and one thread per run.
- **Quiet machine.** Start only at a five-minute load of at most 0.5 per core, 2 GB free memory and 20 GB free disk, checked before every run; no tests, mutation or other experiments at the same time. A run whose calibration time moves by more than 15 percent, or whose one-minute load afterwards exceeds the limit, is flagged unstable and reported.
- **Measured.** Initial fit seconds, median and 99th percentile latency per row (in micro-batch mode the block time divided by its rows), rows per second, peak resident memory of the process (fit and scoring together).
- **Not measured.** Separate fit and score memory, arrival and queueing delay, I/O, more than one thread, GPU.
- **Code and outputs.** `tools/isolated_latency.py`; raw log in the artifact store `isolated_latency_2026-12-23/`.
