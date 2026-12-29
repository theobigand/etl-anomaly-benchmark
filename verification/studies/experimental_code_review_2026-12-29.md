# Focused review of the experimental code after the fold defect (#521, 2026-12-29)

Scope: the study tools behind the natural-fault and reconciliation results. Not a full audit.

| Mechanism | What was checked | Finding |
|---|---|---|
| training-size limits and subsampling | every head cap on row positions in `tools/` and `research/` | one defect, already fixed (entity folds); the other caps follow a random permutation or are intended chronological limits |
| entity and temporal splits | entity study and ablation: fitting and evaluation rows | disjoint by entity or strictly earlier by year |
| corrected-value fitting | what reaches the model and the encoder | fitting entities differ from evaluation entities; corrected values add categorical codes only; no evaluation label is read |
| paired populations, duplicates | labelled tables, keyed joins, Delphi and COVIDcast rows | repeated keys are dropped from both releases before matching; no duplicated (day, issue) row |
| saturation and threshold edges | size scores | **discrepancy**: the secondary maximum and 95th percentile were saturated like the primary (amended in the size-aware results) |
| aggregation and denominators | size-aware and COVIDcast headline figures, recomputed without the study code | reproduced: group totals 0.943 recall at 0.055 false alerts over six pairs; within-issue statistic 0.249 |
