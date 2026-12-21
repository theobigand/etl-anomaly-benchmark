# Mechanism-sensitivity study: registered protocol (2026-12-21)

Status: registered before any result of this study was observed. Exploratory, controlled injected faults on previously exposed tables. The confirmatory reserve is not used. The owner approved the study and the execution decisions on 2026-12-21 (see `APPROVED_DECISIONS_2026-12-21.md`).

## 1. Question

Earlier exploratory studies generated every fault with one mechanism per fault type (a single-column additive or multiplicative change, a column exchange, a placeholder, a bad code, a malformed string). With the data, the detectors and the number of positives held fixed, does generating the same kind of fault with a different, independent mechanism change:

1. recall at the registered alert budget;
2. the ranking of the detectors;
3. the gap between learned detectors and rule baselines;
4. the effect of intensity;
5. the conclusions of the earlier exploratory studies?

The study does not estimate how well any detector finds natural anomalies. An injected fault is a controlled stimulus. A result here says how sensitive injected-fault benchmarks are to the choice of generator; it is not evidence about naturally occurring anomalies or about real ETL incidents.

## 2. Mechanisms and contrasts

Nine mechanisms were added on 2026-12-21 (`research/injection_mechanisms.py`, identity and version in its registry, each with a definition-based validator in `research/injection_validation.py` that the engine applies to every run). Each is paired with an existing or sibling mechanism that differs in one stated property. Ten contrasts are registered; the reference mechanism comes first.

| Contrast | Reference | Alternative | Property that differs |
|---|---|---|---|
| additive vs multiplicative | shift | scale | the change is an offset, not a factor |
| single vs joint columns | shift | shift_correlated | one column, or up to three columns moved together along their correlation |
| independent vs collective rows | shift | collective_shift | random rows, or a group of mutual neighbours |
| random vs conditional missingness | missing_random | missing_conditional | cells blanked in random rows, or in the upper quartile of a conditioning column |
| exact vs near duplicate | duplicate_row | near_duplicate_row | a copied row is identical, or differs in one numeric cell |
| swap vs order violation | misaligned_fields | order_violation | two columns exchanged in any row, or an ordered pair reversed in rows where the order held |
| format vs representation | malformed_format | representation_variant | a character class break, or a valid second spelling (case, trailing space) |
| format vs typo | malformed_format | text_typo | same pair of text mechanisms against a transposed character pair |
| code vs typo | invalid_category | text_typo | a code never seen in the column, or a plausible mis-spelling |
| sentinel vs blank | disguised_missing | missing_random | a placeholder value, or a true missing cell |

Fault types where a second mechanism would be meaningless in the tabular unit are listed in the inventory (`verification/evidence/fault_inventory_2026-12-21/inventory.json`, field `no_second_mechanism`): none of the other tabular operators currently has a second mechanism that would answer a different question.

Operator levels: scale 10 and 30, shift 2 and 4, shift_correlated 2 and 4, collective_shift 2 and 4 (in standard deviations of the first numeric column; for shift_correlated the Euclidean displacement in standard deviations), near_duplicate_row 0.05 and 0.25 (standard deviations of the perturbed cell), and one level for every operator without an intensity. Intensities of different mechanisms are not commensurable; levels are paired by rank (low with low, high with high), and a reference with one level is paired with each level of the alternative.

## 3. Design

- Tables: the six exposed mixed-type tables of the rules-versus-models comparison (`tools/mechanism_spec.py`). No reserve table is used (`tests/test_exploratory_specs_clear_of_reserve.py`).
- Detectors: iforest, knn and autoencoder on the encoded representation with the cap of 5000 training rows; the seeded Deep SVDD is not part of this study because the comparison it would join did not include it; two rule baselines fitted on the same capped rows (generic expectation suite, constraints learned from the training rows). The domain-oracle rule set is excluded: it reads the clean table and knows no new mechanism.
- Runs: 600 runs per seed (60 arms, 6 tables). The primary study uses owner seed 20261229; an identical replicate uses 20261230.
- Positives and budget: the registered profile (positives = max(20, 1 percent of test units), alert budget = 1 percent). Recall at the budget is the outcome.
- Execution: the campaign runner at the registering commit in a clean clone, one thread per run, 900 s limit, three shards, resumable attempt logs, durable store `scientific-artifacts/mechanism_sensitivity_2026-12-21_*` with a per-study manifest.

Axes not executed in this study, and why: prevalence (the campaign configuration fixes the registered number of positives and no pass-through exists), training contamination (needs engine plumbing and a new configuration field with a digest change), and ground-truth definition (the engine labels rows; a cell-level definition is not supported). They stay open items of the roadmap, not claims of this study.

## 4. Analysis plan

Fixed before results; implemented in `tools/mechanism_analysis.py`, tested on constructed records.

1. Unit of analysis: the table. Per table, recall is the mean over runs of one detector and one operator level.
2. Primary contrast reading: the paired difference (alternative minus reference) per table, mean over tables, 90 percent cluster bootstrap over tables (few clusters; intervals are descriptive). No tests, no multiplicity adjustment.
3. Main effect: the mean over the five detectors. Family interaction: the change of the gap between the mean of the learned detectors and the mean of the rules. Per-detector differences are reported separately.
4. Ranking stability: Kendall agreement between the detector ranks under the two mechanisms, per table, averaged over tables.
5. Intensity: high minus low per operator and detector, reported next to the contrast of the same operators.
6. Seed consistency: the sign of each main effect under the replicate seed.
7. Registered thresholds. A contrast is called material if any holds: the main effect has a 90 percent interval that excludes zero and an absolute mean of at least 0.10 recall; the mean rank agreement is below 0.6; the learned-minus-rules gap changes sign in more than half of the tables. Smaller effects are called small. These thresholds are descriptive aids, not decision rules.
8. Failure accounting: a failed or timed-out run is kept with recall 0 (primary). The complete-pairs reading, which drops pairs with a missing side, is a sensitivity analysis. A run whose fault cannot be injected (refusal of an ineffective injection, or an operator the table cannot carry) is not applicable; it is excluded, counted by operator and table, and never scored 0. A contrast on a table where either side is not applicable skips that table. Clarification recorded on 2026-12-21 while the primary runs were in progress and before any recall was read: a run refused because the independent validator found that the injection does not match its definition (for example, a group of nearest neighbours that is not tighter than a random group in a high-dimensional table) is also not applicable, since the table cannot carry the mechanism as defined; such runs are counted and listed apart.
9. False alerts: at the registered budget the number of alerts equals the number of positives, so the false-alert share equals one minus the recall; it is reported as that identity, not as an independent calibration measure.

## 5. Reading rules

Results describe injected faults. They are never pooled with natural-anomaly, proxy-labelled or documented-incident evidence. "Dataset" means a table; the statistical unit is the table, and tables from one source are not independent. A mechanism change that leaves conclusions unchanged is evidence of robustness to the generator only for the faults generated here.
