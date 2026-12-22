# Third-round incident search log, 2026-12-22


**Opened and used:**
- The six listed Wikimedia pages, the Wikimedia data-issues index, and the dumps readmes, legal page and listings.
- The FAC reliability page, the concerns index, all ten concern pages, the curation log and its two entries, the download pages and GitHub issue 5464.
- The Cloudflare, ONS, UKSA and LootLocker pages in the records.

**Opened, not recorded:**

| Source | Result |
|---|---|
| [Wikimedia 2023-01-08 webrequest loss](https://wikitech.wikimedia.org/wiki/Data_Platform/Data_Lake/Data_Issues/2023-01-08_Webrequest_Data_Loss) | Usable reserve. Network problems at one datacenter, about 2.83% loss, not recoverable. |
| [Wikimedia 2023 eventgate loss](https://wikitech.wikimedia.org/wiki/Data_Platform/Data_Lake/Data_Issues/2023-11_eventgate-analytics-external_Data_Loss) | Usable reserve. Stream-config race condition, from 2020-12-02 to 2023-11-06. |
| [Wikimedia 2024 unique-device inflation](https://wikitech.wikimedia.org/wiki/Data_Platform/Data_Lake/Data_Issues/2024-09-20_Unique_Devices_by_Family_Inflated_Due_to_Miscategorized_Traffic) | Usable reserve. Bot heuristics not applied to redirects. |
| [Wikimedia 2018 EventLogging gap](https://wikitech.wikimedia.org/wiki/Incident_documentation/20180705-EventLogging-in-Hive) | Usable reserve. Kafka deleted log segments early. |
| [HMRC 2025 announcements](https://www.gov.uk/government/statistics/schedule-of-updates-and-announcements-for-hmrcs-statistics/2025-hmrc-statistics-announcements) | A period-mislabel correction for Tax-Free Childcare, with no cause given. |

**Negative or failed:**
- **Schema change:** three searches found no primary post-mortem of an upstream schema change breaking a pipeline, only vendor blogs and small project issues. I41 is a permissions change that exposed extra metadata, not a source schema change.
- **Stale data:** no primary stale-data post-mortem found.
- **Relational orphans:** no primary engineering post-mortem found, only GitHub bug reports.
- **GitHub Events API:** the August 2025 payload change is an announced change, not an incident. The page was seen only in search results.
- **HTTP 404:** `support.google.com/analytics/answer/13366912` and an ONS producer-price methods-review URL, both guessed by me.
- **Google Analytics anomalies and CMS or CDC duplicate notices:** searches found nothing usable.

**Not opened:** the three later Wikimedia bot-spike entries listed in the index (2026-06-10, 2026-10-16, and the Wikidata one among them) beyond their titles. In that index, two entries are bot spikes dated 2026-06-10 and 2026-10-16.


No data values were downloaded or inspected, so no record shows that its symptom is present in a public file.
