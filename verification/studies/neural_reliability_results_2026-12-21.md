# Neural detector reliability: results (2026-12-21)

Exploratory probes under `docs/roadmap/NEURAL_RELIABILITY_PROTOCOL_2026-12-21.md` (run at commit
`c733f63f`; 168 runs, none failed), plus a decomposition of LUNAR's ceiling and floor from the finished neural
studies. Three real exposed numeric tables, six neural detectors at library defaults, one fault draw. Three
tables are descriptive: no interval, no claim beyond these tables. Machine-readable:
`verification/evidence/neural-reliability-2026-12-21/`.

Three properties are kept apart: **deterministic reproducibility** (the same configuration gives the same
scores), **statistical reproducibility** (when scores differ, the ranking, the alerted set and the recall
stay), and **convergence** (more training changes the quality). **Detection performance** is a fourth thing
and is not read from these probes.

## Deterministic reproducibility

Each configuration was fitted four times (two fresh processes, two fits each; six pairs) per table, with
default threads (ten) and with one thread.

| Detector | Identical pairs, default threads | Identical pairs, one thread | Reading |
|---|---|---|---|
| Autoencoder, VAE, DIF, LUNAR, AE1SVM | 18 of 18 | 18 of 18 | bit-identical on every rerun |
| Deep SVDD, library seed only | 0 of 18 | 0 of 18 | never identical |
| Deep SVDD, Python and numpy generators also seeded | 18 of 18 | 18 of 18 | bit-identical |

- **Cause for Deep SVDD**: seeding the Python and numpy global generators, which the library detector does not
  do, removes the difference completely, with or without thread pinning. Thread count is therefore not the cause.
  The earlier observation (four of sixteen Deep SVDD reruns identical in the fit-cap study) is explained by the
  same unseeded generators.
- **Size of the difference** when unseeded: largest score difference 2.4e-6 to 7.0e-2 over the three tables,
  Spearman correlation at least 0.998 and an overlap of the alerted set of 0.97 on the largest table and 1.0 on
  the other two; the recall at the registered budget did not change in any rerun. This is statistical
  reproducibility without deterministic reproducibility: the ranking and the recall are stable, the scores are not.
- **Fix, as a separate class**: `SeededDeepSVDD` in `research/engine_tuning.py` seeds both generators before
  fitting. No historical default, wrapper or result changed; earlier Deep SVDD studies keep their non-identical
  reruns and their statement of weak evidence. Using the seeded class in future studies is a new configuration
  and needs its own registration.

## Across execution configurations (default threads against one thread, same seed)

Autoencoder, VAE and DIF gave identical scores under both settings on all three tables. AE1SVM did not (largest
score difference 0.9 to 22, Spearman 0.986 to 0.991, one table with recall 0.55 against 0.50), LUNAR differed on
two tables (Spearman 0.979 and 0.9999, recall unchanged) and Deep SVDD differed as in its reruns. Each setting is
deterministic by itself for AE1SVM and LUNAR, so the thread count is a hidden part of their configuration: runs that
must be bit-identical need the thread count recorded and fixed. The run scripts of the recent studies set one
thread per process.

## Seed sensitivity (five detector seeds, one thread)

| Detector | Tables where recall changed with the seed | Median pairwise rank correlation (per table) | Remark |
|---|---|---|---|
| Autoencoder | 2 of 3 (one seed collapsed to recall 0 on table 47059 with area 0.73) | 0.43 to 0.75 | least stable ranking |
| Deep SVDD | 2 of 3 | 0.36 to 0.70 | ranking differs strongly across seeds, recall less |
| LUNAR | 0 of 3 | 0.79 to 0.98 | stable |
| AE1SVM | 2 of 3 (small changes, 0.50 to 0.55; 0.059 to 0.088) | 0.98 to 0.99 | stable ranking |

The seed moves the ranking of the autoencoder and Deep SVDD much more than that of LUNAR and AE1SVM, so a single
seed understates their uncertainty; the neural studies already report between-seed spread for some detectors.

## Training length (Deep SVDD and AE1SVM, 0.5, 1, 2 and 4 times the library default epochs)

- **AE1SVM does not degrade with more training on these tables.** Recall is flat on two tables and rises from
  0.029 to 0.059 with more epochs on the third; the ranking area is flat within 0.003 on two tables and
  falls from 0.605 at half the epochs to 0.574 at four times (a loss of 0.03) on the largest. The earlier synthetic check that showed a decline
  (0.75 to 0.71) is not reproduced as a material effect on real tables.
- **Deep SVDD does not improve with more training on these tables.** The synthetic check had shown an
  under-trained default (area 0.82 to 0.95 with four times the epochs); here the area is not monotone in training
  length (0.938, 0.947, 0.899, 0.928 on one table) and recall falls from 0.75 to 0.65 at four times on one table.
  The ranking at two and four times the epochs correlates only 0.47 to 0.81 with the default's ranking on the
  same table: more epochs gives a different ranking, not a better one.
- The probe records no convergence flag for either detector (their wrappers expose none); convergence is judged
  by quality against length, which is flat or non-monotone. "Not converged on the synthetic check" is therefore
  not a defect to fix by raising epochs on real tables; no default was changed.

## LUNAR ceiling and floor (317 existing LUNAR runs, studies of 2026-12-20)

Sixty-seven runs sit at the ceiling (recall equal to the best the alert budget allows), 42 at the floor (zero),
208 between. The decomposition reads them as follows.

- A ceiling is a good outcome, not an artefact: all alerts are true faults and the ranking area is 1.0 at the
  median; in 36 of the 67 the budget itself caps recall below 1 (more positives than alerts).
- A floor is a data or mechanism outcome, not a thresholding one: in 36 of 42 floor runs the ranking area is below
  0.6 (median 0.53), only one ranks the faults well (area above 0.8). The faults are not separable on those
  tables, and the floors concentrate on seven of the 25 tables (for example 8 of 8 on `openml_45580` and
  `openml_574`).
- It is shared with k-nearest neighbours rather than specific to LUNAR: in 161 matched runs the two sit at the
  same position (floor, between, ceiling) in 134, their recalls correlate at 0.87 and the median area difference
  is 0.007. LUNAR adds little over its nearest-neighbour base on these tables.
- It depends on the fault: floors occur in 12 of 152 registered-arm runs, 10 of 65 scale runs and 20 of 100 shift
  runs.

## Limits

Three numeric tables, one fault draw, default configurations, CPU only; the thread comparison is one
setting against ten threads. Other tables or hardware could differ, especially for the ranking spread across
seeds. Not a statement about tuned or capped configurations.
