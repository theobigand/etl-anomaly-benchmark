# D-01 coverage table (metadata only), 2026-12-18

Status: decision support for the owner. It is not an approval, not an authorization record and not a result. Nothing was acquired, executed or opened to produce it; every number is a count of registry metadata, of the readiness ledger or of design-only capacity calculations (hypothetical standard deviations, no detector was run). The experiment freeze stays active and decisions D-01 to D-17 remain with the owner.

Sources, all under `verification/evidence/dataset_registry_v2/`: `utilization_ledger.json` (groups, categories, stages, fault operators), `stratum_gap.json` (source families and the three targets), `source_attributes.json` (curator, domain per group), `exposure_inventory.json` (outcome-exposed clusters, allocation scenarios), `target_framework.json` (diversity, effect requirements), `corpus_technical_audit.json` (cohorts). The earlier proposal is `COVERAGE_TARGETS_AND_ACQUISITION_PLAN_2026-12-11.md`; its protocol (frozen targets, outcome-blind admission, seeded partition draw, sealed reserve) is unchanged.

## 1. Coverage by stratum

235 groups acquired in 231 clusters. A group may belong to two strata, so the strata add up to 246 participations. "Protected holdout" is the strict confirmatory holdout of the balanced 24-cluster allocation (outcome-exposed clusters excluded, floor met), counted per participation; it holds 95 clusters in total.

| Stratum | Groups | Clusters | Source families catalogued | Curators (largest share) | Domains | Targets min / rec / ambitious | Missing to rec | Natural labels | Outcome-exposed | Executable now | Pilot (24) | Protected holdout |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|---:|---:|
| C1 flat tabular | 52 | 52 | 95 | 1 (uci 100%) | 7 | 15 / 36 / 50 | 0 | 0 | 45 | 1 | 3 | 1 |
| C2a categorical and mixed | 30 | 30 | 30 | 14 (uci 40%) | 24 | 15 / 30 / 45 | 0 | 0 | 6 | 6 | 3 | 15 |
| C2b transactional events | 30 | 30 | 30 | 22 (4tu 10%) | 26 | 15 / 30 / 45 | 0 | 0 | 0 | 8 | 4 | 18 |
| C3 time series | 40 | 39 | 72 | 20 (zenodo 33%) | 35 | 15 / 40 / 55 | 0 | 3 | 6 | 21 | 4 | 25 |
| C4 logs and event sequences | 28 | 27 | 45 | 10 (zenodo 36%) | 24 | 15 / 28 / 40 | 0 | 7 | 0 | 5 | 3 | 11 |
| C5 relational | 36 | 36 | 25 | 19 (transport.data.gouv.fr 33%) | 23 | 15 / 36 / 55 | 11 | 1 | 0 | 6 | 4 | 28 |
| C6 nested | 30 | 28 | 31 | 27 (ocds registry 10%) | 25 | 15 / 30 / 45 | 0 | 7 | 0 | 0 | 3 | 5 |
| Total | 246 participations (235 groups) | 231 | 340 distinct families | 88 (uci 71 of 235, 30%) | 150 | | 11 | 18 | 57 | 47 | 24 | 103 participations (95 clusters) |

Reading it:
- The registry meets the recommended source-family target in every stratum except C5 relational (25 of 36, 11 missing).
- C1 is the concentrated stratum: all 52 groups come from one curator (UCI) and 45 of them were the subject of outcome studies, so only 1 is left in the protected holdout. Outcome-blind acquisition of non-UCI flat tables is the only way to fix this.
- C6 nested has no executable view yet (0 of 30), so it cannot contribute to any evaluation until an adapter exists.
- The "Source families catalogued" column counts the candidate catalogue (340 distinct families), not acquired groups; the gap to the recommended target is computed on that catalogue.

## 2. Allocation of the 231 clusters

| Cohort | Clusters | Groups | Use |
|---|---:|---:|---|
| Technical plumbing calibration | 5 | 5 | engineering checks only, never evidence |
| Unit pilot candidates | 24 | 24 | pilot, balanced across the seven strata |
| Strict confirmatory holdout (protected reserve) | 95 | 96 | sealed; opened only on a recorded owner authorization |
| Outcome-exposed exploratory | 57 | 57 | external validity and sensitivity, never confirmatory |
| Below the floor, descriptive or sensitivity | 50 | 53 | descriptive use only |

## 3. Other design minimums of the 2026-12-11 proposal against the current registry

| Dimension | Proposed minimum | Current value | Status |
|---|---|---|---|
| Distinct domains, none above 25% | at least 12 | 150 domains; largest (Computer Science) 17 of 235, 7% | met |
| Curators, none above 40% | at least 5 | 88 curators; largest uci 71 of 235, 30%; within C1 uci is 100% | met overall, not met in C1 |
| Native time order | at least 8 datasets | C3 time series 40 groups, C4 event sequences 28 groups; chronological order of 3 wave-2 tables unverified | met by category counts, per-table verification open |
| Relational or multi-table | at least 4 sources | C5 36 groups, 37 relational views verified | met |
| Rows, features, anomaly rate strata | at least 6 per stratum | recorded only for the 36 flat inventory datasets (rows 100k or more: 5; below 2% anomalies: 5) | not measured on the 235 groups; the registry has no such fields |
| Mechanism coverage | each mechanism injectable in at least 3 independent datasets | 20 of 32 taxonomy leaves have an operator; every registered operator is applicable to at least 25 groups (P-SEQ 25, P-NEST 30, P-REL 36, P-TS 40, P-TAB 115, temporal batch 47). The two newest operators (D7, D10) are not yet counted in the ledger. 12 leaves have no operator. | met for implemented operators on groups, not on independent sources; 12 leaves open |

## 4. Confirmatory requirement against the protected reserve

Design-only requirements from `target_framework.json` (independent sources needed for 80% power, hypothetical standard deviation; no design effect, no planning ratio) compared with the 95-cluster protected holdout:

| Metric and effect | sigma | k = 1 | Holm k = 3 | Holm k = 6 | Fits in 95? |
|---|---:|---:|---:|---:|---|
| Recall at matched alert budget, delta 0.05 | 0.05 | 10 | 14 | 16 | yes |
| | 0.10 | 34 | 45 | 52 | yes |
| AUPRC, delta 0.05 | 0.05 | 10 | 14 | 16 | yes |
| | 0.10 | 34 | 45 | 52 | yes |
| AUROC, delta 0.02 | 0.05 | 52 | 69 | 80 | yes |
| | 0.10 | 199 | 265 | 307 | no |
| False-positive burden or cost, log ratio 0.22 | 0.05 to 0.10 | 3 to 4 | 3 to 6 | 3 to 6 | yes |

With the design effect and planning ratio of `OWNER_DECISIONS.md` section 1a the picture is tighter: one primary contrast fits at design effect 1.3 (84 of 95), a family of three does not (111 of 95) unless the 52 earlier-study groups are kept and analysed as a mandatory unexposed-only sensitivity (111 of 119). The alert-budget and cost comparisons need few sources; the ranking-quality comparison at a small effect and a large spread does not fit in any scenario.

## 5. Gaps, rationale and feasibility

| Gap | Why it matters | Feasibility |
|---|---|---|
| C1 concentration: one curator, 45 of 52 outcome-exposed | one curation convention drives the flat-table result; no unexposed reserve | acquisition is metadata work (engineering-authorized); admission to the reserve needs the owner |
| C5 relational: 11 families short of the recommended 36 | the thesis topic is pipelines, and relational structure is the closest stratum | candidate discovery by catalogue metadata is feasible; relational view building is the slow step (37 views verified so far) |
| C6 nested: no executable view | a stratum that cannot be evaluated | an adapter is engineering work, no acquisition needed |
| Only 47 of 235 groups executable | real evaluation needs a runnable view and, for most strata, an approved unit | view building continues; evaluation itself stays behind the freeze and the unit approval |
| Row, feature, anomaly-rate and origin fields missing for the 235 groups | stratum minimums for those dimensions cannot be checked | contract change in `contracts/dataset.py` and a metadata pass; no data opened |
| 12 taxonomy leaves without an operator | mechanism coverage is partial | operator work continues (D7 and D10 added; the rest are candidates) |
| AUROC at delta 0.02 and sigma 0.10 | not decidable inside 95 clusters | a design decision: drop it or restate the effect size |

## 6. What the owner decides

1. Whether the strata targets (minimum 15, recommended 28 to 40, ambitious 40 to 55) stand as the exploratory targets, and whether C1 and C5 are the two acquisition priorities.
2. Whether confirmatory acquisition of non-UCI flat tables and further relational sources is authorized; this document does not authorize it.
3. Which primary contrast family is carried (1, 3 or 6 comparisons), which fixes the required reserve of section 4.
4. Whether the registry fields (curator already present; rows, features, anomaly rate, time order to add) are added before the next gap table.

Not claimed: no detector, fault, ranking or recall outcome of any study was used; the numbers above describe the corpus, not detector performance.
