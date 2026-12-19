# Default versus tuned detectors on synthetic anomaly families (2026-12-19)

Tool: `tools/detector_tuning_study.py` (rule fixed in its docstring and committed before the run). Record:
`detector_tuning_study_2026-12-19.json`. Command: `python -m tools.detector_tuning_study --out <file>`, 3.5 minutes.

## What was done

Five library detectors (isolation forest, LOF, k-nearest-neighbours, one-class SVM, HBOS) on four seeded anomaly
families (mean shift, variance inflation, broken correlation, tight displaced cluster), eight correlated columns, five
seeds. Each detector ran with its library default and with the best of eight random configurations; the best was chosen
on a validation part by ROC area and scored once on a separate test part. Tuning uses labels, so the tuned figure is a
best-achievable bound under that search, not a deployable procedure. Fit time and peak memory were recorded.

## Results (mean test ROC area over five seeds)

| Family | Detector | Default | Tuned | Gain | Seeds with negative gain |
|---|---|---|---|---|---|
| correlation | one-class SVM | 0.661 | 0.869 | +0.208 | 0/5 |
| correlation | isolation forest | 0.599 | 0.640 | +0.041 | 0/5 |
| correlation | LOF | 0.825 | 0.851 | +0.026 | 0/5 |
| correlation | kNN | 0.794 | 0.817 | +0.023 | 2/5 |
| correlation | HBOS | 0.523 | 0.516 | -0.007 | 2/5 |
| shift | one-class SVM | 0.852 | 0.922 | +0.070 | 0/5 |
| shift | isolation forest | 0.805 | 0.844 | +0.039 | 1/5 |
| shift | LOF | 0.910 | 0.897 | -0.013 | 3/5 |
| scale | isolation forest | 0.872 | 0.904 | +0.032 | 0/5 |
| scale | one-class SVM | 0.917 | 0.943 | +0.026 | 0/5 |
| scale | LOF | 0.932 | 0.931 | -0.002 | 4/5 |
| cluster | all five | 0.998-1.000 | 0.999-1.000 | at most +0.001 | ceiling |

(Remaining cells are in the JSON record.) Averaged over the four families the default ranking is LOF 0.917, kNN 0.907,
one-class SVM 0.857, isolation forest 0.819, HBOS 0.777; the tuned ranking is one-class SVM 0.933, LOF 0.920, kNN 0.912,
isolation forest 0.847, HBOS 0.780. The rank correlation between the two orderings is 0.70.

## What it supports

- Tuning changed the ordering: the one-class SVM moved from third to first because its default kernel width fits these
  data poorly (gain 0.21 on the correlation family). A comparison at library defaults would have understated it.
- Gains are very uneven across detectors and families, and for LOF and kNN selection on the validation part sometimes
  lowered the test area (negative gain in up to four of five seeds). Eight configurations on 30 validation anomalies is a
  noisy selector; this is a limitation of the procedure and is reported, not removed.
- The cluster family is at the ceiling and cannot separate detectors or show a tuning effect.
- Costs were small for every detector; tuned isolation forest roughly doubled fit time (more trees). The first call of
  each detector includes lazy import time, so the default fit time of HBOS (0.19 s against 0.005 s tuned) is an
  artefact of call order and not a cost of its default configuration; do not compare those two figures.

## What it does not support

No statement about real data, about the best achievable performance of any algorithm, or about superiority between
detectors: five seeds, one search budget, synthetic Gaussian families, no confidence intervals. The neural detectors are
not part of this study (their budget and convergence are covered in the convergence check). Nothing here touches the
confirmatory reserve or any benchmark dataset.

## Not checked

Search budgets other than eight, other search strategies, validation parts with more anomalies, the effect of tuning on a
fixed alert budget, and memory beyond the Python allocator peak.
