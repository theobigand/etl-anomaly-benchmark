# Quality, time and memory: Pareto fronts of the tuning study (2026-12-20)

`tools/detector_pareto.py` derives, from the committed record of the default-versus-tuned study (`detector_tuning_study_2026-12-19.json`), the points that no other point of the same anomaly
family beats on mean test area, mean fit plus score seconds and mean peak memory (record: `detector_pareto_2026-12-20.json`). No detector is run, so the output is a deterministic function of that record.
Every detector has two points per family, the library default and the tuned configuration (eight random configurations, chosen on the validation part).

Reproducibility and leakage checks, as tests (`tests/test_detector_pareto.py`): the front is computed by a stated dominance rule with ties kept; averaging skips failed runs; and the tuning study chooses its
configuration from the validation part only, shown by flipping the test labels, which changes the reported test area but not the chosen configuration or its validation area. The budget is the same for
every detector and family (eight configurations in the study; the budget curve is `TUNING_BUDGET_STUDY_2026-12-20.md`).

Fronts (detector:arm):

| Family | Points on the front |
|---|---|
| shift | one-class SVM tuned, LOF default, LOF tuned, kNN default, HBOS tuned |
| scale | one-class SVM tuned, kNN default, HBOS tuned |
| correlation | one-class SVM tuned, LOF tuned, kNN tuned, HBOS default, HBOS tuned |
| cluster | kNN tuned, one-class SVM tuned, HBOS tuned |

Reading: the tuned one-class SVM is on the front in every family because it is among the most accurate; HBOS stays on it because it is the cheapest, not because it is accurate; isolation forest is on no front. The times are single-machine wall times from the first study, whose note records that the first call of each detector carries import warm-up, so small time
differences decide membership for the cheap detectors and the fronts should be read as indicative. The result concerns these synthetic families and says nothing about real-data cost.
