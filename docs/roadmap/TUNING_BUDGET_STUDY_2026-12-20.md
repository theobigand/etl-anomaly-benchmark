# Tuning budget: how many configurations does a fair comparison need? (2026-12-20)

Synthetic only; no benchmark data. Tool `tools/tuning_budget_study.py` (its docstring is the rule, committed before the recorded run), record `tuning_budget_study_2026-12-20.json`.
It extends the default-versus-tuned study (`DETECTOR_TUNING_STUDY.md`) with the budget: five detectors, four anomaly families, ten seeds (40 cells per detector), one list of 32
random configurations per cell, the budget-`k` result being the best-on-validation configuration among the first `k` and its test area (the curve is nested). Tuning uses labels, so every
figure is a best-achievable bound under the fixed search space, not a deployable procedure.

## Results (mean test area under the ROC curve, over 40 cells)

| Detector | Default | One random configuration | Budget 1 | 2 | 4 | 8 | 16 | 32 |
|---|---|---|---|---|---|---|---|---|
| One-class SVM | 0.864 | 0.872 | 0.876 | 0.910 | 0.922 | 0.933 | 0.939 | 0.939 |
| Isolation forest | 0.830 | 0.846 | 0.844 | 0.847 | 0.851 | 0.855 | 0.855 | 0.855 |
| LOF | 0.925 | 0.919 | 0.917 | 0.927 | 0.932 | 0.932 | 0.931 | 0.933 |
| kNN | 0.915 | 0.910 | 0.910 | 0.915 | 0.918 | 0.918 | 0.919 | 0.918 |
| HBOS | 0.792 | 0.789 | 0.786 | 0.790 | 0.792 | 0.792 | 0.792 | 0.792 |

Share of cells where the tuned configuration beats the default on the test part: one-class SVM 0.23 at budget 1 and 0.75 from budget 4; isolation forest 0.70 to 0.75 throughout; LOF 0.20, 0.38 and
about 0.5 from budget 4; kNN 0.35 to 0.55; HBOS 0.33 to 0.50.

## Findings

1. The budget matters only where the default is poor. The one-class SVM gains 0.075 at budget 32 and most of it (0.058) by budget 4; isolation forest gains 0.026. LOF, kNN and HBOS gain 0.007, 0.004 and 0.001
   at budget 32, so their defaults are already near the best of this search space.
2. A budget of one is no tuning: a single random configuration is on average worse than the default for LOF, kNN and HBOS, and beats the default in 20 to 35 percent of cells for those three.
   Comparisons that call a one-shot random alternative "tuned" would understate the default.
3. Returns flatten by 4 configurations for four of five detectors and at 16 for the one-class SVM. A tuned arm of eight configurations (as in the first study) is therefore close to the 32-configuration
   result here, but this holds for these spaces and families only.
4. Selection optimism is not visible at this size. The chosen configuration's validation area is, on average, 0.003 to 0.007 below its test area, because the validation part is slightly harder than the test part in this
   generator (one fixed HBOS configuration shows validation minus test of -0.012 with a standard error of 0.007 over the same cells); net of that difference the selection effect is of the order of +0.006 or less.
5. Equal budgets are a fairness condition: a comparison that tunes one detector with 32 configurations and another with 1 is a comparison of budgets. The recorded curves give the budget at which each detector's
   gain is within 0.005 of its 32-configuration value (one-class SVM 16, isolation forest 4, LOF 4, kNN 2, HBOS 2).

## Limits

Synthetic Gaussian families with a stated space per detector; ten seeds; labels used for selection; no deployable procedure; cost (time and memory) was recorded in the first study and not repeated here. It does not show best-achievable
performance of any algorithm on real data.
