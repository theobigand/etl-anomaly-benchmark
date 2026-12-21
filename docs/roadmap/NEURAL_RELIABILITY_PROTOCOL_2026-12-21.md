# Neural detector reliability probes: registered protocol (2026-12-21)

Registered before any probe result was read; the run started at commit `c733f63f` in a clean clone. The owner
approved the design on 2026-12-21. The probes use the existing detector classes with their library defaults;
only the constructor arguments named below are varied, and no default, wrapper or fingerprint is changed.

## Questions

1. **Deterministic reproducibility.** Does an identical configuration (same data, same seed) give identical
   scores when fitted again, in the same process and in a fresh process? Earlier evidence: four of sixteen Deep
   SVDD pairs were identical across identical reruns in the fit-cap study. Competing explanations: multi-thread
   floating-point reduction order, random generators the detector class does not seed (Python and numpy global
   generators; AE1SVM takes no seed argument), or both.
2. **Statistical reproducibility.** When scores differ, do the ranking (Spearman correlation), the alerted set
   (top-k overlap), the alert threshold and the recall at the registered budget stay stable?
3. **Seed sensitivity.** Spread of recall, ranking area and ranking across five detector seeds.
4. **Training length.** Recall and ranking area at 0.5, 1, 2 and 4 times the library default number of epochs for
   Deep SVDD (100) and AE1SVM (50), one seed.

Convergence (training length against quality) is separate from reproducibility (same result again) and from
detection performance (finding the faults); the report keeps the three apart.

## Design

Tables `openml_47059`, `openml_45918`, `openml_574` (exposed numeric tables, clear of the reserve); the engine's
partition, registered injection (run seed 20261229) and train-only preprocessing; detectors Deep SVDD, AE1SVM,
LUNAR, autoencoder, VAE and DIF. Reproducibility: each configuration is run in two fresh processes of two fits
each (four score vectors, six pairs), with default threads and with one thread; Deep SVDD also with Python and
numpy generators seeded before each fit. Seeds: five values of `random_state` for Deep SVDD, AE1SVM, LUNAR and
autoencoder, one thread. Sweep: Deep SVDD and AE1SVM, one thread. Raw scores in the durable store.

Reading rules fixed in advance: scores are identical only when every value is equal; a difference below 1e-5
with Spearman at least 0.999 is called floating-point noise; any lower agreement is called a ranking change.
Three tables are descriptive and carry no interval. Not covered: GPU, other table types, tuned configurations.
