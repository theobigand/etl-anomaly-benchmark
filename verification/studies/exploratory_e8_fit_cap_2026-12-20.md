# Registration: the effect of the training-size limit on detector results (2026-12-20)

Registered before any capped run. Purpose `exploratory`; evidence class exploratory; not confirmatory. The owner approved the study on 2026-12-20. Specs: `verification/evidence/exploratory-e8-fit-cap-2026-12-20/`
(`study_spec.json` main series, `study_spec_seed2.json` and `study_spec_seed3.json` seed replicates), written by `tools/fit_cap_study_spec.py`. The study does not open the protected reserve, does not change the
confirmatory protocol, its sizing or its freeze record, and uses no label of the evaluated tables for any choice.

## Where training-size limits exist in the code (read from the repository before registering)

1. Neural cap: `research/deep_support.py` fits the six neural detectors on at most 20,000 training rows (seeded sample). Used by the earlier full-registry and pool studies only.
2. Skip thresholds: `research/normalise.py` skips LOF and kNN above 50,000 and the one-class SVM above 20,000 training rows (recorded, from the cost study). Used by the earlier pool studies only.
3. Unit executor (the first to the seventh exploratory studies E1 to E7): no fit cap. Each table is read up to its first 200,000 rows (`MAX_REAL_ROWS`), so a larger table is truncated at load, and the detector is fitted on all training rows of the
   partition (70 percent, 139,991 rows for the largest tables). The neural study (sixth) therefore fitted the neural detectors on all rows, not on 20,000; its timeouts (LUNAR on one 140,000-row table) and the 35 timeouts of the tuning
   study (local outlier factor variants on two large tables) are consequences of the absence of a cap, not of the old cap.
So conclusions of the pool-based studies depend on the caps of items 1 and 2; conclusions of E1 to E7 depend on the 200,000-row truncation only. This study adds a cap to the unit executor (`fit_cap`, default 0 = none, absent from the
digest of every earlier run) and measures what the old limits would have changed.

## Question

For previously exposed real tables whose training part exceeds the neural cap, how do detection quality, false alerts, run time, memory, convergence, seed stability and the ranking of detectors depend on the number of training rows a detector
is fitted on, and which part of a detector-to-detector difference is explained by the training size rather than the detector?

## Population and design

- Panel: the eight tables of the fifth exploratory study (all exposed, none in the protected reserve, checked against `reserved_holdout.json` by the spec tool) whose training part exceeds 20,000 rows: openml_46430 and openml_46355
  (139,991 rows), openml_43066 (124,420), openml_46920 (91,018), openml_46340 (73,664), openml_46939 (35,042), openml_279 (31,657), openml_43873 (31,186). Only these sizes were read to choose the panel, no outcome. Each table is its own
  cluster. The panel is a convenience panel of exposed tables, not a sample of a population; every table is mostly numeric, from OpenML.
- Caps (rows the detector is fitted on, a seeded sample of the featurized training rows; the sample of a smaller cap is contained in the sample of a larger cap for the same run seed): 2,000 and 5,000 (small end; 5,000 is the lower end of the
  roadmap issue), 20,000 (the neural cap), 50,000 (the skip threshold of LOF and kNN) and no cap. A cap at or above a table's training rows is not planned for it. Scoring is never capped; the test rows, injections and alert count are identical
  across caps of a run.
- Detectors: learned, capped: isolation forest, HBOS, LOF, kNN (classical, the last two being the detectors the old thresholds excluded) and autoencoder, VAE, Deep SVDD, LUNAR (neural). Rules (z-score, IQR) are run once uncapped as reference
  (they are not size-limited in any code path). Detectors left out for the budget: the other classical (ECOD, COPOD, PCA, one-class SVM), DIF and AE1SVM; this is a limitation. All at library defaults; no tuning. LOF and kNN uncapped on the largest tables
  are expected to be slow; a timeout is a result.
- Main series: owner seed 207645263 (the injections equal those of the fifth to seventh studies), arms registered anomalies and shift of 2 standard deviations. Seed replicates: owner seeds 20261223 and 20261224, registered arm only. Total planned runs
  624 + 312 + 312 = 1,248 (unique configurations); attempts are counted separately.
- Execution: unit executor through the campaign runner in a clean clone at the registering commit (recorded in the durable store), timeout 900 seconds, CPU, the environment of the lock (Python 3.11.17, numpy 2.4.6, pandas 3.0.6, torch 2.14.1,
  PyOD 3.6.7), one thread per worker. Workers share the machine with other jobs: seconds and memory are comparable within the study but are not isolated timings. Failed, timed-out and deferred runs are logged and counted; no configuration is
  re-run with other settings; a second worker may finish the same configuration order after an interruption and every attempt is logged.

## Pre-registered analysis (fixed here, before any capped result exists)

1. Outcomes. Primary: recall at the 1 percent alert budget of the registered positive rule, per run. Secondary, from the stored scores and truth of each run: area under the ROC curve, average precision, false-alert share at the budget (1 minus precision
   of the alerts) and its lift over the positive rate (the calibration stand-in of the tuning study; stored scores are test scores only); seconds and peak resident memory of the run; for neural detectors the convergence flag, iteration count and non-finite
   score count; the fit rows actually used.
2. Denominators. Every planned unique configuration is in the denominator; a run without a result enters the primary analysis with recall 0, and the same analysis on complete pairs only is reported beside it. Per detector and cap: planned, completed,
   timed out, other failure, attempts.
3. Data effect, per detector. Paired by (table, series, arm): d(c) = recall(cap c) - recall(no cap). Pooled estimand per family (mean over the detectors of the family, then over tables). Primary: neural family, d(20,000) on the registered arm of the main series
   (the old neural cap); classical family LOF and kNN, d(50,000) (the old skip threshold); and d(5,000) for both families. Intervals: 90 percent cluster bootstrap over tables (2,000 resamples, seed 20261220). Reading rule: "capped is lower" if the upper
   limit is below 0, "capped is higher" if the lower limit is above 0, otherwise "no detectable change". No test, no multiplicity correction, no confirmatory claim.
4. Learning curve. Per detector the mean recall at each cap level, and the slope of recall per tenfold increase of fit rows over the planned levels (least squares on log10 of fit rows, per table, averaged over tables, with the same bootstrap interval).
5. Data versus design. On the registered arm of the main series, recall is table-centred and decomposed by sequential sums of squares into detector (design), cap level and detector x cap interaction over all learned detector and cap cells; the shares and
   their 90 percent table-bootstrap intervals are reported. The ranking of detectors is computed at every cap level (mean recall over tables); reported: ranks, Kendall's tau between the ranking at each cap and at no cap, whether the best detector of each
   family and the better family (best classical versus best neural) change with the cap.
6. False alerts. The same contrasts (item 3) for the false-alert share and its lift.
7. Cost and scalability. Per detector the median seconds and peak memory at each cap level and the log-log slope of seconds against fit rows (per table, averaged, bootstrap interval); share of timeouts per detector and cap; seconds are loaded-machine seconds.
8. Convergence. Share of neural runs with the convergence flag, per cap; share of non-finite score runs; whether the flag rate changes between 5,000 and no cap (difference with table bootstrap).
9. Seed stability. For the registered arm, per (table, detector, cap) the three owner seeds give three recalls; between-seed standard deviation averaged over cells, per detector and cap; the contrast of the between-seed standard deviation at 5,000 versus no cap
   (table bootstrap); the share of (table, detector) cells where the sign of d(5,000) agrees in all three seeds. The seed changes the injection, the partition sample and the neural initialisation together; they cannot be separated.
10. Reproducibility check. The uncapped cells of the main series are compared with the stored fifth and sixth study results of the same table, arm and detector (identical injections): share of cells whose recall agrees exactly, per detector. A disagreement
    is reported, not corrected.
11. Scalability limit. The smallest fit-row count at which each of LOF and kNN timed out (if any) and the largest at which it completed, as a table.

## Limits stated in advance

Eight exposed, mostly small-source OpenML tables above 20,000 training rows, library defaults, two arms, three seeds, four classical and four neural detectors, CPU, loaded machine. The cap is a random sample of rows, not a design choice about which rows are
informative. Conclusions concern these tables and say nothing about the protected reserve, about tables below 20,000 rows, or about best-achievable neural performance (defaults and a fixed 20-or-fewer-epoch schedule are not tuned).

## What was known before registration

The results of the first to seventh studies (uncapped defaults of all these detectors on the same tables and injections) were known and shaped the question and the panel (large tables). No capped run existed. The software was exercised on synthetic frames only
(unit tests of the cap, its digest invariance and its nesting).
