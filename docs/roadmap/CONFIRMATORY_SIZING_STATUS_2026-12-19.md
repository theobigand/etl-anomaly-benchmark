# Confirmatory sizing status (issue #331), 2026-12-19

The owner approved the decisions in section 3. This note applies the registered sizing rule to what exists today. It opens no reserve cluster, authorizes no
confirmatory run and uses no outcome of any confirmatory unit (none exists).

## 1. Inputs, all from committed records

- Pilot of 2026-12-04, primary contrast (rule minus classical recall at the 1 percent budget, tabular and time-series units): sigma-hat 0.181 from 15 clusters;
  planning ratio r 1.755; planning sigma 0.318 (`verification/d15_application_2026-12-04.md`).
- Registered requirement at the smallest effect of interest 0.05, one contrast, alpha 0.05, power 0.80, design effect 1.3: 416 independent clusters.
- Availability at the pilot: 56 unexposed floor-meeting clusters with a tabular or time-series participation. The first exploratory study then used 34 of them, so 22 remain unexposed
  (the figure the paper reports as usable); an earlier draft of this note counted all 56 and is corrected here.
- Availability after the acquisition of 2026-12-18: 44 further protected-reserve candidates meet the registered size floor
  (`verification/evidence/confirmatory_registry_2026-12-19/dispositions.json`), after the description-based origin reading (`verification/studies/origin_reading_2026-12-19.md`), 9 of them leave the reserve and the rest give between 8 and 34
  independent clusters (the cautious reading treats all Kaggle mirrors as one block). Best case 22 + 34 = 56 clusters; cautious case 22 + 8 = 30.

## 2. What the rule gives

| Smallest effect of interest | Clusters required (conservative sigma 0.318) at design effect 1.0 / 1.3 / 1.6 |
|---|---|
| 0.05 (registered) | 320 / 416 / 512 |
| 0.10 | 82 / 107 / 132 |
| 0.15 | 38 / 50 / 61 |

With 56 clusters (best case) at design effect 1.3 the effective number is 43 and the smallest detectable difference is about 0.139; with the cautious 30 clusters it is about 0.194; with
the 22 earlier clusters alone, 0.238. Under the registered selection rule (section 3 of the protocol draft) the answer after the first acquisition is therefore: **no confirmatory claim
is supported at 0.05, and none at 0.10 either (56 clusters against 107).**

## 2b. After the second acquisition (same day)

The Zenodo acquisition (`docs/roadmap/ACQUISITION_ZENODO_2026-12-19.md`) added 70 floor-meeting tables whose independence is read from stated authors; after their origin reading 66 remain
(64 clusters on the cautious reading). Availability becomes 22 + 8 + 64 = 94 on the cautious reading and 22 + 34 + 66 = 122 on the best case, against 107 required at an effect of 0.10
(design effect 1.3) and 416 at 0.05. The effective numbers are 72 and 93, and the smallest detectable differences about 0.106 and 0.093. The requirement of 107 is met on the best
reading and missed by 13 on the cautious one; the target of section 3, item 3 (130, which includes a margin) is met on neither. Time order and upstream terms of the new tables are
not read.

## 2c. After the second Zenodo draw (same day)

`docs/roadmap/ACQUISITION_ZENODO_DRAW2_2026-12-19.md` reads the same seeded shuffle 220 records further and adds 55 clusters on the best reading and 52 on the cautious one after the origin reading.
Availability becomes 22 + 8 + 64 + 52 = 146 (cautious) and 22 + 34 + 66 + 55 = 177 (best case). The effective numbers are 112 and 136 and the smallest detectable differences about 0.085 and
0.077. Both readings now pass the 107 clusters needed at an effect of 0.10 and the target of 130, and both are far from the 416 needed at 0.05.

## 2d. The candidate list (not frozen)

`tools/confirmatory_candidates.py` composes the list from the existing evidence (`verification/evidence/confirmatory_candidates_2026-12-19/candidate_list.json`), with the view digest of each table and a
cluster under both readings. It uses the strict rule for the earlier reserve: 21 groups are strictly eligible and unexposed (the paper's 22 counts the reserve before the strict rule; one cluster fails it).
The list has 177 records: 21 earlier, 35 from OpenML and 121 from Zenodo, in 176 clusters on the best reading and 145 on the cautious one. These replace the 177 and 146 of section 2c by one cluster.
It is not frozen.

## 2e. The family of three at an effect of 0.10

The selection rule of the protocol draft carries the family of three contrasts when its required clusters fit. With the same planning sigma (0.318), tests of level 0.05/3 (two-sided, equal to one-sided at 0.025/3; Bonferroni sizing, which Holm can only improve) and an effect of 0.10,
the registered rule needs 109, 142 and 175 clusters at design effects 1.0, 1.3 and 1.6. The candidate list has 145 clusters on the cautious reading and 176 on the best reading, so the family fits at the
registered design effect 1.3 on both readings (by 3 clusters on the cautious one) and at 1.6 only on the best reading. The margin on the cautious reading is thin: a design effect above about 1.33 breaks it.

## 2f. Status of the amendment conditions

| Condition (`verification/confirmatory_effect_amendment_2026-12-19.md`, section 3) | Status on 2026-12-19 |
|---|---|
| 1. Dated freeze record with view digests, at least 107 clusters after the origin reading, all unopened | counts hold on both readings; the list exists unfrozen with digests; the freeze record is not written |
| 2. Time order and upstream licence terms read, or their absence recorded per cluster | time order is not used by the tabular unit (rows are split by a hash of the row index), and is recorded in the protocol; upstream terms are read for none of the new tables (the record or catalogue statement only) |
| 3. Freeze lifted and an authorization record binding study, groups, detectors and configuration | not done; the confirmatory run is not authorized |

## 3. Approved decisions

1. The registered smallest effect of interest stays 0.05. It is not relaxed by this note.
2. The confirmatory study is not launched. The reserve stays sealed.
3. Acquisition continues with a target of 130 independent unexposed clusters (122 on the best reading and 94 on the cautious one today) with a tabular or time-series participation (the 107 needed for 0.10 at design effect
   1.3 plus a margin), prioritizing sources with a stated, distinct curator, and reading each table's origin before it counts as a cluster.
4. If the target is reached, a dated amendment fixed before any reserve cluster is opened may register 0.10 as the smallest effect of interest. It would be
   declared as a power-driven concession to what the corpus can support, not as a change in what matters, and 0.05 would stay reported as exploratory.
5. The sizing rule itself (assurance, planning ratio floor 1.55, design effect) is not changed.

## 4. Not done

The origin and independence reading of the 44 candidates (metadata alone does not settle it: the catalogue's creator field is blank for 27 of them), further
acquisition, and the pilot-based estimate of sigma for any unit other than the tabular and time-series one.
