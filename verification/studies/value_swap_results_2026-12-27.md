# Valid but wrong values: results (2026-12-27)

Protocol `docs/roadmap/VALID_VALUE_SWAP_PROTOCOL_2026-12-27.md`, committed before any run. Exploratory, injected
faults, six exposed tables, 74 runs, none failed. Output: `verification/evidence/value_swap_2026-12-27/report.json`;
raw runs in the durable store. Recall at a 1% alert budget, mean over tables, first and second seed set:

| Method | Recall |
|---|---|
| generic rules, constraint rules, domain constraints from training rows | 0.00 to 0.02 |
| isolation forest, nearest neighbours, autoencoder (mean) | 0.04, 0.04 |
| conditional model, not told the column | 0.21, 0.23 |
| reference told the column (privileged) | 0.27, 0.29 |

Primary contrast, conditional model minus the mean learned detector: +0.17 (90% interval +0.04 to +0.31) and
+0.18 (+0.06 to +0.32). Against domain constraints: +0.20 (+0.06 to +0.36) and +0.22 (+0.09 to +0.35).

| Columns, by predictability from the other columns | Conditional | Learned | Told the column |
|---|---|---|---|
| predictable | 0.36, 0.59 | 0.03, 0.02 | 0.52, 0.68 |
| partly | 0.13, 0.20 | 0.09, 0.05 | 0.22, 0.35 |
| unpredictable | 0.05, 0.05 | 0.03, 0.08 | 0.11, 0.11 |

## Reading, by the registered rules

- **Partly a matter of method: met.** The primary contrast is above zero in both seed sets and, on predictable
  columns, the conditional model is 0.33 and 0.57 above the learned detectors.
- **Mostly a matter of the data: not met, narrowly.** On unpredictable columns the privileged reference recalls
  0.11 in both sets, just above the 0.10 line. Those columns remain close to invisible in practice.
- Even told the damaged column, the reference misses most swaps overall.

## Limits

Six tables with few predictable columns each (three or four tables give an interval, two give none). The
replacement ignores the other columns, so a confusion between similar levels would be harder. One conditional
model at default settings, clean training rows assumed. Modelling one column from the others is an established
idea; the finding is how much it changes on this benchmark, not a new method.
