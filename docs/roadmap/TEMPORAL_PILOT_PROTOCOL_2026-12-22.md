# Streaming and drift pilot on synthetic series (exploratory, registered 2026-12-22 before its run)

Functional and descriptive pilot of `research/unit_temporal.py`. Evidence class: controlled synthetic series with injected spikes; nothing here says anything about real data.

- **Series.** 4,000 rows, three columns, 2% spike anomalies, known change at row 3,600; scenarios: stationary, abrupt shift, gradual shift, seasonal term, prevalence rise (2% to 10%), variance rise, one column stops arriving. Seeds 1, 2, 3.
- **Split.** First 60% fit, next 20% threshold, last 20% scored in order. Threshold: 0.97 quantile of the validation scores (the 0.99 quantile would sit on the 2% of anomalies).
- **Detectors.** Running z-score, z-score, isolation forest, k-nearest neighbours.
- **Arms.** Micro-batches of 100 rows: frozen, refit every 200 rows, refit on a drift alarm (window 300 rows), and incremental for the running z-score only. Stream (one row at a time): frozen, for every detector.
- **Metrics.** Drift-alarm delay and alarms before the change; recall and false-alert share before and after; rows to recovery; number of refits, refit seconds; latency and throughput (loaded-machine timings, indicative only).
- **Failures.** A failed block raises no alert and stays in every denominator; a failed arm is listed.
