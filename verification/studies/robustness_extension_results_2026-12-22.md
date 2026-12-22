# Robustness extension: results (exploratory, 2026-12-22)

Protocol: `docs/roadmap/ROBUSTNESS_EXTENSION_PROTOCOL_2026-12-22.md`, registered before the runs. Evidence class: controlled injected faults on six real tables (a convenience panel, each table its own cluster). Data: `verification/evidence/robustness-extension-2026-12-22/robustness_report.json`; raw runs in `scientific-artifacts/robustness_extension_2026-12-22_{primary,replicate}/`.

## Accounting

Primary seed 510 of 510 completed; replicate seed 510 of 510 completed. No failure, timeout or exclusion.

A first attempt at the merge commit of the registration was aborted and is kept (`aborted_robustness_extension_..._attempt1_factors_not_forwarded`): the campaign runner did not pass the prevalence, contamination and label settings to the run process, so the authorization check refused every factor run, and the validator of the corrected column exchange wrongly rejected swaps between an integer and a decimal column. Both defects were fixed (commit 98b5fb82) before the runs reported here. Design and specifications are unchanged.

## Severity: ROC area (primary seed)

| Cell | Isolation forest | k-nearest neighbours | Autoencoder | Generic rules | Training rules |
|---|---:|---:|---:|---:|---:|
| additive shift 2 | 0.59 | 0.76 | 0.75 | 0.61 | 0.68 |
| additive shift 4 | 0.60 | 0.81 | 0.83 | 0.72 | 0.81 |
| additive shift 6 | 0.60 | 0.85 | 0.89 | 0.77 | 0.86 |
| additive shift 8 | 0.60 | 0.89 | 0.93 | 0.80 | 0.89 |
| joint shift 2 | 0.54 | 0.72 | 0.72 | 0.74 | 0.79 |
| joint shift 4 | 0.58 | 0.79 | 0.82 | 0.84 | 0.88 |
| joint shift 6 | 0.61 | 0.84 | 0.90 | 0.87 | 0.91 |
| joint shift 8 | 0.62 | 0.89 | 0.94 | 0.88 | 0.93 |

Detection rises with severity for every method except isolation forest, which stays near chance. On the joint shift the rules fitted on training rows lead up to level 6; at level 8 the autoencoder is level with them.

## Prevalence of faults in the test rows: ROC area

| Cell | Isolation forest | k-nearest neighbours | Autoencoder | Generic rules | Training rules |
|---|---:|---:|---:|---:|---:|
| additive shift 4, about 1% | 0.60 | 0.81 | 0.83 | 0.72 | 0.81 |
| additive shift 4, 5% | 0.56 | 0.78 | 0.83 | 0.72 | 0.80 |
| additive shift 4, 10% | 0.56 | 0.79 | 0.83 | 0.72 | 0.80 |
| missing at random, about 1% | 0.54 | 0.80 | 0.97 | 0.82 | 0.83 |
| missing at random, 5% | 0.56 | 0.80 | 0.96 | 0.82 | 0.83 |
| missing at random, 10% | 0.56 | 0.81 | 0.96 | 0.82 | 0.84 |
| corrected column exchange, about 1% | 0.59 | 0.81 | 0.84 | 0.67 | 0.75 |
| corrected column exchange, 5% | 0.60 | 0.81 | 0.85 | 0.68 | 0.75 |
| corrected column exchange, 10% | 0.59 | 0.81 | 0.84 | 0.68 | 0.76 |

The ROC area barely moves with prevalence (largest change for any method other than isolation forest: under 0.05), as expected for a ranking measure.

## Prevalence: recall divided by its ceiling

| Cell | Isolation forest | k-nearest neighbours | Autoencoder | Generic rules | Training rules |
|---|---:|---:|---:|---:|---:|
| additive shift 4, about 1% | 0.01 | 0.20 | 0.27 | 0.20 | 0.25 |
| additive shift 4, 5% | 0.09 | 0.30 | 0.41 | 0.42 | 0.48 |
| additive shift 4, 10% | 0.11 | 0.31 | 0.44 | 0.55 | 0.56 |
| missing at random, about 1% | 0.00 | 0.26 | 0.54 | 0.32 | 0.25 |
| missing at random, 5% | 0.03 | 0.55 | 0.83 | 0.59 | 0.63 |
| missing at random, 10% | 0.08 | 0.71 | 0.90 | 0.66 | 0.76 |
| corrected column exchange, about 1% | 0.01 | 0.44 | 0.48 | 0.27 | 0.38 |
| corrected column exchange, 5% | 0.02 | 0.81 | 0.80 | 0.38 | 0.68 |
| corrected column exchange, 10% | 0.07 | 0.85 | 0.86 | 0.44 | 0.77 |

This rises with prevalence, but not because detectors improve: with a fixed 1% budget, once faults outnumber alerts the ratio is the precision of the alerts, and precision rises with the share of faulty rows. It must not be compared across prevalence levels as detector quality.

## Contamination of the training rows with the same fault: ROC area

| Cell | Isolation forest | k-nearest neighbours | Autoencoder | Generic rules | Training rules |
|---|---:|---:|---:|---:|---:|
| additive shift 4, clean | 0.60 | 0.81 | 0.83 | 0.72 | 0.81 |
| additive shift 4, 5% | 0.67 | 0.73 | 0.69 | 0.53 | 0.57 |
| additive shift 4, 10% | 0.66 | 0.69 | 0.65 | 0.53 | 0.57 |
| missing at random, clean | 0.54 | 0.80 | 0.97 | 0.82 | 0.83 |
| missing at random, 5% | 0.69 | 0.91 | 0.98 | 0.82 | 0.50 |
| missing at random, 10% | 0.71 | 0.89 | 0.97 | 0.82 | 0.50 |
| corrected column exchange, clean | 0.59 | 0.81 | 0.84 | 0.67 | 0.75 |
| corrected column exchange, 5% | 0.63 | 0.76 | 0.77 | 0.51 | 0.57 |
| corrected column exchange, 10% | 0.62 | 0.74 | 0.74 | 0.50 | 0.56 |

- Contamination removes much of the detection of the additive shift and of the column exchange: both rule baselines fall to about chance on the exchange, and the autoencoder and nearest neighbours lose 0.07 to 0.18.
- For missing values, the training-fitted rules collapse to chance (0.83 to 0.50): a missing value in the training rows removes the not-null constraint. The learned detectors are unaffected or gain.
- So the learned-minus-rules gap depends on contamination, in opposite directions by mechanism.

## Uncertainty and replication

Contrasts are paired by table with 90% cluster-bootstrap intervals. 72 contrasts are material under the registered rule; 71 of them are also material under the replicate seed (78 material there). The sign agrees in 166 of 192 contrasts, the disagreements being differences near zero; mean absolute change 0.021. No tests, no multiplicity adjustment.

## Intended and effective labels

Every completed run passed the effectiveness check, so intended and effective labels coincide here; the ground-truth definition cannot be a source of difference in these results.

## Limits

One factor at a time, two levels each; contamination uses the same mechanism as the test fault, which is the hardest case and not the only plausible one; six tables; three learned detectors capped at 5,000 training rows. Nothing here speaks to natural anomalies or incidents.

## Reproduction check of the base cells

Ten stored base runs of the parent study (one table, all five methods, additive shift 4 and missing at random) were replayed with the current code in a scratch directory: all ten score files are bit-identical to the stored ones.
