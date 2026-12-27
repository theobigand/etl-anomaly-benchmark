# Calibration on time-ordered sources: results (2026-12-27)

Protocol `docs/roadmap/CHRONOLOGICAL_CALIBRATION_PROTOCOL_2026-12-27.md`, registered before computation.
Exploratory, injected-study loads, retained scores. Output:
`verification/evidence/chronological_calibration_2026-12-27/report.json`.

## Sources whose order is the time of observation (12)

False-alert rate on unchanged loads, level 0.05, 40 clean loads; long-range and local parts at block length 10.

| Detector | Recorded order | Exchangeable | Long-range change | Local dependence |
|---|---|---|---|---|
| isolation forest | 0.208 | 0.049 | +0.127 | +0.031 |
| nearest neighbours | 0.164 | 0.048 | +0.087 | +0.029 |
| distribution distance | 0.104 | 0.044 | +0.031 | +0.029 |
| constraint rules | 0.098 | 0.016 | +0.065 | +0.016 |

By the registered rule, over the four detectors and four history lengths (16 combinations):

- **Long-range change is present and the larger** in 8: constraint rules at all four lengths, isolation forest at
  40, 80 and 140, nearest neighbours at 40.
- **Local dependence is never the larger.** Its mean is small and positive; it is present for every block length in
  the three learned or distance detectors, and for constraint rules only at 20 loads.
- For **distribution distance** neither part is the larger.

With 140 loads, the share of sources at or below twice the level is 0.50 (isolation forest) and 0.58 (nearest
neighbours) in recorded order, against 0.98 exchangeable.

## The other classes, beside it

Sources where many rows share a date, and sources whose sorting column is not a load history (time of day, or the
entity's own date), also exceed the exchangeable rate in recorded order. For the second group this cannot be
called drift: the order reflects how the table is arranged.

## What this changes

The earlier statement that no tested history suffices "in recorded order" mixed both kinds of source. It holds on
sources ordered by observation time, where slow change is a large part of the reason, so more clean history from
further back is not the remedy. The split depends on the block length, the intervals over 12 sources are wide,
and nothing here identifies why a source changes.
