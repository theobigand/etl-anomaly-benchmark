# The event-window unit on real event logs (2026-12-20)

Registration: `verification/studies/event_window_real_2026-12-20.md` (committed before the run; one amendment after a first launch stopped on a window of one event, before any result). Results:
`verification/evidence/event-window-real-2026-12-20/analysis/` (copy in the durable store `scientific-artifacts/event_window_real_2026-12-20/`, in the manifest). Exploratory; faults are injected by the tool,
the logs supply natural variation only; no result concerns detection of real faults.

## What ran

Thirteen real logs (ten process-mining logs of one repository, three dispatch logs), six window definitions, five seeds, windows in time order and in random order, four detectors: 2,520 runs. A definition is
skipped when it gives fewer than 30 windows or any window of fewer than 20 events: 15 of 78 log-definition pairs, listed in the results (ten of them equal-time windows: time spans over bursty logs leave
nearly empty windows, so that definition is evaluated on only three logs and is not comparable with the others).

## Results (median over logs of the per-log mean clean false-alert rate; number of logs at or below 0.10 in brackets; nominal 0.05 for the three quantile detectors)

| Detector | Order | 200 events | 500 events | 1,000 events | 2,000 events | adaptive (1,000) |
|---|---|---|---|---|---|---|
| distribution distance | time | 0.064 (8/13) | 0.089 (7/13) | 0.072 (6/12) | 0.106 (5/10) | 0.094 (6/12) |
| distribution distance | random | 0.061 (13/13) | 0.068 (12/13) | 0.072 (11/12) | 0.079 (8/10) | 0.061 (10/12) |
| nearest neighbours | time | 0.065 (8/13) | 0.067 (9/13) | **0.146** (5/12) | **0.238** (4/10) | 0.091 (6/12) |
| nearest neighbours | random | 0.065 (13/13) | 0.070 (13/13) | 0.071 (11/12) | 0.073 (6/10) | 0.057 (10/12) |
| isolation forest | time | 0.068 (8/13) | 0.067 (9/13) | 0.066 (8/12) | **0.158** (4/10) | 0.058 (11/12) |
| isolation forest | random | 0.059 (11/13) | 0.071 (11/13) | 0.056 (10/12) | 0.089 (5/10) | 0.063 (10/12) |

The volume and freshness rule has no nominal rate; its median clean false-alert rate is 0.000 for every fixed-count definition and 0.030 for adaptive windows.

## Reading, by the registered rule

- Nearest neighbours at 1,000 and 2,000 events and the isolation forest at 2,000 events have a median above 0.10 in time order and at or below 0.10 in random order: by the rule fixed in advance, the excess is attributed
  to the order of the windows (drift along the log), as in the relational study. Their share of logs within 0.10 falls from 11 of 12 to 5 of 12 and from 5 of 10 to 4 of 10 between the random and the time order.
- Larger windows leave fewer windows (at most 400 kept, but 40 percent reference means 160 and a validation part of 80 or fewer clean windows for 2,000-event windows on shorter logs), which makes the
  quantile threshold less stable; at 200 and 500 events no median exceeds 0.10 in either order. Window size and drift are therefore confounded in the large-window results.
- At the mildest fault level, partial and duplicate loads are detected by the volume rule at 1.00 in every fixed-count definition. That is by construction: a fixed-count window has no natural variation in its
  event count, so any change of the count lies outside the reference range. It is not evidence about real load faults, whose counts also vary. With adaptive windows (counts vary) the recall of this rule
  falls to 0.89 for partial and 0.44 for duplicate loads, and 0.65 for stale batches in both.
- The distribution distance detects almost nothing at the mildest level in any definition (recall 0.02 to 0.23), and the nearest-neighbour detector detects partial and duplicate loads (0.92 to 1.00 for
  fixed counts, 0.49 and 0.74 for adaptive windows) but stale batches only weakly (0.09 to 0.35).
- No window definition dominates: fixed small windows keep the false-alert rate near nominal in time order but give the volume rule a trivial job; adaptive windows keep a realistic volume signal and a near-nominal
  false-alert rate (0.058 to 0.094) at the cost of weaker recall of the volume rule on duplicates.

## Limits

Thirteen logs, ten from one repository; the first 400 windows of each log only; synthetic faults; three logs only for equal-time windows; the quantile thresholds rest on 8 to 80 clean validation windows; the windows
are contiguous in time order, so drift and window size are confounded; recall values are for the mildest level only (the others are in the results file); medians over logs are descriptive.

## Paper, deck, Explorer

Updated 2026-12-20: the results section of the paper (paragraph on event windows) and the matching deck note state this result from the committed analysis files. The unit remains proposed, not confirmatory.
