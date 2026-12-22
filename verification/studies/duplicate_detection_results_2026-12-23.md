# Focused duplicate-detection study: results (exploratory, 2026-12-23)

Protocol: `docs/roadmap/DUPLICATE_DETECTION_PROTOCOL_2026-12-23.md`, registered before the runs. Injected faults, six tables. 36 of 36 runs completed per seed. Data: `verification/evidence/duplicates-2026-12-23/report.json`; paired stored runs from the mechanism study.

## Recall at the 1% budget / ROC area (primary seed)

| Method | exact duplicate | near duplicate 0.05 | near duplicate 0.25 |
|---|---:|---:|---:|
| within batch (transductive) | 0.33 / 0.99 | 0.28 / 0.87 | 0.19 / 0.78 |
| against training rows (inductive) | 0.01 / 0.52 | 0.00 / 0.48 | 0.00 / 0.44 |
| training-fitted rules | 0.12 / 0.91 | 0.05 / 0.58 | 0.06 / 0.58 |
| autoencoder | 0.05 / 0.77 | 0.01 / 0.53 | 0.01 / 0.57 |
| k-nearest neighbours | 0.01 / 0.63 | 0.00 / 0.55 | 0.00 / 0.57 |

Recall of the within-batch baseline minus the training-fitted rules, paired by table (90% bootstrap): exact +0.21 [+0.10, +0.34], near 0.05 +0.23 [+0.08, +0.38], near 0.25 +0.13 [+0.00, +0.28]. The replicate seed gives the same reading.

## What this means

- A distance-to-closest-record baseline ranks exact duplicates almost perfectly and near duplicates well, where the general detectors are close to chance.
- **The gain comes from information the other methods do not use:** it reads the whole scored batch. The same distance against training rows finds nothing, because the injected copies are copies of other test rows. It is not a comparison between models with equal information.
- Recall stays well below one because both members of a pair are flagged and natural repeats in the tables compete for the same budget.
- Detecting duplicates in a load therefore needs a stage that sees the load, not a better row model. This is a design point for hybrid pipelines.

Not covered: duplicate business keys (need a declared key), replayed events and duplicate loads (other units), and any real duplicate incident.
