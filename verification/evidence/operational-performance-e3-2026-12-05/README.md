# Operational performance of E3 (2026-12-05)

Evidence class: exploratory, single machine (MacBook Air M4, 16 GB RAM, serial execution). Source: the original E3
run (15 new clusters, 675 attempts), kept outside the repository in the durable local store. Produced by
`research/operational_performance.py`; the output is `operational_performance_e3.json`. Nothing here is a
replay: this is the run that produced the committed E3 analysis.

## Findings

- All 675 attempts completed: no failure, no timeout (limit 900 s). The E1 failures (integer-dtype P-TS defect,
  injection preconditions) and the E2 P-NEST timeouts do not occur here because E3 uses 14 P-TAB clusters
  and one P-TS cluster at moderate size.
- Median run time 0.86 s (IQR 0.32 to 1.66 s, maximum 11.5 s); median peak memory 271 MB (maximum 543 MB).
  The E1 typical range is 1.0 to 1.6 s; E3 is at or below it.
- By detector, the slowest medians are HBOS 1.9 s, LOF 1.15 s, kNN 0.98 s and isolation forest 0.88 s; the rule
  detectors take about 0.3 s. By family, machine learning 0.97 s against rule 0.32 s (median).
- By size bucket, runs under 10,000 units take 0.83 s (630 runs) and runs between 10,000 and 100,000 units take
  6.0 s (45 runs). Run time rises with unit count for every detector (Spearman 0.39 for HBOS to 0.81 for LOF, n = 75 each, nine detectors).
- Pareto front of cost against recall: P-TAB z-score, IQR and PCA; P-TS IQR, z-score and COPOD.

## Limits

Measurements come from one laptop under serial execution and do not support production-scale claims. Cost is the
detector run as executed (injection, fitting and scoring together). The analysis adds no confirmatory evidence.
