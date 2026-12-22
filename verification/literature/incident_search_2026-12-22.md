# Search for natural anomalies and documented incidents, 2026-12-22

Follows section 2 of `docs/roadmap/EVIDENCE_CLASSES_AND_TEMPORAL_PROTOCOLS_2026-12-20.md`. Desk search with model-assisted page extraction; unless marked "verified", entries were read in part only and quotes need checking against the page. No record was coded under `docs/research/incident_validation/coding_rule_v2.md`, so the incident-supported coverage tier stays zero. Previously recorded sources (SKAB, NAB, the two incident rounds, the relational orphan sources) are not repeated.

## Search log

| Search string | Result |
|---|---|
| public dataset labelled data pipeline incidents data quality anomalies real production ground truth download | negative: demos and generic benchmarks |
| Zenodo dataset CI/CD OR data pipeline production incidents labelled telemetry 2024 2025 "ground truth" | IBM dataset; no CI/CD failure set |
| Wikimedia incident report data pipeline data loss webrequest | Wikitech data-issues register |
| GH Archive missing data incident GitHub events gap hours | gap reports |
| public dataset errata NYC TLC OR Citi Bike republished notice | US audit clearinghouse notice; negative for TLC and Citi Bike |
| Exathlon benchmark Spark streaming traces license | Exathlon |
| relational dataset real referential integrity violations documented orphan records | Meta Kaggle (KGTorrent); negative for CTU |
| Wikitech Data Platform "Data Issues" mediawiki_history OR pageview OR unique devices | bot spike and duplicate revision pages |
| OpenStreetMap OR Crossref OR OpenAlex OR PyPI OR npm corrupted dump postmortem | negative |
| postmortem published anonymized telemetry data download "we are releasing the data" | negative |
| PyPI download statistics BigQuery missing data linehaul incident | linehaul issue 30 |
| Loghub HDFS BGL anomaly labels license | labelling procedure only in secondary snippets |
| LEMMA-RCA dataset license OR AIOps challenge dataset GAIA license 2025 | licence conflict for LEMMA-RCA; nothing on GAIA |
| Flights Beers Rayyan data cleaning benchmark real errors | negative for licence and provenance |
| procurement OR campaign finance open data known issue orphan | negative |

## Candidates

| Source | Producer | Licence | Label procedure and data | Taxonomy | Decision |
|---|---|---|---|---|---|
| [IBM Cloud Console telemetry](https://zenodo.org/records/14062900) v1.0 ([paper](https://arxiv.org/abs/2411.09047)) | TMU and IBM | CC BY 4.0 (verified from the record) | 25 windows from issue tracker, instant messenger and test log (file verified, MD5 d87f9add1d127c66dbe6158ae56c2a64); 39,365 five-minute intervals | operational (O1) | **Eligible, natural** (operations telemetry, not ETL data; one provenance group) |
| [Wikimedia traffic loss 2021-22](https://wikitech.wikimedia.org/wiki/Data_Platform/Data_Lake/Data_Issues/2021-06-04_Traffic_Data_Loss) and [pageview files](https://dumps.wikimedia.org/other/pageviews/readme.html) | Wikimedia | data CC0 | producer report: a version mismatch stopped publishing, 2021-06-04 to 2022-01-27 | B1 | documented incident; pending a check that the public files still show it |
| [Wikimedia request producer stop, 2025](https://wikitech.wikimedia.org/wiki/Data_Platform/Data_Lake/Data_Issues/2025-06-30_Haproxykafka_silently_stopped_sending_request_data_to_Kafka) | Wikimedia | data CC0 | outage times per host; cause stated unknown | B1 | pending: a backfill may have replaced the values |
| [Wikimedia bot spike 2025](https://wikitech.wikimedia.org/wiki/Data_Platform/Data_Lake/Data_Issues/2025-06-03_May_2025_spike_in_bot_traffic) | Wikimedia | data CC0 | heuristic relabelling, backfilled | none clearly | descriptive only |
| [MediaWiki history duplicates](https://wikitech.wikimedia.org/wiki/Data_Platform/Data_Lake/Data_Issues/2025-04-11_Mediawiki_History_duplicate_revisions_and_excess_reverts) | Wikimedia | data CC0 | 256 million duplicate events in one snapshot | D3 | descriptive only: the snapshot is no longer kept |
| [Wikimedia temporary-folder clobbering](https://wikitech.wikimedia.org/wiki/Data_Platform/Data_Lake/Data_Issues/2024-10-10_Webrequest_Data_Loss_-_Clobbered_Hadoop_Temporary_Dir) | Wikimedia | derivatives CC0 | about 0.2% average loss | B1 | descriptive only: affected hours unknown |
| [Wikimedia event gateway loss](https://wikitech.wikimedia.org/wiki/Data_Platform/Data_Lake/Data_Issues/2026-11-19_eventgate-analytics_and_eventgate-analytics-external_data_loss) | Wikimedia | page CC BY-SA; data not stated | about 201 million events lost | B1 | descriptive only |
| [GH Archive issue 326](https://github.com/igrigorik/gharchive.org/issues/326) | user report | not stated | reported fall of hourly volume | B1 | descriptive only: no licence, not confirmed by the producer |
| [PyPI linehaul issue 30](https://github.com/pypi/linehaul/issues/30) | PyPI | not stated | process kills caused under-recording in 2018 | B1 | descriptive only |
| [Federal Audit Clearinghouse duplicate rows](https://www.fac.gov/data/reliability/concerns/2024-02-01-duplicate-rows/) | US government | not stated | double submission copied rows; repair pending on the page | D3 | descriptive only until terms and data are confirmed |
| [Loghub HDFS and BGL](https://github.com/logpai/loghub) | LogPAI | research and academic use | labelled; marking procedure not read at source | operational (O2) | proxy until the original papers are read |
| [Server Machine Dataset](https://github.com/NetManAIOps/OmniAnomaly) | NetManAIOps | repository MIT; data not stated | point labels, procedure not documented | O1 | proxy |
| [Meta Kaggle](https://ar5iv.labs.arxiv.org/html/2103.10558) | Kaggle, as described by KGTorrent | not stated | unresolved foreign keys, no producer marks | S1 | possible relational calibration source; not natural class |
| [Exathlon](https://github.com/exathlonbenchmark/exathlon) | research benchmark | CC BY-NC-SA 4.0 | injected anomalies | | rejected for natural and incident classes |
| [LEMMA-RCA](https://lemma-rca.github.io) | NEC | conflicting | simulated faults | | rejected |
| [Raha datasets](https://github.com/BigDaMa/raha) | research | repository Apache-2.0; data not stated | no provenance | | rejected for natural class |

## Next checks

1. Download the IBM telemetry after registration and count marked and unmarked intervals per chronological block.
2. Check whether the Wikimedia pageview hourly files still carry the 2021-22 and 2025 losses.
3. Confirm the Federal Audit Clearinghouse data terms.
