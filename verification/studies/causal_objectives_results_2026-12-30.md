# Event and state detection at past-only thresholds (2026-12-30)

Protocol `docs/roadmap/CAUSAL_OBJECTIVES_PROTOCOL_2026-12-30.md`, committed with the code before the run
(dc43dacf). Stored scores; nothing fitted. Output `verification/evidence/causal_objectives_2026-12-30/report.json`.
Exploratory: operations telemetry, not ETL data.

| Dataset | Target | First by event | First by state | Kendall tau | Achieved rates | Comparable |
|---|---:|---|---|---:|---|---|
| MetroPT-3 | 1% | linear forecast | principal components | 0.20 | 1.3 to 6.6% | no |
| MetroPT-3 | 5% | nearest neighbours | interquartile rule | -0.33 | 2.8 to 16.5% | no |
| IBM | 1% | interquartile rule | interquartile rule | 0.73 | 3.4 to 7.4% | no |
| IBM | 5% | interquartile rule | interquartile rule | 0.60 | 8.6 to 15.0% | yes |
| PreDist | 1% | principal components | principal components | -0.07 | 2.3 to 21.4% | no |
| PreDist | 5% | isolation forest | principal components | 0.60 | 8.0 to 42.9% | no |

**Frozen rule: inconclusive.** A nominal target set on past scores is not held, by amounts that differ between
detectors, so the detectors are not compared at equal false alerts. This repeats the calibration finding on these
data and leaves the question about objectives open. The only comparable pair (within a factor of two, not equal rates) has the same first detector.

Limits: 3, 5 and 17 episodes; raw representation only; window labels.
