# Coverage targets and outcome-blind acquisition plan (D-01), proposal of 2026-12-11

Status: proposal for owner decision. Nothing is acquired by this document. It reads only dataset metadata (domain, rows, features, anomaly rate) from `verification/evidence/dataset_registry/inventory.json`; no detector result, score, ranking or protected reserve was opened. Dependencies F-01 (literature, round 1 only, abstract level) and F-02 (taxonomy) are not complete, so the targets are provisional and must be revisited after both.

## Current coverage (metadata only)

The included corpus of the registry inventory has 36 datasets (11 further entries excluded by earlier rules).

| Dimension | Stratum: count |
|---|---|
| Domain | Healthcare 9, Image 5, Astronautics 4, Finance 2, Botany 2, Physical 2, Web 2, Chemistry 2, Document 2, Biology 2, six domains with 1 |
| Rows | below 1k: 9; 1k to 10k: 18; 10k to 100k: 4; 100k or more: 5 |
| Features | up to 10: 14; 11 to 50: 16; 51 to 200: 4; above 200: 2 |
| Anomaly rate | below 2%: 5; 2% to 10%: 16; 10% to 30%: 8; 30% or more: 7 |

Not measurable from the inventory: curator or origin (ADBench and UCI derive from a few curators), data structure beyond flat tables (temporal, relational and multi-table structures are covered only by the synthetic and pipeline units), and mechanism coverage of the injected faults (belongs to F-02).

## Proposed minimum targets

| Dimension | Target | Gap now | Rationale |
|---|---|---|---|
| Distinct domains | at least 12, no domain above 25% of datasets | healthcare is 25% of the 36 | a domain-clustered inference needs many clusters; reduce one domain's leverage |
| Curators or origins | at least 5, none above 40% | not recorded | removes dependence on a single curation convention; record origin in the registry first |
| Rows per stratum | at least 6 datasets per stratum, including 6 at 100k or more | 5 at 100k or more | scale-sensitive detectors and budgets need a populated top stratum |
| Features per stratum | at least 6 datasets above 50 features | 6 (4 + 2) | meets the target; keep |
| Anomaly rate | at least 6 datasets below 2% | 5 | alert-budget matching is hardest at low prevalence |
| Temporal or ordered structure | at least 8 datasets with a native time order | not recorded | temporal validity (E-06) cannot rest on shuffled tables |
| Relational or multi-table structure | at least 4 pipeline-style sources | covered by synthetic units only | the thesis topic is ETL, not only flat tables |
| Mechanism coverage | every mechanism of the F-02 taxonomy has at least 3 independent datasets in which it can be injected | undefined until F-02 | per-mechanism confirmatory design |

The numbers are design minimums chosen for stratum populations large enough to estimate a per-stratum effect at all, not outputs of a power calculation; a power analysis on pilot variance belongs to ST-01 and may raise them. They are not tuned to any detector result.

## Outcome-blind acquisition protocol

1. Freeze the target table and this protocol in a commit before the first candidate is examined; later edits are recorded as amendments with a reason.
2. Candidate discovery uses catalogue metadata only (title, domain, licence, rows, features, label availability), logged to an append-only acquisition log with date and source.
3. A candidate is admitted by rules fixed in step 1: licence allows redistribution or local research use, labels are native or derivable by a rule fixed in advance, minimum size, no overlap by checksum or documented derivation with an existing dataset, no known leakage of the target into features.
4. No detector or fault result is computed on a candidate before admission. The fill order is by the largest gap in the table, then by catalogue order, never by expected outcome.
5. Admitted datasets are assigned to the exploratory or the reserved partition by a seeded random draw fixed before admission (partition rules of the existing protocol apply); reserved datasets stay sealed and unopened until the owner authorises confirmatory use.
6. Every rejection is logged with its rule. Stop when all targets are met or the candidate list for a stratum is exhausted; an unmet target is reported as a limitation, not filled by relaxing a rule.

## Authorization required before execution

Owner decision on the target table; owner authorization record for any confirmatory acquisition (acquisition itself is metadata work and engineering-authorized, admission into the reserved partition is not); freeze status unchanged. This document does not lift any freeze.

## Open items

- Record curator and temporal-order fields in the dataset registry (contract `contracts/dataset.py` has no such fields yet).
- Re-run the gap table after F-02 fixes the mechanism list and after full-text reading in F-01.

## Revision of 2026-12-11 after F-01 (round 2), F-02 and X1 (still a proposal)

What changed, and what deliberately did not.

- **Mechanism coverage is now defined.** Taxonomy v0.2 (`docs/research/etl_anomaly_taxonomy.json`) has 32 leaves; 18 have an operator, 14 are candidates. The mechanism target ("every mechanism has at least 3 independent datasets in which it can be injected") applies to the 18 implemented leaves now; a candidate leaf joins it when its operator exists. The order of new operators from the comparison with the Catalog of Data Errors is in `docs/research/etl_anomaly_taxonomy_external_mapping.md` (D10 and D7, then M1 to M3, then D8 and D9). Applicability by data structure is a column of the taxonomy (`structure`); a leaf is counted only over datasets of its structure.
- **Curator concentration is measured, and the curator target stands.** The 81 groups of the P-TAB corpus used by X1 come from 21 origins; one origin (`uci`) supplies 52 of 81 (64 percent), `zenodo` 6, `4tu`, `gov.uk`, `data.texas.gov` and `data.gov.uk` two each, and fifteen origins one each. The proposed rule "no curator above 40 percent" is already broken by the exposed corpus, so it is a real constraint on the next acquisition and not a formality. This uses group composition only; origin is registry metadata.
- **Not used:** no contrast, recall, ranking or other outcome of E1 to E4 or X1 was used to change a target. X1 is post hoc on an exposed corpus; letting it move the targets would make the acquisition outcome-informed. The targets stay design minimums and are not tuned to any detector result.
- **F-01 status.** Still partial: 12 of 77 included works opened in part, one external taxonomy fully mapped, two indexes searched (OpenAlex, arXiv; DBLP refused automated access), no citation chasing. The "provisional" status of the table therefore stays.
- **Open:** the owner's decision on the table, the registry fields for origin and time order (`contracts/dataset.py`), and the power analysis (ST-01) that may raise the minimums.
