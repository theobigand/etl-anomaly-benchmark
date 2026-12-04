# Pilot results for P-SEQ, P-REL and P-NEST (exploratory, descriptive; 2026-12-04)

Source: pilot result artifacts (original campaign plus the registered rule-v2 rerun). One operator per protocol; recall at the
1 percent alert budget on injected faults; two to three clusters per protocol, so nothing here is inferential. The constraint
rule baseline reads exactly the structure the operator breaks, so its recall measures harness validity and the ceiling, not a
finding about rules in general.

## Evaluated units and ground truth

| Protocol | Unit scored | Fault operator (ground truth) | Clusters with results | Clusters without |
|---|---|---|---:|---|
| P-SEQ event_sequence | one case trace | adjacent-event swap in a chosen trace; truth = trace id | 2 | none |
| P-REL relationship | one child row with its parent key | foreign key replaced by an absent key; truth = child row | 3 | `gene_ontology_consortium_annotations` (no candidate child rows for 107 requested faults), `georgia_procurement` (no single-column declared foreign key with both tables) |
| P-NEST nested_path | one (record, leaf path) pair | removal of the target path in chosen records; truth = (record, path) | 3 | `mitre_attack_knowledge_base` (target path `definition.statement` absent) |

## Per-cluster recall (k units alerted; ceiling = min(1, k / positives))

| Protocol / cluster | Units scored | k / positives | Ceiling | Rule baseline | Best ML | Worst ML | Notes |
|---|---:|---:|---:|---:|---:|---:|---|
| P-SEQ austin_police_dispatch | 10,050 | 100 / 100 | 1.00 | 1.00 | 1.00 (6 detectors) | iforest 0.00 | one detector fails entirely |
| P-SEQ fin_institute_nl | 1,432 | 14 / 20 | 0.70 | 0.70 | pca, lof 0.40 | copod, ecod, hbos, iforest 0.00 | ceiling below 1 |
| P-REL cordis_horizon_europe | 22,719 | 227 / 227 | 1.00 | 1.00 | copod, ecod 0.02 | hbos, pca, lof 0.00 | |
| P-REL grouplens | 15,146 | 151 / 151 | 1.00 | 1.00 | copod 0.17 | hbos, iforest, knn, pca 0.00 | research-only source |
| P-REL noaa_ncei_storm_events | 6,049 | 60 / 60 | 1.00 | 1.00 | lof 0.15 | copod, ecod, hbos, iforest, knn 0.00 | |
| P-NEST clinicaltrials_gov | 1,737 | 17 / 20 | 0.85 | 0.85 | 0.00 (five ML detectors) | kNN and LOF timed out | see below |
| P-NEST georgia_procurement | 4,117 | 41 / 41 | 1.00 | 1.00 | 1.00 (copod, ecod, hbos, iforest, pca) | knn, lof 0.05 | |
| P-NEST ror | 1,490 | 14 / 20 | 0.70 | 0.70 | 0.70 (all) | 0.70 | all at the ceiling |

## Findings supported by these runs

- **P-REL:** the foreign-key rule reaches the ceiling everywhere (3 of 3), whereas every classical detector stays at or below 0.17.
  Referential integrity is a property of a pair of tables, and the child-row features seen by a detector do not carry it. This is a
  structural consequence of the unit definition, and it holds for this operator only.
- **P-NEST:** outcomes split by cluster, not by detector family: five ML detectors are perfect on `georgia_procurement`, zero on
  `clinicaltrials_gov`, and capped by the ceiling on `ror`. Distance-based detectors (kNN, LOF) fail where the others succeed
  (georgia: 0.05) or time out (clinicaltrials).
- **P-SEQ:** two clusters; the rule and most ML detectors saturate on the large cluster, while on the small one the ceiling
  (0.70) and zero recall for four ML detectors dominate. `iforest` scores 0 on the large cluster that every other ML detector solves.
- **Ceiling effect of the registered positive rule:** positives = max(20, k) with k = 1 percent of units means any test set under
  2,000 units has ceiling k / 20 < 1 (0.70 to 0.85 here). Families can only be compared within a cluster, and cross-cluster
  averages of recall mix ceilings.

## Investigation of the `clinicaltrials_gov` P-NEST timeouts (kNN, LOF)

The unit is a (record, leaf path) pair for every path seen in training. `clinicaltrials_gov` has 12,000 records and **131 leaf
paths**, so the 1,737 test records expand to 227,547 test rows and the roughly 8,400 training records to over one million fit
rows; `georgia_procurement` has 23 paths (about 95 s for kNN and 101 s for LOF at 4,117 test records) and `ror` 14 (about 9 s).
The linear-time detectors finish in 8 to 10 s but peak at 2.2 GB because the feature table is built from a dict of per-pair rows.
kNN and LOF are quadratic in the number of fit rows, so the cause is the unit definition (records x paths) combined with detector
complexity, not nested depth or the 900 s limit being too tight. Both runs are recorded as timeouts and stay missing in every
summary. A legitimate remedy needs a registered change (training subsample for neighbour-based detectors, or a
path-restricted fit); it is not applied retroactively.

## Other failures (recorded, not repaired)

`georgia_procurement` P-REL and `gene_ontology_consortium_annotations` P-REL: preconditions of the loader or operator not met
by the data; `mitre_attack_knowledge_base` P-NEST: the registered target path does not exist. These are applicability findings
and count against coverage of the protocols (P-REL 3 of 5, P-NEST 3 of 4 scheduled clusters).
