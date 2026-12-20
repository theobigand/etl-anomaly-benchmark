# Results: library defaults, tuned and extended-budget classical detectors on exposed real tables (2026-12-20)

Registration: `verification/studies/exploratory_e7_tuning_2026-12-20.md` (analysis rules fixed before any tuned result was read). Analysis: `verification/evidence/exploratory-e7-tuning-2026-12-20/analysis/tuning_contrast_report.json`
(`tools/tuning_contrast_analysis.py`). Raw runs and attempt logs: durable store `scientific-artifacts/exploratory_e7_2026-12-20_{main,seed2,seed3}/`. Exploratory; 25 exposed non-UCI tables; the protected reserve was not opened.

## Completeness and failures

Main series 1,500 planned runs, 1,481 completed, 19 timed out; two further seed series of 600 planned runs (registered and shift-2 arms), 592 completed and 8 timed out each. (Counts are by the status of the last attempt; 33 of the 35 timed-out runs have no stored result, two left a late result file; 1,510 and 609 attempts were logged for 1,500 and 600 planned runs because resumed workers retried timed-out runs; see `verification/evidence/run_reconciliation_2026-12-20/`.) Every one of the 35 failures is the
local-outlier-factor detector, tuned or extended, on one of two large tables (OpenML 43066 and 46430); the default variant completed on both. Failures count as recall 0 in the primary contrasts and are
also shown with the incomplete pairs left out. They happened with ten to thirteen workers on ten cores, so contention is a plausible contributor; this cannot be separated from the cost of tuning
on large tables. Ten digests of the main series and nine of each seed series have more than one logged attempt (a reverse-order helper worker and the registered shard worker reached the same run; the
last logged status counts; three duplicate processes still running at the end were stopped, their runs already had an attempt logged). No run was repeated with other settings. All 500 default-variant runs
that overlap the earlier study reproduce its recall exactly.

## Primary reading (recall at the 1 percent budget, mean over four detectors, cluster-bootstrap 90 percent interval; failures as zero)

| Arm | tuned minus default | extended minus tuned |
|---|---|---|
| registered | +0.008 (-0.014, +0.030) | -0.013 (-0.032, 0.000) |
| scale 3 | -0.003 (-0.024, +0.016) | +0.011 (-0.003, +0.029) |
| scale 30 | -0.007 (-0.038, +0.022) | +0.004 (-0.001, +0.010) |
| shift 2 | +0.005 (-0.009, +0.019) | +0.004 (-0.001, +0.010) |
| shift 8 | -0.003 (-0.031, +0.024) | 0.000 (-0.014, +0.016) |

By the registered reading rule, every one of these is "no detectable change". Per detector on the registered arm: tuning raises isolation forest by +0.060 and nearest neighbours by +0.006 (both read "improves"),
and changes the local outlier factor by -0.035 (timeouts counted as zero) and HBOS by -0.001. With the 35 failures left out instead (sensitivity), the registered-arm gain from tuning is +0.016 (+0.001, +0.035),
read "improves", and diminishing returns are declared; in no arm is an extended-budget gain detectable. The extended tier is the full grid of every space (10 to 12 configurations), so it cannot say anything about larger budgets.
The gain is not larger on the best detector of each table (family best, -0.033 to 0.000 over the five arms). Area under the ROC curve and average precision show the same flat picture (+0.003 and +0.005 for tuning on the registered arm).

## Seed sensitivity

Over three owner seeds the between-seed standard deviation of the tuning gain is 0.024 on the registered arm against 0.075 between tables (ratio 0.32); the gain has the same sign in 54 percent of table-detector
cells across seeds, so the sign of a single cell is close to a coin flip, while the family-level mean is stable around zero. For the extended step the ratios are 0.58 and 0.38 with the same sign in 78 to 80 percent.

## Does the inner (label-free) selection transfer?

The mean gain on the inner validation part is +0.026 (tuned) and +0.027 (extended) in area under the ROC curve; the gain on the real faults of the evaluation is +0.012 and +0.014, with rank correlations of 0.15 and 0.14
between inner and outer gain over about 490 runs: selection on synthetic faults transfers only weakly to the injected faults of the benchmark.

## Cost

Median run time rises from 2.2 seconds (isolation forest) to 45 seconds (tuned) and 66 seconds (extended); nearest neighbours 2.8 to 9.9 and 12.2; HBOS 4.8 to 14.2 and 14.6; local outlier factor 2.9 to 18.5 and 23.2 (completed
runs only). Median peak memory rises by about 35 MB (HBOS) to 100 MB (isolation forest). A cost-aware rule (cheapest configuration within 0.01 inner area of the best) chooses another configuration in 74 percent of runs, saves 31 percent of the time and gives
up 0.003 inner area. All timings were measured on a shared, loaded machine and are comparative only.

## Effect on the confirmatory design

For contrast a (rules minus classical) on the registered arm the mean is -0.047 with default detectors, -0.043 with tuned and -0.045 with extended ones, with standard deviation 0.080, 0.075 and 0.075: tuning the
classical family does not change the sign, size or spread of the planning contrast, so it changes no planning value. The registered 0.10 amendment is unaffected.

## Against the earlier synthetic budget study

The synthetic budget study (labels used for selection, a best-achievable bound) found that the budget matters only where the default is poor (isolation forest +0.026 and the one-class SVM, not studied here),
and that LOF, kNN and HBOS gain 0.001 to 0.007 at most. This study agrees for those three and for the extended step; for isolation forest the real-table gain from label-free selection (+0.060 on the registered arm) is larger than
the synthetic best-achievable gain, a difference this study cannot explain (different tables, a different metric, the fault arms).

## Disclosures

The analysis tool was committed after the registration and before any tuned result was analysed (only counts, one run and timings were looked at). On its first run on the real files it stopped on an unequal pairing in the
sensitivity variant; the pairing was restricted to tables with every step present, a correction that changes no registered rule, and the tool was rerun on the complete logs. Exploratory; 25 exposed tables, four detectors,
library defaults against grids of 10 to 12 configurations.
