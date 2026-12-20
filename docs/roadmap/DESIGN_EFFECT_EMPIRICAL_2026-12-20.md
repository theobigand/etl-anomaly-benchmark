# Empirical check of the design effect 1.3 (2026-12-20)

Command: `python tools/design_effect_empirical.py --output verification/evidence/design_effect_empirical_2026-12-20/design_effect.json`

The sizing assumes that dependence between clusters of one curator inflates the variance of a mean by 1.3. Nothing had tested it. The exploratory analyses already record, for each interval, a plain
cluster-bootstrap interval and a curator-block bootstrap interval (resampling whole curators). The squared ratio of the two widths estimates the variance inflation that curator blocks cause, on the
contrasts and the clusters actually used.

## Result

Of 131 intervals in the five exploratory studies, 50 have only singleton curator blocks and carry no information (the ratio is 1 by construction); 81 do.

| Study | Informative intervals | Median width ratio | Median design effect | Mean design effect | Share above 1.3 |
|---|---:|---:|---:|---:|---:|
| first exploratory study | 15 | 1.10 | 1.21 | 1.11 | 0.13 |
| structural study | 3 | 0.80 | 0.64 | 1.26 | 0.33 |
| new-cluster study | 20 | 1.09 | 1.19 | 1.15 | 0.35 |
| small-source study | 13 | 1.19 | 1.42 | 1.84 | 0.69 |
| non-UCI study | 30 | 1.05 | 1.10 | 1.17 | 0.10 |
| all | 81 | 1.08 | 1.17 | 1.27 | 0.27 |

## Reading

- The value 1.3 sits above the median (1.17) and close to the mean (1.27) of the informative intervals, so it is not an optimistic assumption on these studies. The small-source study, with the largest curator
  blocks, is the exception: a median of 1.42 and a mean of 1.84, which supports keeping 1.6 as the stated sensitivity.
- The estimate is descriptive and weak. A bootstrap over a handful of curator blocks is noisy (five to fourteen blocks per interval); the 81 intervals come from a few analyses on overlapping clusters and
  are strongly correlated, so there are far fewer than 81 independent observations; the contrasts are the ones of the exploratory studies, not the confirmatory contrasts; and the block structure of the
  confirmatory list (up to hundreds of Zenodo records sharing uploaders) is different from these panels.
- It replaces the earlier statement that nothing could be said (the pilot's interval ratio of 0.99 rested on fifteen singleton-dominated clusters) with a range, not with a justification of 1.3.

Paper, deck, Explorer: unchanged; the paper states the design effect as an assumption and this note does not change that statement.
