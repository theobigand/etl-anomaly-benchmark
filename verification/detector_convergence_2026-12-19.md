# Convergence and reproducibility of the learned detectors (synthetic check, 2026-12-19)

Tool: `tools/detector_convergence.py`; evidence: `verification/evidence/detector_convergence_2026-12-19/convergence.json`. Seeded Gaussian rows (1,500 to fit,
600 to score, 5 percent shifted outliers, three seeds); no benchmark data. The rule was fixed before the recorded run: a detector passes when (a) the same seed reproduces its
scores to within float32 noise, (b) four times its training budget changes the area under the ROC curve by less than 0.02 on every seed, and (c) its scores rank alike across seeds
(Spearman at least 0.8, reported as its own flag and not part of the convergence verdict). A first probe with a shift of 5 standard deviations
(every detector at area 1.0, hiding any budget effect) and an exact-equality test that float32 threading breaks were replaced before the recorded run.

| Detector | Budget argument (default) | Same seed | Largest area change at 4x budget | Lowest cross-seed rank agreement | Converged at default |
|---|---|---|---:|---:|---|
| autoencoder | `max_iter` (300) | yes | 0.000 | 0.40 | yes |
| vae | `epoch_num` (30) | yes | 0.033 | 0.67 | no |
| deep_svdd | `epochs` (100) | yes (difference 6e-7) | 0.135 | 0.86 | no |
| dif | `n_ensemble` (50) | yes | 0.028 | 0.95 | no |
| ae1svm | `epochs` (50) | yes | 0.093 | 0.96 | no |
| lunar | `n_epochs` (200) | yes | 0.000 | 0.92 | yes |

What the table says, and does not say:

- Deep SVDD is under-trained at its library default on this problem: the area rises from 0.82, 0.96 and 0.78 to 0.95, 1.00 and 0.91 with four times the epochs. AE1SVM goes the other
  way (0.75, 0.77, 0.78 down to 0.71, 0.74, 0.68), so more training hurts it here. The VAE improves slightly and the isolation ensemble moves by less than 0.03.
- The autoencoder and LUNAR give identical scores at all three budgets. For the autoencoder (scikit-learn, with a stopping tolerance) this means it stops before the cap; for LUNAR
  the check cannot tell whether it stops early or whether the argument does not reach training.
- The autoencoder and the VAE rank rows differently from seed to seed (agreement 0.40 and 0.67 on a shared test set), so a single seed can mislead for them.
- All six are reproducible for a fixed seed; Deep SVDD differs from run to run at the level of 1e-7, which float32 threading explains.
- Scope: one synthetic problem with a moderate shift; it shows how the detectors behave at the registered defaults, not what any detector achieves on real tables. It does not tune
  anything, and the registered defaults are kept in every study.

Consequence for the comparisons: the rule-versus-neural contrasts describe the neural detectors at their library defaults. They are not best-achievable comparisons, and for Deep SVDD
the default is measurably short of convergence on this check. The tuned-versus-default comparison (issue on the fair factorial comparison) is not done.

Paper, slides and Explorer: the paper's internal-validity paragraph and the speaker note of the limitations slide state the finding; the Explorer shows no detector-training facts, so it is unchanged.
