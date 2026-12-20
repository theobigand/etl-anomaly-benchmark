# Round 2 search log (2026-12-19)

Sources opened for the second incident round (records I8 to I23 in `records_round2.json`). Each URL was fetched with WebFetch on 2026-12-19; the tool returns a model-written summary of the page, so "read" means the reader reported the page as read, and quotations are the reader's quotes. Search results were used only to find candidates; a URL that appeared only in a search result and was not opened is listed separately and was not used.

Selection rule applied before searching: data pipeline, ETL/ELT, warehouse, streaming or batch platform, data quality, schema change, late/missing/duplicate/corrupt data, or analytics/reporting outage; primary report of the affected organisation only; at most 2 incidents per organisation; no taxonomy material read or used.

## Opened and kept (16)

| Record | URL opened | Organisation | Result |
|---|---|---|---|
| I8 | https://about.gitlab.com/blog/2017/02/01/gitlab-dot-com-database-incident/ | GitLab | kept, high |
| I9 | https://aws.amazon.com/message/11201/ | Amazon Web Services | kept, high |
| I10 | https://github.blog/2018-10-30-oct21-post-incident-analysis/ (301 to the URL below) | GitHub | kept, high; the redirect target was read |
| I10 | https://blog.github.com/news-insights/company-news/oct21-post-incident-analysis/ | GitHub | kept, high |
| I11 | https://aws.amazon.com/message/101925/ | Amazon Web Services | kept, high |
| I12 | https://trigger.dev/blog/clickhouse-too-many-parts-postmortem | Trigger.dev | kept, high |
| I13 | https://status.treasuredata.com/incidents/mrnh2jc0kmqb (302 to the URL below) | Treasure Data | kept, high; redirect target read |
| I13 | https://status.treasure.ai/incidents/mrnh2jc0kmqb | Treasure Data | kept, high |
| I14 | https://posthog.com/handbook/company/post-mortems/2026-02-20-posthog-us-logs-data-loss.md | PostHog | kept, high |
| I15 | https://posthog.com/handbook/company/post-mortems/2025-11-15-persons-db-migration.md | PostHog | kept, medium (timeline only linked; appendix diagrams unreadable) |
| I16 | https://status.astronomer.io/incidents/01KN85964QARZ2SAPY54WAF4B5/write-up | Astronomer | kept, high (year not stated on the page) |
| I17 | https://analytics.status.atlassian.com/incidents/vfnjy90d7vhy | Atlassian | kept, high |
| I18 | https://www.pagerduty.com/eng/august-28-kafka-outages-what-happened-and-how-were-improving/ | PagerDuty | kept, medium (timeline and architecture images not visible) |
| I19 | https://status.fullstory.com/incidents/gl80y35zbmkf | Fullstory | kept, high |
| I20 | https://because.gitbook.io/because/incident-reports/double-counting-in-analytics | Because (company name not stated in the text read) | kept, high |
| I21 | https://status.sentry.io/incidents/f2nr1rnzcx0l | Sentry | kept, high |
| I22 | https://status.sentry.io/incidents/pb2zf10q85wn | Sentry | kept, high |
| I23 | https://www.honeycomb.io/blog/honeycomb-incident-report-kafka-maintenance-on-may-4-7-2026 | Honeycomb | kept, high |

## Opened and rejected

| URL opened | Reason |
|---|---|
| https://www.datadoghq.com/blog/2023-03-08-multiple-sources-outage/ | unreadable: HTTP 404 (URL guessed; a corrected Datadog URL was found by search but not opened, and Datadog was not pursued further) |
| https://www.atlassian.com/engineering/... | not a source: malformed placeholder URL in a tool call; the call returned the Atlassian marketing homepage, which is not an incident report |
| https://gitlab.com/gitlab-com/gl-infra/production/-/issues/5126 | not usable: the page has no stated data state or cause, and its incident-review sections are template text |
| https://community.atlassian.com/t5/Atlassian-Analytics-articles/Resolved-Incident-Data-Lag-in-Atlassian-Data-Lake-Update/ba-p/2466036 | unreadable: only the title arrived |
| https://bugzilla.mozilla.org/show_bug.cgi?id=1759032 | not an incident report: a retrospective-scheduling bug with no stated data impact, cause or findings |
| https://status.launchdarkly.com/incidents/j2fhmprmf37y | status notice without stated cause and no post-mortem |
| https://gitlab.com/gitlab-org/modelops/ai-model-validation-and-research/ai-evaluation/prompt-library/-/issues/469 | unreadable: HTTP 403 |
| https://status.fivetran.com/incidents/4934klcxrktk | unreadable: only the page title arrived |
| https://status.hookdeck.com/incident/904234 | status update only: the linked post-mortem is on an external Notion page and its content is not in the page; the page's timestamps conflict |
| https://pulsetic.com/status/mixpanel/incidents/5430/ | not primary: third-party status aggregator reproducing a Mixpanel post-mortem |

## Seen in search results, not opened (not used)

- https://thenewstack.io/the-weekend-our-pipeline-processed-the-same-data-47-times/ : first-person retelling, not primary
- https://dev.to/... and other DEV Community, Medium, HackerNoon and vendor blog posts on schema drift, idempotency and data quality: general guidance or first-person accounts, not primary incident reports
- https://venturebeat.com/... (the InMarket account): already in round 1 (I5, I6)
- https://status.honeycomb.io/incidents/rqp7q8pmm54y (Honeycomb "Ingest Outage in US and EU", June 2026): not opened; the search snippet described a rollback only, and the Honeycomb blog report I23 was used instead
- https://status.sentry.io/incidents/pb2zf10q85wn and other Sentry status pages: the two used are I21 and I22; other Sentry pages were not opened
- https://status.hightouch.io/incidents/kjx8tsj8krsq (upstream AWS outage): not opened
- Other status-page entries in search results (Amplitude, Fullstory 2025, PostHog ingestion, Sentry 2025, Honeycomb 2022, Langfuse, Datadog status pages, Astronomer others, Microsoft Q&A, Wikimedia Phabricator, Google Cloud docs, Shoreline): not opened; generic documentation or status entries without post-mortem text in the snippets

## Mechanism coverage of the 16 kept records

Infrastructure or capacity (I9, I11, I21, I22); network partition and failover (I10); operator or backup failure (I8); replication or storage bug (I14); migration or cutover (I15, I17, I20, I23); configuration or code change (I13, I16, I18, I19); partition or late-data design (I12); no schema-change, duplicate or upstream-vendor-outage record was found among the opened primary sources (I18 mentions duplicates in chat and webhook delivery; not a primary mechanism). Gaps are reported, not padded.

## Honest count

- 16 records kept (I8 to I23), 13 distinct organisations (none overlaps the seven round-1 organisations), no organisation with more than 2 records.
- 28 fetch calls in total: 18 for kept pages (two of them are redirect hops to the same records) and 10 for rejected pages (one of these was a malformed call that returned a marketing homepage).
- Evidence quality: 14 high, 2 medium (I15, I18: partial). Read depth is recorded per record.
- No schema-change incident and no duplicate-records incident from a primary source was found in the searches; the target mix was not fully met for those mechanisms.
