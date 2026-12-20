# Registration: label-free tuning of four neural detectors on exposed real tables (2026-12-20)

Registered before any tuned neural run. Purpose `exploratory`; evidence class exploratory; not confirmatory. The owner approved the study on 2026-12-20. Specs: `verification/evidence/exploratory-e9-tuned-neural-2026-12-20/`
(`study_spec.json` main series, `study_spec_seed2.json` and `study_spec_seed3.json` replicates), written by `tools/tuned_neural_study_spec.py`. The study does not open the protected reserve, does not change the confirmatory
protocol, its sizing or its freeze record, and does not tune on any label of the evaluated tables.

## Question

Does the label-free engine tuning of the tuning study (`research/engine_tuning.py`), extended to four neural detectors, change what they achieve on real tables, how does a four-configuration budget compare with an eight-configuration
one, what does it cost under a selection time limit, and does it behave like the classical detectors tuned the same way on the same tables and injections? The study does not estimate the best performance a neural detector can reach.

## What the neural tuning is (implemented before registration)

- Detectors: autoencoder (project MLP), VAE, Deep SVDD and LUNAR. DIF and AE1SVM are not tuned (DIF is isolation-based with few sensitive settings; AE1SVM was unstable in the synthetic convergence check).
- Search spaces (grid of 27, 36, 48 and 36 points; `SPACES` in the module): autoencoder maximum iterations {100, 300, 600}, initial learning rate {0.0003, 0.001, 0.003}, bottleneck share {0.25, 0.5, 0.75}; VAE epochs {15, 30, 60, 100},
  learning rate {0.0003, 0.001, 0.003}, latent dimension {2, 4, 8}; Deep SVDD epochs {50, 100, 200, 400}, learning rate {0.0001, 0.0003, 0.001, 0.003}, hidden layers {[32,16], [64,32], [128,64]}; LUNAR neighbours {3, 5, 10, 20}, epochs
  {100, 200, 400}, learning rate {0.0003, 0.001, 0.003}. The first configuration is always the library default (the grid point equal to it is not drawn again); the others are seeded random draws, so a budget of one is the default.
- Budgets: `lean` = 4 configurations, `tuned` = 8 (the classical budget of the tuning study), each with a total selection time limit of 300 seconds (no new configuration starts after it; the default always runs), inside the 900-second run
  timeout. The number of configurations actually evaluated is recorded per run; a selection cut by time is a time-budgeted selection, not an eight-configuration one.
- Selection is label-free and uses the training rows only: seeded 70/30 split of the training rows, faults of three kinds (broken correlation, displaced cluster, heavy-tailed noise, none of them an evaluation arm) injected into the
  30 percent, area under the ROC curve on that corrupted part, best configuration refitted on all training rows; ties to the earlier configuration. No test row, label or evaluation arm is read.
- Training seed: every neural configuration is trained with the library default seed (42), as in the neural study, so a selected default configuration reproduces the untuned detector exactly; the run seed drives only the inner split, the draws
  and the injected faults. Network initialisation is therefore not varied here and its instability is not measured.
- Convergence and memory: the autoencoder reports a convergence flag per configuration (training stopped before its iteration limit); the other three have no flag in the library wrapper, so none is recorded for them. Per-configuration memory
  is not traced (it would miss PyTorch tensors); the run-level peak resident memory of the executor is the memory measure.
- Checkpointing: each selection writes one JSON line per evaluated configuration to a durable folder (`ETL_TUNING_CHECKPOINT_DIR`) keyed by detector, budget, seed and a digest of the training data; a run killed by the timeout and
  repeated by the runner resumes from its stored configurations. Every attempt stays in the attempt log.
- Provenance: the run record stores the search space, budget, seed, time limit, every trial (parameters, status, area, seconds, convergence flag) and the chosen configuration.

## Population and design

- Panel: the 16 tables of the fifth exploratory study (exposed, none in the protected reserve, checked against `reserved_holdout.json` by the spec tool) with at most 20,000 training rows, so that eight configurations fit in the time limit:
  openml_45918, 197, 40536, 41486, 46467, 198, 981, 42183, 47059, 45580, 46164, 43642, 44311, 574, 46147, 43963. Only table sizes were read to choose them; the limit was set from a cost probe (below), not from any
  detection result. Each table is its own cluster. Convenience panel of exposed real tables, mostly small OpenML tables.
- Variants per detector: library default (re-run, to pair cost and results under the same machine state; it repeats the neural study on identical injections), lean (4) and tuned (8). 4 detectors x 3 variants = 12.
- Main series: owner seed 207645263 (injections identical to the fifth to seventh studies), arms registered anomalies, scale 3 and shift 2 standard deviations: 16 x 3 x 12 = 576 runs. Replicates: owner seeds 20261221 and 20261222 (those of
  the tuning study, so the injections of the shared tables equal the classical replicates), registered and shift-2 arms, the 8 smallest tables: 8 x 2 x 12 = 192 runs each. Total planned 960 unique configurations; attempts counted separately.
- Classical comparison: the tuned and default runs of isolation forest, LOF, kNN and HBOS of the tuning study on the same tables, arms and owner seeds (stored; no new classical run).
- Execution: unit executor through the campaign runner in a clean clone at the registering commit, timeout 900 seconds, CPU, the environment of the lock (Python 3.11.17, numpy 2.4.6, pandas 3.0.6, torch 2.14.1, PyOD 3.6.7), one thread per worker.
  Workers share the machine with the fit-cap study and other jobs: seconds and memory are not isolated timings. Failed and timed-out runs are logged and counted; nothing is re-run with other settings.

## Pre-registered analysis (fixed here, before any tuned neural result exists)

1. Outcomes. Primary: recall at the 1 percent alert budget of the registered positive rule. Secondary, from the stored scores and truth: area under the ROC curve, average precision, false-alert share at the budget and its lift over the
   positive rate (the calibration stand-in; there is no train-calibrated threshold in the stored scores); seconds and peak resident memory of the run; per run the configurations evaluated, their status, inner-validation areas, seconds and
   convergence flags, and the selected configuration.
2. Denominators. A run that failed, timed out or has no result enters the primary analysis with recall 0; the same analysis on complete pairs is reported beside it. Every non-completed attempt and every configuration with status
   failed, non_finite_scores, over_time or not_run is tabulated per detector variant.
3. Contrasts, paired by (table, arm): d1 = recall(tuned 8) - recall(default); l1 = recall(lean 4) - recall(default); d2 = recall(tuned 8) - recall(lean 4). Pooled estimand: mean over the four detectors, then over tables. Primary: pooled d1 on
   the registered arm. Secondary: each detector, each other arm, the family maximum (best of the four per variant), and the same contrasts for area, average precision and false-alert share. Intervals: 90 percent cluster bootstrap over tables
   (2,000 resamples, seed 20261220). Reading rule: "improves" if the lower limit is above 0, "reduces" if the upper limit is below 0, otherwise "no detectable change". No test, no multiplicity correction, no confirmatory claim.
4. Budget sensitivity. Mean gain per added configuration of d1 / (configurations evaluated by tuned - 1) against l1 / (configurations evaluated by lean - 1), with the bootstrap interval of their difference; reported as diminishing returns only if the
   upper limit is below 0. The configurations actually evaluated, not the nominal budgets, are used.
5. Neural versus classical tuning. On the tables and arms shared with the tuning study (registered, scale 3 and shift 2; the main seed), the pooled neural d1 minus the pooled classical d1 (tuned 8 minus default of the tuning study), bootstrap over
   tables; share of runs in which the default configuration was selected, for each family; mean inner-validation gain; cost multiple (median run seconds of tuned over default) for each family.
6. Seed sensitivity. For the registered and shift-2 arms of the 8 replicate tables, per (table, detector) the three owner seeds give three values of d1: between-seed standard deviation, share of cells with the same sign in all three seeds,
   ratio of the between-seed to the between-table standard deviation of the seed-mean d1. The seed changes the injection and the selection together; network initialisation is not varied.
7. Does the inner selection transfer? As in the tuning study: mean inner gain (chosen minus default inner area) and its rank correlation across (table, arm) cells with the outer recall gain of the same run, per family.
8. Time budget. Per detector: median and maximum number of configurations evaluated for the tuned budget, the share of selections cut by the time limit, the median selection seconds and run seconds of each variant, and the share of runs resumed from a checkpoint.
9. Convergence. For the autoencoder: share of trial configurations that stopped before their iteration limit by configuration, and whether the chosen configuration converges more often than the default. For the other detectors the flag does not
   exist and this is stated.
10. Contrast b of the design. Contrast b of the neural study (best classical minus best neural detector, per table and arm) recomputed with the best of the four tuned neural variants and the stored classical results at their defaults and tuned;
    reported as a sensitivity of the design planning figures to neural tuning. It registers nothing for the freeze record.

## Limits stated in advance

Four neural detectors, one search space each, budgets of 4 and 8 configurations under a 300-second selection limit, 16 exposed tables of at most 20,000 training rows (the large tables where neural cost matters most are not covered), CPU, loaded
machine, one network seed. A conclusion holds for these tables, detectors and spaces and says nothing about the protected reserve or about the best a neural detector can achieve; library defaults and a small search are not a bound.
The selection never sees the evaluation arms' fault kinds, so a gain is a gain of the label-free engine, not of labelled tuning.

## What was known before registration

The results of the first to seventh studies (neural defaults and classical tuning on the same tables and injections) were known and shaped the question; no tuned neural result on a real table existed. A cost probe ran the four tuned detectors with
eight configurations on two exposed tables (openml_197, 5,839 training rows; openml_44311, 10,227 training rows; registered arm) before registration to size the panel: on the first table the runs took 16 to 95 seconds on a loaded machine, and the
selections completed all eight configurations; the second table's runs were not awaited. The probe results of recall were not used. Tuned neural detectors were otherwise exercised on synthetic frames only (unit tests).
