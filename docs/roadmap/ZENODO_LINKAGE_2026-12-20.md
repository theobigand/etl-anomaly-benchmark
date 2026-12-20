# Independence of Zenodo candidates beyond catalogue descriptions: public record metadata (2026-12-20)

Tool `tools/zenodo_linkage.py`; records in `verification/evidence/zenodo_linkage_2026-12-20/` (`metadata.json`: the slimmed public record metadata of the 204 Zenodo records of the extended candidate list,
fetched read-only on 2026-12-20, no file content, no error; `linkage_all_keys.json` and `linkage_platform_excluded.json`). Nothing of the data, labels or scores is read.

What is read for each record: the concept record (versions of one record), the uploader account, creators with ORCID identifiers, related identifiers (papers, repositories, other records), grants, communities.
Records are linked in three cumulative tiers and merged in the candidate clusters: tier 1 versions of one record or version-family relations between candidates; tier 2 same uploader account or ORCID; tier 3 same
related-identifier target, grant, community or normalized creator name.

## Result

| Reading | Tier 1 | Tier 2 | Tier 3 |
|---|---:|---:|---:|
| Every shared key links (cautious clusters of 225 before) | 225 | 165 | 152 |
| A key shared by more than 10 records is a platform and does not link (post-hoc, see below) | 225 | 225 | 225 |

(best-case clusters, 259 before: 259, 259, 258 with platforms excluded; 259, 199, 185 with every key.)

- No record is a version of another, and none relates to another candidate by a version-family relation (tier 1 finds nothing).
- Every tier-2 and most tier-3 links come from two platform keys: one uploader account that deposited 61 of the records (a mirror of the Dryad repository, community "dryad") and the broad community "eu" (14
  records). A shared aggregating account is not a shared source: those 61 datasets come from different research groups and deposits, so merging them is over-conservative. The 61 are, however, mirrors of a
  repository, which the origin reading classed as the kept, not excluded, case.
- With platform keys excluded, only one link remains (two records of the same amateur-radio community, already one cluster in the cautious reading), so the metadata gives no further dependence.
- No shared ORCID identifier, grant or related-identifier target links two candidates.

The exclusion rule (a key shared by more than 10 records is a platform) was written after seeing that two keys carry 61 and 14 records, so it is a post-hoc choice; both readings are kept. The conservative
reading (every key links) bounds the effect: 152 cautious clusters, which still covers the single contrast (139 raw) but not the family under any variability scenario of
`CONFIRMATORY_FAMILY_SIZING_2026-12-20.md` beyond the lowest.

## Reading and limits

The metadata supports independence of the Zenodo candidates at the level of record, uploader and declared relations; it does not establish it. It cannot see a shared laboratory under different names, a
shared instrument or collection campaign, or a derived dataset without a declared relation, and the descriptive fields are written by the depositors. Confirmed independence remains limited to what the
duplication audit (content) and these relations support; the rest is assumed.

## Paper, slides, Explorer

No change: none reports candidate independence; justified no-change.
