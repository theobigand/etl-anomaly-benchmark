# Confirmatory sizing status (issue #331), 2026-12-19

The owner approved the decisions in section 3. This note applies the registered sizing rule to what exists today. It opens no reserve cluster, authorizes no
confirmatory run and uses no outcome of any confirmatory unit (none exists).

## 1. Inputs, all from committed records

- Pilot of 2026-12-04, primary contrast (rule minus classical recall at the 1 percent budget, tabular and time-series units): sigma-hat 0.181 from 15 clusters;
  planning ratio r 1.755; planning sigma 0.318 (`verification/d15_application_2026-12-04.md`).
- Registered requirement at the smallest effect of interest 0.05, one contrast, alpha 0.05, power 0.80, design effect 1.3: 416 independent clusters.
- Availability then: 56 unexposed floor-meeting clusters with a tabular or time-series participation.
- Availability after the acquisition of 2026-12-18: 44 further protected-reserve candidates meet the registered size floor
  (`verification/evidence/confirmatory_registry_2026-12-19/dispositions.json`), after the description-based origin reading (`verification/studies/origin_reading_2026-12-19.md`), 9 of them leave the reserve and the rest give between 8 and 34
  independent clusters (the cautious reading treats all Kaggle mirrors as one block). Best case 56 + 34 = 90 clusters; cautious case 56 + 8 = 64.

## 2. What the rule gives

| Smallest effect of interest | Clusters required (conservative sigma 0.318) at design effect 1.0 / 1.3 / 1.6 |
|---|---|
| 0.05 (registered) | 320 / 416 / 512 |
| 0.10 | 82 / 107 / 132 |
| 0.15 | 38 / 50 / 61 |

With 90 clusters (best case) at design effect 1.3 the effective number is 69, so the smallest detectable difference is about 0.109 (0.130 for the cautious 64 clusters, effective number 49). With the 56 earlier clusters alone it is 0.139. Under the registered selection rule (section 3 of the protocol draft) the answer today is
therefore: **no confirmatory claim is supported at 0.05, and none at 0.10 either, even in the best case (90 clusters against 107 for 0.10).**

## 2b. After the second acquisition (same day)

The Zenodo acquisition (`docs/roadmap/ACQUISITION_ZENODO_2026-12-19.md`) added 70 floor-meeting tables whose independence is read from stated authors; after their origin reading 66 remain (64 clusters on the cautious reading). Availability becomes 56 + 8 +
64 = 128 on the cautious reading and 56 + 34 + 66 = 156 on the best case, against 107 required at an effect of 0.10 (design effect 1.3) and 416 at 0.05. At 128 clusters the effective
number is 98 and the smallest detectable difference is about 0.09. The requirement of 107 is met on both readings; the target of section 3, item 3 (130, which includes a margin) is met on the
best reading and missed by two on the cautious one. Time order and upstream terms of the new tables are not read.

## 3. Approved decisions

1. The registered smallest effect of interest stays 0.05. It is not relaxed by this note.
2. The confirmatory study is not launched. The reserve stays sealed.
3. Acquisition continues with a target of 130 independent unexposed clusters with a tabular or time-series participation (the 107 needed for 0.10 at design effect
   1.3 plus a margin), prioritizing sources with a stated, distinct curator, and reading each table's origin before it counts as a cluster.
4. If the target is reached, a dated amendment fixed before any reserve cluster is opened may register 0.10 as the smallest effect of interest. It would be
   declared as a power-driven concession to what the corpus can support, not as a change in what matters, and 0.05 would stay reported as exploratory.
5. The sizing rule itself (assurance, planning ratio floor 1.55, design effect) is not changed.

## 4. Not done

The origin and independence reading of the 44 candidates (metadata alone does not settle it: the catalogue's creator field is blank for 27 of them), further
acquisition, and the pilot-based estimate of sigma for any unit other than the tabular and time-series one.
