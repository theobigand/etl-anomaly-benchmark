# Dataset record reconciliation, addendum (2026-12-04)

Supersedes the link rule of `DATASET_RECORD_RECONCILIATION_2026-12-04.md`, which matched records to groups by `system`, `family`
or `id` only. `readiness_facts.json` also records an `independent_group` per record id, and that key was ignored.

## Corrected counts

| Measure | Before | After |
|---|---:|---:|
| Ungrouped records | 91 | 78 |
| Structurally valid, eligible, ungrouped | 28 | 15 |

Thirteen of the 28 were already members of registered groups: `monash:4656626` (melbourne_pedestrian), `ukspend_mhra`
(uk_ledger_mhra), `ukspend_nhsbsa` (uk_ledger_nhsbsa), `uci:357` and `uci:374` (candanedo_umons), `uci:360` (airquality_italy),
`uci:560` (seoul_bike), `uci:799` (elder_home), `uci:849` (tetouan_power), `uci:851` (steel_korea), `rki_notaufnahme` and
`rki_hospitalisation` (rki_surveillance), `zen_clue_lds` (ait_clue). Several of these groups are among the five plumbing groups
or the 57 outcome-exposed groups and keep that status.

## The 15 genuinely ungrouped valid records

Fourteen Monash forecasting-repository series (`monash:4654773`, `4656009`, `4656014`, `4656022`, `4656027`, `4656049`,
`4656058`, `4656096`, `4656110`, `4656132`, `4656719`, `4659727`, `5122114`, `5184708`) and `openfda_drug_label`.

Disposition (evidence-based, conservative): each Monash series has a distinct generating system, but they share one curator
(the compilation) and were not registered as views. They are **not** added to the independent-cluster count and are not used in
the pilot or confirmatory panels. They remain candidates for descriptive and exploratory evaluation after a governed view build
(new digests; additive registration). `openfda_drug_label` is a nested document source: candidate for P-NEST exploratory use,
same condition. Independence is not assumed.

## Licence evidence (Zenodo API, fetched 2026-12-04)

All 18 Monash records of the `not_verified` list that were queried (4656009, 4656014, 4656022, 4656027, 4656032, 4656042,
4656049, 4656058, 4656096, 4656110, 4656132, 4656144, 4656719, 4659727, 5121965, 5122114, 5122535, 5184708) state `cc-by-4.0` in
their Zenodo metadata (compiler licence). The records re-publish third-party series, so upstream terms of each series remain
unread; the status is "compiler licence verified, upstream terms not separately read".

Unresolved, therefore not usable in any experiment: `ocds_netherlands` (the TenderNed terms page assigns rights to the State and
states no reuse licence; a data.overheid.nl listing shows CC-0 per a search snippet, not fetched) and `rejected:usaspending`
(current USAspending terms text not retrieved). Neither is in any panel.

## Not done

The 59 structural failures were not repaired in this cycle; they stay excluded with their recorded reasons. No record was added to
a group.
