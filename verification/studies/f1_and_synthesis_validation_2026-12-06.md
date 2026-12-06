# Validation of the F1 fusion analysis and the cross-study synthesis (2026-12-06)

Evidence class: exploratory. Method: reading `research/fusion_analysis.py`, running two checks on the stored
E1 and E3 scores, and comparing the published notes with the code. This is a self-check by the implementing
session plus a model-assisted review; it is not a human review.

## Verified against code and stored scores

| Requirement | Result |
|---|---|
| Exact alert-budget equivalence | Fusion and both members use the same budget (`top(..., budget)`); the stored alert set equals the top k of the stored scores under the registered tie rule in 122 E1 and 75 E3 participation-arms (0 mismatches). |
| Score orientation and ranking | Ranks are `rankdata(-score, average)`, rank 1 is the most anomalous; reciprocal-rank constant fixed (`C_PRIMARY`), sensitivity constants separate. |
| Alignment of scored units | Every detector of a participation-arm scores the same unit set (0 disagreements in 197 arms); a missing score raises. |
| Ties | Registered SHA-256 order of the unit identifier, stable. |
| Fixed pairings | The 14 rule x ML pairs are enumerated by `itertools.product`; no pair is chosen from results. |
| Failed and unavailable runs | Only participation-arms with all nine completed detectors enter F1 (0 incomplete in E1 and E3 stores); incomplete ones would be listed, not imputed. |
| Leave-one-cluster-out member | The member is chosen from the other clusters' mean recall; the evaluated cluster does not enter its own selection. |
| Cluster independence | The cluster is the unit; per-cluster values are means over participations and pairs. |
| Alert budget against compute budget | Reported separately; fusion cost is estimated from member runs and labelled as such. |
| Oracle labelling | The hindsight member and the union of the two top-k sets (up to 2k alerts) are labelled reference or oracle and never a comparator. |

## Limits that remain

- The leave-one-cluster-out selection excludes the evaluated cluster only. Other clusters of the same curator stay in
  the selection, so the baseline is mildly optimistic for curators with several clusters; a leave-one-curator-out
  selection was not computed. This makes the reported negative fusion contrast (fusion below the selected member)
  conservative with respect to that choice, not more favourable to fusion.
- The negative result is limited to plain reciprocal-rank fusion of one rule and one ML member at an equal alert budget
  on injected anomalies. It does not show that fusion, learned combination or rule-guided combination cannot work.
- E3 shares one curator (`uci`) across its 15 clusters and was designed after E1; it checks recurrence, it is not an
  independent replication.

## Synthesis claims checked

The mechanism- and severity-dependent rule-minus-ML contrasts, the E3 sign agreement in 4 of 5 P-TAB arms, the
five-arm Holm family (reproduced from the report: 0.0015, 0.0012, 0.11, 0.25, 0.25), the pooled Holm family
(added 2026-12-06), the share of injected units that neither family detects, the cost figures and the P-NEST timeouts
agree with the committed reports. One claim was corrected: the P-NEST cost front is `rule_baseline`, because the earlier
front ignored `knn` and `lof` timeouts.
