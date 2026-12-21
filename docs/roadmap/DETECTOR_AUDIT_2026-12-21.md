# Detector applicability and reliability audit (2026-12-21)

Audit for the detector-ecosystem issue (#338, depends on #302 and #330). It reads the committed inventory
(`verification/evidence/detector_inventory_2026-12-20/inventory.json`, regenerated today), the applicability
matrix, the exploratory studies of 2026-12-04 to 2026-12-21, the isolated cost measurements, the neural reliability
probes and the leakage tests, and records what each detector can and cannot be used for. It adds no detector and
changes no historical default. Evidence class of every performance statement: injected faults on real tables.

## The "18-method core"

No committed document lists eighteen methods. The phrase comes from the council record and the owner brief of
2026-12-11 (`docs/maintenance/traceability/issue_plan_new.json`, item DE-01) and the roadmap audit repeats it. The
repository implements 17 comparable detectors (3 rules, 8 classical, 6 neural; `verification/detector_inventory.md`)
and 3 unit-specific deterministic rules (sequence constraints, foreign-key integrity, schema-path rules), 20
registered in all. Coverage against an unenumerated eighteen cannot be verified, and the audit does not invent
the missing entry to reach the number: the inventory is the definition of the covered set, and a detector is added
only with an applicability rule. The next step is a one-line owner-approved enumeration, not code.

## Per-detector record (tabular unit unless stated)

Common to every learned detector: input is the engine's typed numeric frame (training-fitted imputation, scaling and
encoding), scores are oriented so larger is more anomalous, and the evaluation alerts the top-k rows of the
registered budget, so no threshold is fitted on test rows or labels (the standalone contamination setting uses the
training prevalence). A run needs at least 1,000 test units and ten positives at the budget (engine floor), so at
least about 6,700 rows in all. Reproducibility is from the probes of 2026-12-21 (three tables); size limits from
`verification/detector_inventory.md` and the cost study.

| Detector | Family | Training size handling and cost | Tuning space | Convergence and reproducibility | Main limitation or failure mode |
|---|---|---|---|---|---|
| zscore, iqr | rule | none; about 0.03 to 2.4 s end to end | none (fixed 3 sigma, 1.5 IQR) | deterministic | univariate, numeric only; blind to categorical and format faults |
| great_expectations | rule suite | none; slowest rule suite (median 5.7 s loaded) | none | deterministic; reached as `rule_set=ge_generic` of the rule baseline | non-null and 0.1 and 99.9 percent range per column only: zero recall on unseen categories and broken formats |
| isolation_forest | classical | none; about 0.3 to 3.5 s | 4 trees x 3 sample sizes | stochastic with seed; deterministic rerun | near-zero recall on this study's row faults; encoded features lower it further |
| lof, knn | classical | skipped above 50,000 training rows in the pool study; knn 12.8 s uncapped at 73,617 rows | 5 x 2 each | deterministic | cost grows with rows; cap or sample large tables |
| ocsvm | classical | skipped above 20,000 rows (cubic cost); evaluated in the labelled-pool study only | none | not run in the executor | not constructible there: a registry decision, not an oversight (cost, 16 pool datasets skipped); add only with a cap rule |
| ecod, copod, pca | classical | none; pca 0.04 to 2.8 s | none | deterministic | no tuning space; run at defaults only |
| hbos | classical | none | 4 bins x 3 alphas | deterministic | histograms ignore feature interactions |
| autoencoder | neural | 20,000 rows in the pool study; 0.4 to 21 s uncapped | learning rate, bottleneck, iterations | exposes convergence and iteration count; converged in all measured runs; bit-identical reruns | ranking unstable across seeds (rank correlation 0.43 to 0.75; one seed collapsed to recall 0) |
| vae | neural | 20,000 rows; 6 to 12 s | epochs, latent size, rate | bit-identical reruns | not converged on the synthetic check; no flag exposed |
| deep_svdd | neural | 20,000 rows; 5 to 10 s | epochs, layers, rate | reruns never bit-identical (unseeded Python and numpy generators); ranking and recall stable under reruns, not across seeds (0.36 to 0.70) | more epochs do not improve it on real tables; a seeded class exists (`SeededDeepSVDD`) |
| dif | neural | 20,000 rows | none | bit-identical reruns | no tuning space; defaults only |
| ae1svm | neural | 20,000 rows; slowest to fit (10 to 25 s per default fit in the probes) | none | bit-identical within a thread setting, not across thread settings | no tuning space; cost grows with epochs; no degradation with training length on real tables |
| lunar | neural | 20,000 rows; 10 to 24 s uncapped; scoring 26 to 53 ms per 1,000 units | rate, epochs, neighbours | bit-identical within a thread setting; stable across seeds | largely mirrors its nearest-neighbour base: same floors and ceilings as knn in 134 of 161 matched runs |
| sequence_constraints, fk_integrity, schema_path_rules | unit rule | deterministic; defined for one unit each (P-SEQ, P-REL, P-NEST) | none | deterministic | applicable to exactly one unit; pending unit approval for real data |

## Preprocessing, thresholds and training constraints

Preprocessing is shared and fitted on the training partition only (`TypedTabFeaturizer`; `NumericOnly` and `Encoded`
in the rules-versus-models study). Thresholds: no detector selects a threshold from validation or test labels; the
evaluation uses a top-k alert budget, so the contamination setting does not affect the reported recall. Training
constraints: the engine's fit cap (executor option, P-TAB only) and the registered size skips above. Computational
constraints are in `verification/studies/isolated_cost_results_2026-12-21.md`: every measured cell fit the largest table
(73,617 rows) within seconds to a minute at its measured setting (neural detectors capped at 5,000 rows there);
uncapped neural detectors were measured only up to 25,000 rows.

## Leakage verification through the integrated engine

`research/tests/test_engine_leakage.py` (26 tests) drives the real engine on five protocols with a spy detector:
the rows a detector is fitted on do not change when test rows are scrambled, when faults are injected or their
number or operator changes, or when the alert budget changes; a pooled-featurizer negative control is caught;
the alert count depends only on the unit count and the budget; no row is fitted and scored at once; the chronological
split keeps its boundary windows; tuned selection through the engine sees training rows only. This extends the
historical controls of the thesis-correction issue on detector definitions and leakage (#89: train-only replays of
the labelled pool, typed injection and chronological studies, `research/tests/test_leakage.py` for event splits) from
detector classes and replays to the engine path that every exploratory study uses. It does not cover: the duplicate
multiplicity feature, computed inside each scored frame (label-free, transductive), the shared parent table of the
relational protocol, or hyperparameter selection on real labels (none exists: selection is label-free).

## Known failure modes recorded

- A test partition whose only numeric column is constant breaks the registered fault operator (it falls back to
  inserting a code into the first column).
- Misaligned-field faults changed no cell on some tables (two tables in the comparison study; 26 planned runs): the
  engine refuses these as ineffective injections, and the analysis excludes them as not applicable.
- Row operators of the tabular unit were numeric only until the text operators of 2026-12-21; the registered fault
  family and the older studies remain numeric.
- Isolation forest recall is near zero on the injected row faults under both representations; its tuning gain is small.

## Inventory gap dispositions

| Gap (detectors) | Disposition |
|---|---|
| Not constructible in the executor: ocsvm | Kept out by decision (cubic cost, skipped on 16 pool datasets); to run it, add a size cap first |
| Not constructible: great_expectations | Resolved: reached as the generic rule set of the rule baseline (inventory field `executor_route`) |
| No tuning space: ae1svm, copod, dif, ecod, ocsvm, pca | Not scientifically unsuitable, only unfinished; copod and ecod have no hyperparameters worth tuning, ae1svm, dif and pca are candidates; no space is invented without a study |
| Defaults only on real tables: ae1svm, copod, dif, ecod, pca | As above |
| Never run with a fit cap: the same six | The cap study covered eight others; a cap on these is a scope choice, not a defect |
| Not converged on the synthetic check: ae1svm, dif, deep_svdd, vae | On real tables more training does not improve Deep SVDD or AE1SVM (probe); not a default to change |
| Convergence reporting | Only the autoencoder exposes it; the probes judged the others by quality against training length |

## Acceptance criteria of #338

- Each detector has applicability, training constraints and convergence checks: applicability, constraints and
  failure modes are recorded for all 20; convergence checks exist for the autoencoder (flag), Deep SVDD and AE1SVM
  (length sweep), and LUNAR (decomposition); VAE, DIF, the classical detectors and the rules have none beyond
  deterministic reruns. Not met in full.
- Leakage tests pass: met for the engine path; see the unchecked cases above.
- Inventory is versioned: met.
