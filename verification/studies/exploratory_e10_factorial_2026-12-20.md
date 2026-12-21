# Registration: factorial pilot of the rule, classical and neural detector families under equal and best-achievable resources (2026-12-20)

Registered before any run of the pilot. Purpose `exploratory`; evidence class exploratory; not confirmatory. The owner approved the study on 2026-12-20. Specs: `verification/evidence/exploratory-e10-factorial-2026-12-20/`
(`study_spec.json` main series, `study_spec_seed2.json` replicate), written by `tools/factorial_pilot_spec.py`. The study does not open the protected reserve, does not change the confirmatory protocol, its sizing or its freeze
record, and uses no label of the evaluated tables for any choice. It is the pilot of the fair comparison of the roadmap issue on rule-versus-model comparison (equal-resource and tuned best-achievable comparisons reported separately).

## Question

When every method gets the same resources, and when every learned method gets a label-free tuned configuration, how do the statistical rules, the constraint rule baseline, the classical detectors and the neural detectors compare, how does the
comparison depend on the type and intensity of the anomaly, and does the ranking of the families change between the two comparisons?

## Design (fixed before any result)

Blocks: 12 exposed tables of the fifth exploratory study with at most 9,800 training rows (none in the protected reserve, checked by the spec tool; only sizes were read): openml_45918, 197, 40536, 41486, 46467, 198, 981, 42183, 47059, 45580,
46164, 43642. Each table is its own cluster and block. Convenience panel of exposed, mostly small OpenML tables.

Factors, all crossed within each table (a full factorial inside blocks; no fraction is needed because the design is balanced and small):

1. Method family (4 levels) with the detectors that represent it: constraint rule (the train-derived constraint baseline `rule_baseline`: nulls, quantile bounds, unseen categories, duplicates), statistical rules (z-score, IQR), classical (isolation forest,
   kNN), neural (autoencoder, VAE). Detectors are nested in families; the family estimate is the mean over its detectors, and the best of the family is reported beside it.
2. Resource level (3 levels): `capped` = every method, rules included, fitted on at most 5,000 training rows at library defaults (the equal-resource comparison; same rows, same alert budget, same injections, no tuning); `uncapped` = all training rows at
   defaults (reference); `tuned` = all training rows and the label-free engine selection among eight configurations of the tuned-neural study (classical detectors: the tuning study's four-detector spaces, time limit 450 s; neural: 300 s) (the
   best-achievable-by-this-engine comparison). Rules have no tuned level: for them `uncapped` is the best-achievable condition, and no domain-informed rule exists here (see the human-cost statement).
3. Anomaly family and intensity (5 arms): the registered positive rule of the table itself, scale by 3 and by 30, shift by 2 and by 8 standard deviations. Operators scale and shift are the two numeric fault families the executor supports on P-TAB;
   the other fault families of the taxonomy are not covered (a limitation).
4. Replicate: a second owner seed on the 5 smallest tables, registered and shift-2 arms.

Seeds: owner seeds 20261225 (main) and 20261226 (replicate), new for this study; no injection of this pilot was seen before. Runs: 12 x 5 x 18 cells = 1,080 (main) + 5 x 2 x 18 = 180 (replicate) = 1,260 unique configurations. Same tables, partitions and injections
across all cells of a table and arm (one seed per table and owner seed), as the executor derives it.

The condition "tuned" was not run on the rules; the condition "capped" caps the rules too (a fit cap applies to the rule baseline's training rows, an addition to the executor of this cycle, tested).
Execution: unit executor through the campaign runner in a clean clone at the registering commit, timeout 900 seconds, CPU, the locked environment (Python 3.11.17, numpy 2.4.6, pandas 3.0.6, torch 2.14.1, PyOD 3.6.7), one thread per worker, a durable
checkpoint folder for tuned selections. Machines are shared with other jobs: seconds and memory are not isolated timings. Failures and timeouts are logged and counted; nothing is re-run with other settings.

## Human cost of the rules (stated, not measured)

The statistical rules and the constraint baseline are derived from the training rows with no human authoring, so their definition cost here is zero minutes and their maintenance cost is a refit. This is not the cost of a domain-informed rule suite,
which needs a domain owner to state ranges, formats, allowed values and cross-column constraints (the roadmap's oracle condition); such a suite is not implemented for these tables and its comparison stays a limitation. No claim is made about
equal information: the rules here use no knowledge the models lack.

## Pre-registered analysis (fixed here, before any pilot result exists)

1. Outcome. Primary: recall at the 1 percent alert budget of the registered positive rule, per run. Secondary: area under the ROC curve, average precision, false-alert share at the budget and lift over the positive rate (calibration stand-in), seconds and
   peak resident memory of the run.
2. Denominators. Every planned cell is in the denominator; a run that failed, timed out or has no result enters with recall 0; the analysis on complete pairs is reported beside it; failures, timeouts and attempts are tabulated per cell.
3. Two comparisons, reported separately, for each arm and pooled over the five arms: the equal-resource comparison (all families at `capped`) and the best-achievable comparison (rules at `uncapped`, learned families at `tuned`). Contrasts of family means,
   paired by table: classical minus neural, classical minus statistical rules, neural minus statistical rules, classical minus constraint rule, neural minus constraint rule; the same with the best detector of the family. Intervals: 90 percent cluster bootstrap over
   tables (2,000 resamples, seed 20261220). Reading rule: "first is higher" if the lower limit is above 0, "first is lower" if the upper limit is below 0, otherwise "no detectable difference". No test, no multiplicity correction, no confirmatory claim.
4. Resource interaction. For each contrast of item 3: the best-achievable contrast minus the equal-resource contrast (difference of differences), with the same bootstrap; "the ranking changes" is declared for a pair of families only if the two contrasts have
   opposite reading and the interval of their difference excludes 0.
5. Anomaly family and intensity. For each family, at each resource level: scale (mean of its two intensities) minus shift (mean), and high minus low intensity within each operator, with the same bootstrap; the family-by-operator interaction is the difference
   of these between two families. The registered arm is reported separately and is not pooled into the scale and shift contrasts.
6. Variance shares. On learned detectors only (the design is balanced there): table-centred recall of the family x resource level x arm cell means (means over the two detectors of a family), decomposed by sequential sums of squares into family, resource level,
   arm and their two-way interactions; shares with 90 percent table-bootstrap intervals.
7. Rankings. Mean recall per detector under each resource level and arm, ranks and Kendall's tau between the equal-resource and the best-achievable ranking.
8. Cost. Median seconds and peak memory per cell, the cost multiple of `tuned` over `capped` and over `uncapped` per family, failure and timeout shares.
9. Replicate. On the 5 shared tables and the registered and shift-2 arms: sign agreement of the item-3 contrasts between the main and the replicate series, and the between-series difference of each family mean.

## Limits stated in advance

Twelve exposed small tables, two numeric fault operators, eight detectors in four families, label-free tuning with eight configurations, library defaults otherwise, one network seed, CPU, shared machine. The constraint baseline is the only rule that uses
categorical and duplicate information; the statistical rules use numeric columns only. A conclusion holds for these tables and conditions and says nothing about the protected reserve, natural anomalies, other fault families, domain-informed rule suites or the best
achievable performance of any family.

## What was known before registration

The results of the first to seventh studies (defaults and, for four classical detectors, tuned configurations of these detectors on exposed tables) were known and shaped the design; the fit-cap and tuned-neural studies (registered the same day) were running and
their results were not read. No result of this pilot existed. The software was exercised on synthetic frames only (unit tests of the cap on rule and learned detectors, the tuned detectors and the spec).
