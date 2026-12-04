# Dataset record reconciliation (2026-12-04)

Read-only join of `verification/evidence/dataset_registry_v2/acquired_sources.json` (acquired records) with the groups of `corpus_technical_audit.json`. A record is linked to a group when its `system`, `family` or `id` equals a group id or one of the group views. No detector, score or real execution was involved.

## Counts

| Measure | Count |
|---|---:|
| Acquired records in `acquired_sources.json` | 338 |
| Linked to a provenance group | 247 |
| Not linked to any group | 91 |
|   of which structural validation failed | 59 |
|   of which structurally valid but flagged not eligible | 4 |
|   of which structurally valid and eligible, but no group link found | 28 |
| Records with upstream terms `not_verified` | 20 |
|   of which linked to a group | 0 |
| Provenance groups in the audit | 235 |
| Groups with no acquired record by these keys | 11 |
| Groups executed or scientifically approved | 0 |

The earlier figures of 354 records, 275 grouped and 79 ungrouped are not reproducible from the committed evidence: the acquired-record file holds 338 entries and the join above gives 247 grouped and 91 ungrouped. The earlier figure was therefore withdrawn rather than reconciled by assumption.

## Disposition by class

| Class | Disposition | Next step |
|---|---|---|
| Linked to a group | Registered, acquired, structurally valid, independently grouped, technically assessed. Not scientifically approved, not executed. | Per-cohort evaluation after owner decisions (#269). |
| Structural validation failed, ungrouped | Excluded from groups until repaired. Reasons are in the record `reason` field. | Repair the view or record a final exclusion with the reason; do not force a group. |
| Structurally valid, flagged not eligible | Excluded by the eligibility rule. | Keep excluded unless the rule itself is amended. |
| Structurally valid, eligible, no group link | Pending remediation: acquired and valid but absent from the 235 groups. | Decide independence (generating system), build a registered view, add the group (additive, new digest). Needs the governed registration path. |
| Upstream terms `not_verified` | Legal usability unconfirmed. Public availability is not permission. | Read the original publisher terms; update `upstream_status` with the source. |

## Structural validation failed and ungrouped (59)

`monash:4656032`, `monash:4656042`, `monash:4656144`, `ukspend_charity_commission`, `ukspend_nice`, `ukspend_ofsted`, `rejected:tate`, `ocds_netherlands`, `rejected:usaspending`, `uci:172`, `uci:492`, `google_cluster_2019a`, `zen_datacenter_traces`, `zen_nyc_telematics`, `zen_pure_requirements`, `flat:uci:1:C2a`, `flat:uci:105:C2a`, `flat:uci:117:C1`, `flat:uci:12:C2a`, `flat:uci:144:C2a`, `flat:uci:161:C1`, `flat:uci:183:C1`, `flat:uci:2:C2a`, `flat:uci:222:C1`, `flat:uci:225:C1`, `flat:uci:277:C1`, `flat:uci:3:C2a`, `flat:uci:30:C2a`, `flat:uci:33:C2a`, `flat:uci:336:C1`, `flat:uci:373:C1`, `flat:uci:426:C1`, `flat:uci:445:C1`, `flat:uci:45:C2a`, `flat:uci:47:C2a`, `flat:uci:50:C1`, `flat:uci:503:C1`, `flat:uci:529:C2a`, `flat:uci:544:C1`, `flat:uci:563:C1`, `flat:uci:571:C1`, `flat:uci:579:C1`, `flat:uci:582:C1`, `flat:uci:60:C2a`, `flat:uci:603:C2a`, `flat:uci:697:C2a`, `flat:uci:70:C2a`, `flat:uci:722:C1`, `flat:uci:759:C2a`, `flat:uci:83:C2a`, `flat:uci:863:C1`, `flat:uci:878:C2a`, `flat:uci:887:C2a`, `flat:uci:89:C2a`, `flat:uci:9:C2a`, `flat:uci:90:C2a`, `flat:uci:913:C2a`, `flat:uci:915:C2a`, `flat:uci:936:C2a`

## Structurally valid, not eligible, ungrouped (4)

`monash:4654833`, `monash:5121965`, `monash:5122535`, `openfda_food_enforcement`

## Structurally valid, eligible, ungrouped (pending remediation) (28)

`monash:4654773`, `monash:4656009`, `monash:4656014`, `monash:4656022`, `monash:4656027`, `monash:4656049`, `monash:4656058`, `monash:4656096`, `monash:4656110`, `monash:4656132`, `monash:4656626`, `monash:4656719`, `monash:4659727`, `monash:5122114`, `monash:5184708`, `openfda_drug_label`, `ukspend_mhra`, `ukspend_nhsbsa`, `uci:357`, `uci:374`, `uci:360`, `uci:560`, `uci:799`, `uci:849`, `uci:851`, `rki_notaufnahme`, `rki_hospitalisation`, `zen_clue_lds`

## Limits

The link rule is a key match, not a provenance judgement: a record could belong to a group under a different identifier. The 28 pending records are the ones most likely to be mislinked rather than missing, and each needs a person to decide independence before any group is added.

Record-level data: `evidence/dataset-record-reconciliation-2026-12-04/records.json` (one entry per acquired record with its linked groups, flags and disposition).
