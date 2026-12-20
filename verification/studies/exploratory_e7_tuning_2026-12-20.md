# Registration: engine-tuned detectors on the exploratory real-table panel (2026-12-20)

Registered before any run. Purpose `exploratory`; evidence class exploratory; not confirmatory. The owner approved the study on 2026-12-20. Specs: `verification/evidence/exploratory-e7-tuning-2026-12-20/`
(`study_spec.json` for the main seed, `study_spec_seed2.json` and `study_spec_seed3.json` for the seed replicates). The study does not open the protected reserve, does not change the confirmatory protocol,
its sizing or its freeze record, and does not tune on any label of the evaluated tables.

## Question

Does label-free engine-level tuning (`research/engine_tuning.py`: configuration chosen inside `fit` from the training rows alone, using synthetic faults of kinds disjoint from the evaluation arms) change what four
classical detectors achieve on real tables, how much does a four times larger budget add, what does it cost, and does the answer match what the earlier synthetic budget study (labels used for selection) suggested?

## Population and design

- The 25 tables of the fifth and sixth exploratory studies (`exploratory-e5-non-uci-2026-12-19`; none belongs to the protected reserve; all were already exposed, so no new exposure arises). Each table is its own
  cluster and independent group. The panel is mostly small OpenML tables from outside the repository behind the first exploratory studies; it is a convenience panel of exposed real tables, not a sample of a population.
- Detectors: isolation forest, LOF, kNN and HBOS, each as library default, engine-tuned with 8 configurations (default first, 7 seeded random draws from the registered space) and engine-tuned with 32 configurations
  (default first, 31 draws). Search spaces, inner split (30 percent), fault share (10 percent), fault kinds, budget rule and the total selection time limit of 450 seconds are those of `research/engine_tuning.py` at the
  registering commit. The selection seed of a run is the seed of the participation, so it varies with the table and the owner seed.
- Main seed: owner seed 207645263 (the injections are identical to the fifth and sixth studies), all five arms of the earlier studies (registered anomalies; scale 3 and 30; shift 2 and 8). 25 tables x 5 arms x 12
  detector variants = 1,500 runs. Seed replicates: owner seeds 20261221 and 20261222, arms registered and shift 2 only, 25 x 2 x 12 = 600 runs each. Total 2,700 runs. The library-default runs of the main seed repeat
  the fifth study on identical injections and are compared with its stored results as a reproducibility check; they are not used to replace them.
- Execution: unit executor through the campaign runner, one run per (table, arm, detector variant), timeout 900 seconds, 1 percent alert budget of the registered positive rule, CPU, in the unit-executor sandbox.
  Failed, timed-out, deferred and not-run configurations are logged and counted; nothing is re-run with other settings. Runs share the machine with other jobs, so seconds are comparable between variants run in
  the same period but are not isolated timings.

## Pre-registered analysis (fixed here, before any tuned result exists)

1. Outcome. Primary: recall at the 1 percent alert budget, per run. Secondary, computed from the stored scores and truth of each run: area under the ROC curve, average precision, false-alert share at the budget
   (1 minus precision among the alerts) and its lift over the positive rate (the stand-in for calibration: the stored scores are test scores only, so no train-calibrated threshold exists); seconds and peak resident
   memory of the run; per run, the recorded configurations (status, inner-validation area, seconds, peak bytes).
2. Denominators. A run that failed, timed out or has no result enters the primary analysis with recall 0 (failures kept in the denominator); the same analysis on complete pairs only is reported beside it. Every
   non-completed attempt and every configuration with status failed, non_finite_scores, over_time or not_run is tabulated per detector variant.
3. Contrasts, paired by (table, arm): first step d1 = recall(tuned) - recall(default); second step d2 = recall(extended) - recall(tuned). Pooled estimand = mean over the four detectors, then over tables. Primary
   reading: pooled d1 on the registered arm. Secondary: each detector and each of the other four arms, the family maximum over the four detectors per variant, and the same contrasts with area and average
   precision. Intervals: 90 percent cluster bootstrap over tables (2,000 resamples, seed 20261220). There is no hypothesis test, no multiplicity correction and no confirmatory claim.
4. Reading rule for d1 and d2 of each estimand: "improves" if the lower 90 percent limit is above 0, "reduces" if the upper limit is below 0, otherwise "no detectable change". Diminishing returns: the mean gain per
   added configuration of the second step (d2 / 24) is smaller than that of the first step (d1 / 7), declared if the upper 90 percent limit of their difference (bootstrap over tables) is below 0.
5. Seed sensitivity. For the registered and shift-2 arms, per (table, detector) the three owner seeds give three values of d1 and of d2; reported: the between-seed standard deviation, the share of (table,
   detector) cells whose d1 has the same sign in all three seeds (zero counted as its own sign), and the ratio of the between-seed to the between-table standard deviation of the seed-mean d1. The seed changes the
   injection and the selection seed together; the two cannot be separated and the registered arm has no injection, so there the seed acts through the partition and the selection.
6. Does the inner selection transfer? Per run, inner gain = inner-validation area of the chosen configuration minus that of the default configuration (same inner split); reported: its mean, and the rank
   correlation across (table, arm) cells with the outer recall gain of the same run. The Pareto front of each selection (area, seconds, peak bytes) is reported; the cost-aware selection rule of the module is
   not evaluated here (no test run uses it); only its counterfactual on the stored inner trials is reported (configuration it would pick, inner area given up, seconds saved), and that does not show outer performance.
7. Contrast of the confirmatory design. Contrast a of the earlier studies (best rule detector minus best classical detector) is recomputed with the classical family replaced by the best of the four tuned
   variants and by the best of the four extended variants, using the stored rule results; reported as a sensitivity of the design planning figures to tuning. It registers nothing for the freeze record.
8. Synthetic comparison. The per-detector gains of d1 and d2 are set beside the synthetic budget study (`docs/roadmap/TUNING_BUDGET_STUDY_2026-12-20.md`: gain of isolation forest 0.026, LOF 0.007, kNN 0.004,
   HBOS 0.001 in area at 32 configurations). The measures differ (area with labels used for selection versus recall at 1 percent with none), so only the pattern across detectors is compared, qualitatively.

## Limits stated in advance

Four detectors, one search space each, 25 exposed tables, CPU, one repeat of the selection per run; the selection never sees the evaluation arms' fault kinds, so a gain is a gain of the label-free engine and not a
bound on what labelled tuning could reach. Neural detectors are not tuned. A conclusion holds for these tables, detectors and spaces and says nothing about the protected reserve. Dependence between arms of one table
is not removed (the cluster bootstrap resamples tables).

## What was known before registration

The results of the earlier real studies (defaults of the same detectors on the same injections) and of the synthetic budget study were known and shaped the question; no tuned result on a real table existed. Tuned
detectors were exercised on synthetic frames only (unit tests and one synthetic executor run) before this registration.
