# Detector applicability and reliability: completion of the 2026-12-21 audit

This completes `DETECTOR_AUDIT_2026-12-21.md`, which keeps the per-detector record of applicability, training
limits, tuning space and known failure modes. That audit found convergence and reliability checks missing for part
of the detectors. They are now run for all 20 registered detectors and the seeded Deep SVDD class, on synthetic
fixtures only (`tools/detector_checks.py`, figures in `verification/evidence/detector-checks-2026-12-24/`). They show
that a detector runs, orients its scores and repeats itself. They are not performance results.

## What holds for all of them

- Each of the 17 row detectors and the seeded Deep SVDD completed, gave finite scores, ranked planted shifted rows
  high (area under the ROC curve 0.94 or more), stayed finite with a constant column and with a missing value at
  scoring.
- Inductive scoring: scoring a subset of the test rows gives the same scores as scoring them all, to 1e-7 or
  better. No row detector's score depends on which other rows are scored with it.
- Score direction: higher means more anomalous for all.
- Leakage: unchanged, covered by `research/tests/test_engine_leakage.py`; the limits listed in the earlier audit
  (the duplicate multiplicity feature, the shared parent table) remain.

## Convergence

Convergence is only defined for iterative fits.

| Detectors | Fit | What is observed |
|---|---|---|
| zscore, iqr, great_expectations, ecod, copod, hbos, pca, knn, lof, isolation_forest, dif, the three unit rules | closed form, empirical statistics, decomposition, neighbour distances, random trees or untrained representations, declared constraints | convergence does not apply |
| autoencoder | gradient descent | a flag and an iteration count: converged here (281 of 300) |
| vae, deep_svdd, ae1svm, lunar | gradient descent | the wrappers expose no diagnostic: **unavailable**, not "converged" |
| ocsvm | quadratic programme | the wrapper exposes no diagnostic: **unavailable** |

For the four without a diagnostic, training-length sweeps (Deep SVDD, AE1SVM) and the neighbour decomposition
(LUNAR) of 2026-12-21 remain the evidence; VAE has none beyond reruns.

## Reproducibility

- Reruns with the same seed were identical for every detector except the unseeded Deep SVDD (largest difference
  4e-6 here, up to 0.07 on real tables in the earlier probes). The seeded class is identical.
- Across two seeds the autoencoder's ranking correlated 0.33, against 0.94 to 0.99 for the other neural
  detectors. This confirms on a fixture what the probes found on real tables: one seed understates its
  uncertainty.

## Failure modes found or confirmed

- **Principal-component reconstruction can have no signal.** It keeps the components that explain 95% of the
  variance. When that needs every component, the reconstruction is exact and the score is rounding noise (6 of 6
  components, largest score 1.5e-29 here), so the ranking is arbitrary and no error is raised. It happens with few
  numeric columns of similar weight. No default or past result was changed; a result of this detector on such a
  table should be read as uninformative. How many past tables are affected was not measured.
- The foreign-key rule found all 10 injected faults and flagged 2 further units: the two unmatched keys that the
  fixture plants in its clean table on purpose.
- The other two unit rules also found all 10 injected faults and flagged nothing else. These are ceiling checks of
  constraint validation, not detector comparisons.

## The criteria of #338

- Applicability, training limits and failure modes recorded for all 20: met (earlier audit and above).
- Convergence checks: performed for every detector where a diagnostic exists; recorded as not applicable or
  unavailable elsewhere. Five iterative fits expose no diagnostic, and adding one would change the library
  wrappers, which no study here needs.
- Leakage tests pass, inventory versioned: met.

## Human cost of the rule detectors (#345)

No study of the time a person needs to write and maintain rules was run, and no figure is estimated. The owner
approved on 2026-12-21 that this stays a documented limitation. The machine cost of rules is measured; the human
cost is not, so no total cost comparison between rules and learned detectors can be claimed. A timed study with
participants would be needed, which is outside this milestone.
