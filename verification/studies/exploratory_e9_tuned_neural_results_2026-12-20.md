# Results: label-free tuning of four neural detectors on sixteen exposed tables (2026-12-20)

Registration: `verification/studies/exploratory_e9_tuned_neural_2026-12-20.md` (analysis fixed before any tuned-neural outcome was read; the analysis tool was written after registration and before any result was inspected). Analysis:
`verification/evidence/exploratory-e9-tuned-neural-2026-12-20/analysis/tuned_neural_report.json` (`tools/tuned_neural_analysis.py`). Raw runs, attempt logs and selection checkpoints: durable store `scientific-artifacts/exploratory_e9_2026-12-20_{main,seed2,seed3}/`.
Exploratory; sixteen exposed tables with at most 20,000 training rows; the protected reserve was not opened.

## Completeness and failures

Main series 576 planned runs (16 tables, registered, scale 3 and shift 2 arms, autoencoder, VAE, deep SVDD and LUNAR, each as library default, lean search of 4 configurations and tuned search of 8), all completed; two replicate series of 192 runs (eight tables, registered and shift-2 arms), all completed.
No run timed out, failed or was retried. The search has a 300-second limit: it cut the search short in 1 run of tuned deep SVDD and in 3 runs of tuned LUNAR (fewer than eight configurations were evaluated there; the default configuration is always evaluated first). The machine was shared with other campaigns.

## Does tuning help? (recall at the 1 percent budget; mean over four detectors; 90 percent cluster bootstrap over 16 tables)

| Arm | tuned (8) minus default | lean (4) minus default | tuned minus lean |
|---|---|---|---|
| registered | +0.001 (-0.007, +0.011), no detectable change | +0.011 (-0.007, +0.032), no detectable change | -0.010 (-0.029, +0.005), no detectable change |
| scale 3 | +0.008 (-0.023, +0.034), no detectable change | -0.008 (-0.032, +0.014), no detectable change | |
| shift 2 | +0.044 (+0.014, +0.079), improves | +0.023 (-0.006, +0.055), no detectable change | |

Per detector, tuned minus default on the registered arm: autoencoder +0.032, VAE +0.011, deep SVDD -0.037, LUNAR 0.000; on the shift-2 arm VAE +0.072, deep SVDD +0.071, autoencoder +0.034, LUNAR -0.001. The best detector of each table gains +0.030 (+0.006, +0.067) on the registered arm.
LUNAR's registered-arm recall is identical for the three variants on every table: nine of its sixteen runs sit at the ceiling (recall equal to the highest recall the budget allows) and four at zero, so this arm cannot show a LUNAR effect; the scores do change with the settings (checked on a synthetic frame).
Area under the ROC curve reads "reduces" for the pooled tuned-minus-default contrast on the registered arm (-0.011) while recall does not move, and average precision shows no detectable change: the label-free selection improves its own criterion (inner area) without improving the benchmark's recall at the 1 percent budget, except for the small-shift arm.

## Budget, defaults chosen, transfer, stability

- Budget sensitivity (gain per additional evaluated configuration, registered arm): -0.004 (-0.011, +0.002), diminishing returns not declared; a budget of 4 and of 8 configurations are not distinguishable.
- The default configuration was chosen by the selection in 12 of 48 runs for the autoencoder, 12 of 48 for deep SVDD, 13 of 48 for LUNAR and none of 48 for the VAE.
- Neural against classical tuning on the same tables (gain from tuning, registered arm): neural +0.001, classical +0.009, difference -0.007 (-0.027, +0.009); on the shift-2 arm neural +0.044 against classical +0.004, difference +0.040 (+0.012, +0.071): tuning helps neural detectors more than classical ones only for the small shift.
- Transfer of the inner selection: mean gain on the inner validation area +0.010 (tuned) against +0.018 on the real faults, rank correlation 0.24 over 192 runs (lean 0.23): the label-free criterion transfers weakly, as for the classical detectors.
- Seed sensitivity (registered arm): between-seed standard deviation 0.023 against 0.021 between tables, ratio 1.10, same sign in 72 percent of cells (shift-2 arm: 0.039 against 0.027, 53 percent). A single tuned run is as variable as the difference between tables.
- Cost: tuned runs take 1.8 to 2.6 times the default's median seconds (autoencoder 3.0 default, 4.9 lean, 5.2 tuned; VAE 19, 49, 47; deep SVDD 16, 31, 41; LUNAR 28, 45, 53), with median peak memory unchanged within 5 percent. Convergence is reported only by the autoencoder (80 of 80 default runs converged; 75 of 80 chosen
  configurations and 717 of 960 evaluated trials converged); the other wrappers report no flag.

## What this supports, and what it does not

- Label-free tuning under a budget of four or eight configurations did not detectably change the recall of neural detectors at the 1 percent budget on these tables, apart from a gain on the small shift; the search budget is not shown to matter. This does not show the best achievable neural performance: the space is small, library
  defaults and epoch counts are searched only coarsely, one network seed per run, CPU, and the criterion is synthetic faults. Do not read the result as "neural detectors cannot be improved".
- Selection between configurations is noisy (the same tuning run differs by seed as much as tables differ), so a single tuned run is not a stable improvement.
- Sixteen small exposed tables, three arms, defaults of four neural detectors; ceiling and floor effects limit what some arms can show. Hypothesis-generating; nothing here changes the confirmatory protocol, sizing or reserve.

## Note on the tunable autoencoder (2026-12-21)

The tuned runs of this study were executed with a version of the library autoencoder that accepted the learning rate and the bottleneck width. That change has since been moved out of `src/` into `research/engine_tuning.py` (`TunableAutoencoder`), so the library detector and every archived run keep their original source fingerprint. At the defaults (0.001 and 0.5) the network, its seed and its scores are those of the library detector (checked by a test), and the hidden layer sizes are the same integers, so the registered search space and the recorded results are unchanged. The results were not re-run; a replay at the registering commit remains the reproduction check.
