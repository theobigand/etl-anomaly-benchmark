# Naturally occurring ETL data-quality incidents: assessment (2026-12-26, issue #521)

Desk assessment. No detector was run, no confirmatory reserve was opened, no dataset was added to the
corpus and nobody was contacted. Pages were read partly through a tool that returns extractions;
entries marked "file read" were checked against the downloaded file.

## Result

1. **One source is conditionally eligible: the correction log of the Johns Hopkins (JHU CSSE) COVID-19
   repository.** Earlier searches missed it. It supports at most a single-source pilot.
2. **No eligible panel exists** among the sources examined. A study comparing detector families needs
   several independent producers. That is a no-go for a comparative or confirmatory claim.
3. **The inventory of 18 upstream-labelled datasets was wrong.** Only 3 record an upstream label, and
   all 3 mark equipment faults. The count came from reading the text "none; ..." as true.

## Eligibility

The natural class of `EVIDENCE_CLASSES_AND_TEMPORAL_PROTOCOLS_2026-12-20.md` (section 2) applies
unchanged: independent documented marking, a licence that allows local analysis, no link to an exposed
group within one estimand, at least 30 unmarked and 5 marked units per series, and the source's own
time order. An ETL incident source must in addition record:

| Item | Requirement |
|---|---|
| Fault | arose while data were collected, transformed or published; not injected or induced |
| Affected load | the load, or the cells, can be identified |
| Time and boundary | when the wrong data were published and, if known, when corrected |
| Mechanism | stated by the producer; otherwise recorded as unknown |
| Severity | old and new values, or counts of affected records |
| Healthy controls | loads or cells of the same pipeline with no recorded correction, treated as unmarked and not as proven correct |
| As-published state | the data before correction can still be obtained |

## The conditionally eligible source

Repository: <https://github.com/CSSEGISandData/COVID-19> (archived, last change 2023). Licence: CC BY
4.0, stated in the README terms of use. File read: `csse_covid_19_data/csse_covid_19_time_series/Errata.csv`,
last commit `4477f544`, SHA-256 `a3835f822101ed1dc2a8cf00ffeeef54135d2499586c733d7e82aae311007ac0`.

| Property | Observation |
|---|---|
| Pipeline | automated collection from many public sources, fusion and daily publication of time series ([Dong et al., 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9432867/)) |
| Marking | the producer's data README says errors from its own collection are listed in the errata file, and changes made by a source are listed separately in the README |
| Content | 70,192 rows: update date, file, location, field, old value, new value, comment; 69,854 carry one date field with both values |
| Stated mechanism | 50 rows (15 combinations of update date and reason) name a processing fault, such as duplication, double counting, a failed scraper or a product-generation error |
| Unstated mechanism | 68,879 rows say only "Correct ... data" |
| Units | rows with a stated fault: 164 marked cells in 40 series, 13 series with at least 5. All rows: 64,309 marked cells in 3,323 series, 924 with at least 5 |
| As-published state | recoverable from the commit history. Checked for one row: France, 2 November 2020, reads 1,419,295 at commit `bc7e07b0`, the old value in the errata |
| Overlap with the corpus | none with this producer; the corpus holds two CDC vaccination tables, the same subject from another producer |

Limits that any study must carry:

- **One producer.** One provenance group, so no interval over datasets and no ranking of families.
- **Selection by an automated detector.** The pipeline flagged large changes with dynamic thresholds
  and held them for manual review before publication. Errors that reached publication are those the
  gate passed or a reviewer released. A score on them is a score on that residue.
- **Marking procedure only partly documented.** It is not recorded per row who found a fault or how.
  The producer's own rule separates collection errors from source changes, but 98% of rows give no
  reason, so that separation cannot be verified.
- **Retrospective labels.** Corrections were made after publication, sometimes months later. Cells
  never corrected are not proven correct.
- **Domain.** Cumulative public-health counts. It says nothing about other pipelines.
- **Seen before protocol.** The labels and reason texts have been read for this assessment. No rule
  or detector was run on the data.

### Pilot design (draft, not registered, not authorised)

- Unit: one location's newly published cell on one day, scored from that day's commit and earlier
  commits only. Later commits and the errata file are read by the evaluator alone.
- Primary marks: rows with a stated processing fault. Secondary marks: all errata rows, reported
  separately and never pooled with the primary marks.
- Split by time: first 60% of days for fitting, next 20% for the threshold, last 20% for evaluation.
- Detectors, fixed before any score: two rules (a fall in a cumulative count; a daily increment above
  the validation quantile) and the registered tabular detectors on increment features. No tuning on
  marked cells.
- Budget: 1% false alerts on validation. Report recall by stated mechanism, false alerts per 100
  unmarked cells and delay, with no family ranking.
- Stop if the evaluation block holds fewer than 5 primary marks in the eligible series.

## Every candidate examined

"Earlier" points to the record of the previous reading; its decision stands unless stated.

| Source | Natural fault | ETL or data quality | Marks | Licence | Disposition |
|---|---|---|---|---|---|
| JHU CSSE errata | yes | yes | producer; detector-gated | CC BY 4.0 | **conditionally eligible**, one source |
| [FBPosts dirty and clean](https://github.com/sergred/automating-data-quality-validation-data) (file read) | yes, crawl errors | partly | authors' semi-automatic cleaning; rows that could not be cleaned removed | repository Apache-2.0; post content terms not established | not eligible: in 1,589 aligned rows the differences are letter case (279) and boilerplate text (254); no incident boundaries |
| [CleanBench](https://arxiv.org/abs/2612.17791) | yes, cell errors | data quality, not ETL | candidates proposed by a language model, verified by people | paper CC BY 4.0, code MIT; table terms not checked | useful, out of scope: static tables, no loads or time; candidate generation is a detector |
| [Cleaned EIA-930 demand](https://github.com/truggles/EIA_Cleaned_Hourly_Electricity_Demand_Data) (search result only) | yes | yes | cleaning algorithm, from the search summary | not checked | automatically generated labels, pending a source reading |
| [COVID Tracking Project annotations](https://datadryad.org/dataset/doi:10.7272/Q6JD4V1G) (search result only) | n/a | reporting definitions | notes on definitions, not fault marks | not checked | not fault annotations |
| [DataTrace](https://arxiv.org/abs/2611.18926) | mostly injected | pipeline code | derived mechanically | not stated in the part read | synthetic for this purpose |
| [CloudIR-Bench](https://arxiv.org/html/2610.29185), IncidentDB (search results only) | yes | cloud operations | post-mortems | not checked | out of scope: no pipeline data |
| NOAA GHCN and NDBC quality flags (search results only) | yes | sensor data quality | mostly automated checks, some manual flags | not checked | not reviewed at source; automated flags are not independent marks |
| [Common Crawl errata](https://commoncrawl.org/errata) (search result only) | yes | yes | producer's list | not checked | documented incidents; data check not done |
| Wikimedia data issues, Federal Audit Clearinghouse, GH Archive, PyPI | yes | yes | producer or user reports | see earlier | unchanged: documented incidents without verified evaluation data (`incident_search_2026-12-22.md`, `README_round3.md`) |
| IBM Cloud Console, PreDist, MetroPT-3, CARE, ESA, Server Machine Dataset, ChronoGraph | yes or induced | equipment or service telemetry | producer | see earlier | useful telemetry, out of scope (`dataset_search_2026-12-23.md`, `candidate_reviews_2026-12-24.md`) |
| SKAB, NAB | induced testbed faults; mixed windows | sensor and cloud metrics | producer | see `natural_temporal.md` | exploratory study already run; not ETL data |
| GAIA, LEMMA-RCA, Exathlon, Flow-Bench | injected | operations | injection records | see earlier | synthetic |
| GHALogs, LogChunks | yes | software builds | run status or cause passages | see earlier | out of scope |
| Raha, Flights, ETL autoencoder data | unclear | data cleaning or ETL | undocumented or automated | see earlier | insufficiently documented |
| Loghub HDFS and BGL | yes | system logs | procedure not read | research use | proxy labels |

## The 18 datasets counted as labelled

| Recorded value | Datasets | Meaning |
|---|---:|---|
| "none" | 6 | no upstream label |
| "none; ..." with a reason | 9 | operational categories exist and were judged not to be ETL faults |
| text describing fault events | 3 | Backblaze drive failures; two CARE wind-farm logbooks: equipment faults |

The derived records, the thesis, the decks and the local explorer now say 3.

## Search log

Web searches and repository reads on 2026-12-26: public incident and observability benchmarks; dirty
and clean versions of ingested batches; industrial pipeline failure data; revision histories and
errata of open data; provider incident logs; reviewed quality flags; COVID-19 reporting anomalies;
cleaned EIA-930 data; machine-readable correction logs; pipeline diagnosis benchmarks; incident
corpora on Hugging Face; COVID Tracking Project annotations. Not searched: sources behind a login,
vendor support records and non-English sources.

## Acquisition and collaboration strategy

One eligible source is not a panel. Two routes remain.

**Public correction logs.** Look for other pipelines that publish old and new values with a reason and
keep their history. Screen with the same table before reading any value.

**Data owners.** Candidates, chosen because each already publishes incident or correction records:
Wikimedia Data Platform (data issues register), the US Federal Audit Clearinghouse (curation log),
Catalyst Cooperative (public utility data pipelines), Common Crawl (errata) and the UK Office for
National Statistics (corrections). None has been contacted, and contact needs the author's explicit
go-ahead.

Minimum data requested:

- at least 90 consecutive loads of one pipeline, with at least 5 incidents and 30 unaffected loads;
- the data as first published and after correction, or a change log with old and new values;
- per incident: affected loads, start and end, mechanism, and how it was detected;
- permission for local analysis and for publishing aggregate results, stated in writing.

Anonymisation: no personal data. Direct identifiers removed by the owner before transfer, free text
dropped, keys replaced by salted hashes kept by the owner, and timestamps shifted only by a constant
that preserves order and intervals. Nothing from the author's employer.

### Contact draft (not sent)

> Subject: Research use of your data-correction records
>
> Hello. I am writing a Master's thesis at ESILV on detecting data-quality faults in ETL pipelines.
> Its evidence rests on injected faults, and I would like to test it on real ones. Your public
> [data issues register / correction log] records incidents of the kind I need. Would the data as
> first published for the affected periods still be available, or a log of the values changed? I need
> no personal data, would analyse it locally, would publish only aggregate results, and would share the
> findings with you before any publication. A short reply saying this is not possible is also useful.
> Thank you.
