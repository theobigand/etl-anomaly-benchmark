# Monash upstream terms (2026-12-06)

Evidence class: documentation review of public pages. The Monash and Zenodo `cc-by-4.0` label is the compiler's licence
and does not carry the terms of the original provider; `records.json` therefore records, per record, what the provider's
own page says. The quotes were first returned by a fetch tool that summarises pages; on 2026-12-06 the cleared, research-use and
non-commercial records were re-fetched directly and each quote was found in the raw page text (`direct_verification` in
`records.json`). Records without that direct check keep their stated status and nothing is cleared on the strength of a summary alone.

## Which records

The registry holds 21 Monash records. `monash:4656626` (pedestrian) is already represented by the group
`melbourne_pedestrian` (the `independent_group` key of the readiness facts; the reconciliation table still lists it as
ungrouped because it links by another key), so 20 records are ungrouped. They split as follows, which explains the
earlier counts: the 14 series of the 2026-12-04 addendum are the 13 eligible records with unverified upstream status plus
sunspot (4654773); the 17 Zenodo pages read on 2026-12-05 are the 18 unverified records minus 4656032; the six records
outside the 14 are five that failed structural validation or eligibility (4656032, 4656042, 4656144, 5121965, 5122535)
and FRED-MD (restricted). `records.json` lists all 20.

## Result

| Terms status | Records |
|---|---|
| Cleared, open with attribution | 1 (covid_deaths, CC BY 4.0 of the JHU CSSE repository) |
| Cleared, open as declared by the uploader | 1 (rideshare, CC0 on Kaggle; provider API terms unread) |
| Cleared, non-commercial only | 1 (sunspot, CC BY-NC) |
| Research use only | 1 (tourism) |
| Restricted, not used | 2 (oikolab_weather, fred_md) |
| Unresolved: terms unreadable or not stated | 14 |

AEMO, NREL, the NN5 and KDD Cup hosts, bitinfocharts and the CIF 2016 host could not be opened (HTTP 403, DNS or SSL
failures); GPL licences of R packages govern the packages, not their data.

## Disposition

No record is added to the corpus counts (235 groups, 231 clusters). None has a governed view, an exposure-audit entry or
a utilization-ledger entry, and the three cleared records would at most add three candidate clusters, all curated by the
same compiler, against a requirement of 416. They remain candidates for descriptive or exploratory use after a governed
view is built; the 14 unresolved records stay unusable until their provider terms are read. Retry the unreachable hosts
before reopening this list.
