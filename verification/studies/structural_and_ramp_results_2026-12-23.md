# Detail and aggregate unit, and ramp against step (2026-12-23)

Synthetic only, 20 seeds, protocol sections 3 and 4 of
`docs/roadmap/TEMPORAL_QUALITY_HYBRID_PROTOCOL_2026-12-23.md`. Figures:
`verification/evidence/temporal-quality-2026-12-23/synthetic_pilots.json`.

## Detail and aggregate unit (area under the ROC curve of value detectors without the constraints)

| Fault | Severity | z-score | isolation forest | nearest neighbours |
|---|---|---:|---:|---:|
| aggregate drift (aggregate table) | 10% / 50% | 0.52 / 0.64 | 0.51 / 0.66 | 0.50 / 0.66 |
| stale aggregate (aggregate table) | one line | 0.50 | 0.49 | 0.48 |
| derived mismatch (detail table) | 10% / 50% | 0.51 / 0.59 | 0.53 / 0.68 | 0.66 / 0.90 |

The declared-constraint check finds exactly the faulty units in every run; that validates the unit and
is not a detector result, since the constraint defines the fault. Value detectors without the
constraint are near chance on small or stale errors. On this unit the information, not the detector,
decides.

## Ramp against step (mean area under the ROC curve)

| Detector | step, heights 1 / 2 / 4 | ramp, heights 1 / 2 / 4 |
|---|---|---|
| z-score | 0.60 / 0.85 / 1.00 | 0.53 / 0.63 / 0.80 |
| seven-day residual | 0.55 / 0.73 / 0.92 | 0.52 / 0.59 / 0.77 |
| linear forecast | 0.54 / 0.56 / 0.64 | 0.52 / 0.54 / 0.58 |

A ramp of the same peak is harder than a step for every detector: much harder for the z-score and the
seven-day residual, only slightly for the linear forecast, which is weak on both. A level-shift result
from steps alone overstates detection of gradual changes. (Wording corrected on 2026-12-24; it read
"much harder for every detector". No figure changed.)

95% intervals over the 20 seeds (t distribution) are in the JSON file for every cell of both pilots.
Ramp against step, the half-width is at most 0.04; the means are unchanged from the first run.
