# Streaming and drift pilot on synthetic series: results (exploratory, 2026-12-22)

Protocol: `docs/roadmap/TEMPORAL_PILOT_PROTOCOL_2026-12-22.md`, registered before the run. Data: `verification/evidence/temporal-pilot-2026-12-22/report.json`; 357 arms, none failed. Synthetic series only: this shows how the engine behaves, not how any detector behaves on real data.

Micro-batches of 100 rows; means over four detectors and three seeds (incremental: running z-score only, three seeds). False-alert share and recall are after the change point.

| Change | Adaptation | False alerts after (before) | Recall after (before) |
|---|---|---|---|
| abrupt shift | frozen | 0.51 (0.01) | 1.00 (0.92) |
| | refit every 200 rows | 0.26 (0.02) | 1.00 (0.96) |
| | refit on drift alarm | 0.14 (0.01) | 0.99 (0.92) |
| | incremental | 0.24 (0.01) | 1.00 (1.00) |
| variance rise | frozen | 0.51 (0.01) | 0.96 (0.92) |
| | refit on drift alarm | 0.15 (0.01) | 0.61 (0.92) |
| prevalence 2% to 10% | frozen | 0.01 (0.01) | 0.89 (0.92) |
| | refit every 200 rows | 0.02 (0.02) | 0.57 (0.96) |

- Drift is flagged within the first block (100 rows) for every change in distribution. The prevalence change is missed in 4 of 12 monitored runs: it moves too few rows for a distribution test.
- Refitting lowers false alerts after a shift, but it learns from unlabelled recent rows. When those rows hold more anomalies (prevalence) or are wider (variance), thresholds rise and recall falls. Adaptation is not free.
- Refit on a drift alarm gives fewer false alerts than a fixed refit schedule here, and does not refit on the stationary series.
- Delay resolution is one block. Latency and throughput in the report are loaded-machine figures.
