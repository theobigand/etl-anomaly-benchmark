# Hybrid load pipelines and second batch injectors (2026-12-23)

Exploratory pilot, protocol `docs/roadmap/TEMPORAL_QUALITY_HYBRID_PROTOCOL_2026-12-23.md`, injected
faults on the 12 provenance clusters already used by the batch variance pilot. Figures:
`verification/evidence/hybrid-batch-2026-12-23/report.json`; per-cluster rows in the artifact store
(`hybrid_batch_2026-12-23`). No cluster failed.

## Pipelines against their components (means over faults, severities and clusters; 5% nominal budget)

| Method | ROC area | Average precision | Recall | Clean false alerts |
|---|---:|---:|---:|---:|
| declared rules | 0.808 | 0.740 | 0.70 | 0.22 |
| distribution distance | 0.582 | 0.461 | 0.40 | 0.30 |
| nearest neighbours | 0.620 | 0.498 | 0.35 | 0.20 |
| isolation forest | 0.527 | 0.378 | 0.16 | 0.14 |
| rules + nearest neighbours | 0.782 | 0.611 | 0.77 | 0.29 |
| rules + isolation forest | 0.758 | 0.590 | 0.72 | 0.27 |
| rules + distance + nearest neighbours | 0.746 | 0.547 | 0.80 | 0.38 |

- **No pipeline ranks faulty loads better than the declared rules alone.** Average precision is lower
  by 0.13 to 0.19 (95% cluster intervals below zero); the ROC area is lower, with intervals below
  zero for two of the three pipelines.
- Pipelines do beat their learned components clearly.
- Recall above the rules (+0.07 for rules + nearest neighbours, +0.10 for three stages) comes with
  more false alerts (+0.07 and +0.16). **This is not an advantage at equal false alerts**, because the
  nominal budget was not held: 20 validation loads per table cannot set a 5% threshold, and later
  loads differ from them. Every method exceeds it, pipelines most.
- Complementarity exists where the rules are weak (silent corruption, stuck value, change of spread):
  the three-stage pipeline finds 0.36 to 0.76 of those loads against 0.20 to 0.44 for the rules, again
  at more false alerts.
- Stage time per cluster (loaded machine, indicative): rules 0.21 s, distance 0.15 s, nearest
  neighbours 0.52 s, isolation forest 1.15 s. A pipeline costs the sum of its stages and one more
  validation pass; it also adds a model to maintain.

## Second injectors against the first (declared rules, distance and nearest neighbours, 5%)

| Pair | Effect on detection |
|---|---|
| null block against scattered nulls | no difference: load-level profiles do not see where nulls sit |
| stuck value against permuted values | easier at high share: recall up to +0.20 (rules), +0.38 (distance), +0.25 (neighbours) |
| change of spread against mean shift | much harder for the rules (recall -0.14 to -0.45), harder for distance |

So two of the three batch pairs change the conclusion a single injector would give; the null block
adds nothing at this unit.

## Validity notes

- Injection checks failed for 127 loads. 46 stuck-value loads could not be changed (the column was
  already flat) and were left clean and unlabelled. 81 loads of two historical operators (unit change
  70, permuted values 11) failed their validator and, as in the historical pilot, stayed labelled
  faulty; this lowers the measured recall of every method equally on those loads.
- Threshold adaptation was not a stage (about 40 test loads). Duplicate matching is not a separate
  stage; the rule profile holds the repeated-row share.
- The hybrid uses the same reference and validation loads as its components, and no label.
