# Screening for natural faults and revision logs (#521, 2026-12-28)

Public pages and files only; nobody was contacted. Criteria unchanged.

| Candidate | What was found | Decision |
|---|---|---|
| US Census LEHD, [QWI data notices](https://lehd.ces.census.gov/doc/QWI_data_notices.pdf), 2020Q2 imputation error | producer states a processing error; faulty and corrected releases retrievable from the Internet Archive | **evaluated as an isolated incident** ([results](lehd_incident_results_2026-12-28.md)); not enough for a comparative study |
| same notices, North Carolina state-government jobs placed in Wake County since 2009 | corrected from R2025Q1; old releases archived | not taken up: the notice does not say whether the source reports or the processing caused it |
| [NHTSA NASS change log](https://static.nhtsa.gov/nhtsa/downloads/NASS/Change_log.html) | states wrong codes and zero weights, some with the true value, and says files were reposted | not eligible as found: the earlier files were not located; the cases read involve a handful of cells or one code |
| [HM Land Registry price paid](https://www.gov.uk/guidance/about-the-price-paid-data) | monthly file marks additions, changes and deletions | a real change log without earlier values or a stated fault; not downloaded |
| US Census ACS errata | re-released files described with old and new codes | not screened further |
| BLS errata pages | refused automated access | not read |
| CMS Open Payments | refused automated access | not read |
| Johns Hopkins `Errata.csv` | 70,192 rows with old and new values | evaluated as a revision log, not as fault truth ([results](producer_replication_results_2026-12-28.md)) |

The recorded PUDL predictions (#548) are unchanged and nothing was evaluated against them.

## Added later on 2026-12-28

| Candidate | What was found | Decision |
|---|---|---|
| Delphi COVIDcast, [changelog](https://krivard.github.io/delphi-epidata/api/covidcast_changelog.html), survey "tested" signals, November 2020 | producer states a processing error; the public API serves every issue of each value, so faulty and corrected values are recoverable | **evaluated as an isolated incident** ([results](covidcast_incident_results_2026-12-28.md)) |
| same changelog, duplicate survey weights, June 2020 | producer states the error; says the correct data were "restored" | not screened: whether the faulty issues are still served was not checked |
| same changelog, USAFacts deaths file holding case data, October 2020 | a file-level upstream fault; the bad issue was removed from the API | not eligible: the faulty version is not recoverable there |

Anonymous API access allows 60 requests an hour; no account was created.
