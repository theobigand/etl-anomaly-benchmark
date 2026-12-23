# Combining stored detector scores (2026-12-23)

Post-hoc exploratory reanalysis under `docs/roadmap/COMBINATION_PROTOCOL_2026-12-24.md`, injected
faults only (registered, scale and shift mechanisms), nine classical members, no refit. Record:
`verification/evidence/combination-2026-12-23/report.json`. 313 blocks from 72 source clusters and 21
curators; 282 further blocks lack a member and are left out. Cluster means, 90% cluster bootstrap.

| Policy | ROC area | Average precision | Recall at 1% budget |
|---|---:|---:|---:|
| best member chosen with labels (upper bound) | 0.933 | 0.644 | 0.609 |
| existing selector (60 clusters) | 0.916 | 0.618 | 0.580 |
| nearest neighbours | 0.915 | 0.586 | 0.555 |
| maximum rank | 0.904 | 0.252 | 0.249 |
| decorrelated mean | 0.874 | 0.236 | 0.219 |
| mean rank | 0.862 | 0.201 | 0.188 |
| trimmed mean rank | 0.859 | 0.198 | 0.189 |
| median rank | 0.859 | 0.316 | 0.292 |
| agreement weighting | 0.834 | 0.131 | 0.128 |

- **No combination beats nearest neighbours.** The best one (maximum rank) is 0.011 lower in ROC area
  (interval -0.017 to -0.005) and 0.33 lower in average precision. All others are further behind.
- The likely reason is that several members rank these faults near chance (isolation forest 0.66,
  histogram 0.63) and every rank average gives them a vote; agreement weighting then rewards the
  members that agree with each other rather than the accurate ones. This was not tested separately.
- The best fixed member chosen on other curators is nearest neighbours in every case.
- The existing selector is not distinguishable from nearest neighbours (ROC area -0.007, interval
  -0.021 to 0.003; average precision +0.009, interval -0.007 to 0.025).
- The upper bound is only 0.018 in ROC area and 0.058 in average precision above nearest neighbours:
  little is left to gain on these faults by choosing or combining members.
- Cost: the nine members take 27.9 s per block against 9.7 s for nearest neighbours (recorded times,
  not measured in isolation).
- The "declared rules then nearest neighbours" pipeline produced no value: these blocks hold no
  matching stored rule scores.
