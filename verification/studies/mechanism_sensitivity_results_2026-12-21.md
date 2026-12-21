# Mechanism-sensitivity study: results (exploratory, 2026-12-21)

Protocol: `docs/roadmap/MECHANISM_SENSITIVITY_PROTOCOL_2026-12-21.md` (registered at commit 970addd7 before any run). Evidence class: controlled injected faults on real tables; not natural anomalies, not incidents. Data: `verification/evidence/mechanism-sensitivity-2026-12-21/analysis/mechanism_report.json`; raw runs in `scientific-artifacts/mechanism_sensitivity_2026-12-21_{primary,replicate}/` with `MANIFEST-mechanism-sensitivity.sha256` (7,116 files, verified). Six exposed tables, three learned detectors (encoded representation, 5,000-row cap) and two rule baselines, 600 planned runs per seed.

## Accounting

| Seed | Completed | Not applicable | Failed | Missing |
|---|---:|---:|---:|---:|
| primary (20261229) | 585 | 15 | 0 | 0 |
| replicate (20261230) | 590 | 10 | 0 | 0 |

Not applicable: collective_shift on the widest table (the validator found the group of 75 nearest neighbours no tighter than a random group in 42 standardized numeric columns; 10 runs primary, 5 replicate) and misaligned_fields on that table (the exchange changed no cell in the chosen rows; 5 runs per seed). Two further tables carry no numeric column or no ordered pair, so numeric-only mechanisms are absent there by design. No run failed, so the complete-pairs reading equals the primary reading exactly.

## Mean recall at the one percent budget (mean over tables where the mechanism applies)

| Mechanism, level | iforest | knn | autoencoder | generic rules | train rules |
|---|---:|---:|---:|---:|---:|
| shift 2 / 4 | .01 / .01 | .03 / .20 | .12 / .27 | .17 / .20 | .11 / .19 |
| scale 10 / 30 | .00 / .00 | .55 / .68 | .59 / .68 | .28 / .30 | .23 / .23 |
| shift_correlated 2 / 4 | .01 / .02 | .02 / .18 | .09 / .24 | .25 / .42 | .41 / .54 |
| collective_shift 2 / 4 | .00 / .00 | .02 / .19 | .04 / .33 | .16 / .26 | .10 / .17 |
| missing_random | .00 | .25 | .47 | .32 | .21 |
| missing_conditional | .02 | .30 | .52 | .40 | .27 |
| disguised_missing | .01 | .72 | .78 | .30 | .27 |
| duplicate_row | .01 | .01 | .05 | .01 | .12 |
| near_duplicate_row .05 / .25 | .01 / .01 | .00 / .00 | .01 / .01 | .08 / .09 | .05 / .06 |
| misaligned_fields | .02 | .42 | .42 | .37 | .46 |
| order_violation | .01 | .77 | .78 | .39 | .65 |
| invalid_category | .03 | .45 | .65 | .00 | .23 |
| malformed_format | .00 | .29 | .52 | .01 | .21 |
| representation_variant | .01 | .26 | .54 | .01 | .18 |
| text_typo | .01 | .26 | .49 | .01 | .17 |

## Paired contrasts (alternative minus reference; mean over tables, 90% bootstrap interval, primary seed; replicate in the last column)

| Contrast | Alternative level | Mean difference [90%] | Rank agreement | Gap sign flips | Replicate |
|---|---|---|---:|---:|---|
| additive to multiplicative | scale 10 | +0.245 [0.152, 0.335] | 0.37 | 5/6 | +0.225 |
| | scale 30 | +0.208 [0.114, 0.299] | 0.56 | 3/6 | +0.197 |
| one column to joint columns | shift_correlated 2 | +0.069 [0.036, 0.099] | 0.59 | 2/6 | +0.042 |
| | shift_correlated 4 | +0.105 [0.056, 0.149] | 0.66 | 3/6 | +0.082 |
| independent to collective rows | collective_shift 2 | -0.037 [-0.062, -0.013] | 0.92 | 0/5 | -0.026 |
| | collective_shift 4 | -0.014 [-0.058, 0.030] | 0.88 | 3/5 | -0.020 |
| random to conditional missingness | missing_conditional | +0.054 [0.009, 0.118] | 0.92 | 0/6 | +0.031 |
| exact to near duplicate | near_duplicate 0.05 | -0.011 [-0.031, 0.008] | 0.30 | 3/6 | -0.021 |
| | near_duplicate 0.25 | -0.007 [-0.023, 0.008] | 0.40 | 3/6 | -0.020 |
| swap to order violation | order_violation | +0.214 [0.130, 0.288] | 0.84 | 0/5 | +0.218 |
| format to representation | representation_variant | -0.008 [-0.023, 0.006] | 0.95 | 1/6 | -0.029 |
| format to typo | text_typo | -0.020 [-0.036, -0.003] | 0.95 | 1/6 | -0.047 |
| code to typo | text_typo | -0.085 [-0.133, -0.044] | 0.82 | 1/6 | -0.054 |
| placeholder to blank | missing_random | -0.167 [-0.232, -0.094] | 0.60 | 3/6 | -0.151 |

Replicate seed: the sign of all 14 main effects agrees; the mean absolute change of a main effect is 0.017. Registered materiality (mean at least 0.10 with an interval excluding zero, or mean rank agreement below 0.6, or a learned-minus-rules gap flipping in more than half of the tables) agrees on 11 of 14 contrasts; it differs for the joint shift at both levels and for the collective shift at level 4, all near the thresholds.

## Reading (descriptive, six tables, no tests)

1. The generator matters. Replacing an additive shift by a multiplicative factor raises mean recall by about 0.2 and moves the rank order of the five detectors (agreement 0.37 to 0.56); the learned detectors gain, the rule baselines do not. Replacing a column exchange by a reversal of an ordered pair raises recall by about 0.21. Replacing a placeholder by a true blank lowers recall by about 0.16 to 0.17 and cuts the learned-detector advantage.
2. The ranking of learned versus rules depends on the mechanism. A joint shift of correlated columns lowers the learned-minus-rules gap by 0.21 to 0.29 relative to a one-column shift: the training-fitted rules (0.41 to 0.54) beat the learned detectors (0.01 to 0.24) there, while learned detectors lead on scale, placeholders and text changes. An exploratory conclusion about "rules versus models" therefore holds for a mechanism, not for a fault type.
3. Several changes are small. Exact against near duplicates, the choice of random or conditional missingness, the typo, case and format variants and the group shift against independent rows move main effects by 0.05 or less in either direction. Their rank agreement is low only for duplicates, where every detector is near zero recall and the rank order is noise; the registered materiality rule flags those two contrasts, and the reading above is that no detector finds duplicate rows, under either mechanism.
4. Intensity: from shift 2 to 4 recall rises (knn .03 to .20, autoencoder .12 to .27) with the same pattern for the joint and group shifts; a near duplicate moved from 0.05 to 0.25 spreads changes nothing, which says the perturbation size is not what hides near duplicates from these detectors.
5. Isolation forest on the encoded representation is at or near zero everywhere, as in earlier exploratory studies.

## Not studied and limits

Prevalence, training contamination and ground-truth definition were not run (no engine support; see the protocol). Six tables, two seeds and one detector family per cell do not estimate between-table variation beyond the bootstrap shown; intervals are descriptive. The two high-dimensional or text-heavy tables restrict which mechanisms apply. Intensities of different mechanisms are not commensurable, so the pairing by rank is a design choice. Results concern injected faults and say nothing about natural anomalies or real incidents. The historical column exchange labels some rows that it does not change (2 of 20 and 5 of 75 labelled rows on two tables in the earlier comparison; refused outright on the widest table here), so earlier recall figures for that fault carry a small ceiling.
