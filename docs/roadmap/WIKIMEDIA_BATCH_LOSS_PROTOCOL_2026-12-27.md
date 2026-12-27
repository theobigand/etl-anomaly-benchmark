# Documented batch data loss in Wikimedia page views (#521)

Registered before the series of this study were fetched. The owner approved the design on 2026-12-27.
**Retrospective and exploratory.** Seen before: the incident pages and their stated loss sizes, and, during the
2026-12-27 comparison of the hourly files with the API, some hourly values inside incident windows.

## A different unit

Lost requests leave no row and no corrected twin: the published series were never repaired. The unit is therefore
**one hourly load**, the truth is the **time window the producer documents**, and no cell-level or size-of-error
claim is made. This is a new unit under its own rule, not a relaxation of the
[cell-level rule](PUDL_ELIGIBILITY_PROTOCOL_2026-12-27.md).

**Eligibility.** A documented loss of page-view requests with a start and an end stated at least to the day, in a
series that is public for that period. At least five incidents. Losses with no dated window (the chronic 0.2% of
2023-2024), losses of other streams and overcounts are excluded.

| Incident | Affected hours (UTC) | Stated loss | Source page |
|---|---|---|---|
| first Kafka upgrade | 2015-08-03, whole day | "significant" | Webrequest, known problems |
| second Kafka upgrade | 2015-08-10, whole day | "significant" | same |
| IPSec enabling | 2015-12-15 17:00 | 19% of text requests | same |
| firewall rule | 2015-12-18 21:00 and 22:00 | not stated | same |
| Kafka failover | 2019-04-01 22:00 | "some" | same |
| cache-host install | 2021-06-04 to 2022-01-27 | 2.8% then 4.3% | data issue 2021-06-04 |
| Singapore data centre | 2023-01-08 08:00 to 14:00 | 2.8% | data issue 2023-01-08 |
| silent log shipper | 2025-05-11 to 2025-07-23 | about 2% | data issue 2025-06-30 |

## Data

Hourly human page views, all projects and access methods, from the public
[pageviews API](https://wikimedia.org/api/rest_v1/) (CC0). For each incident: from eight weeks and four weeks
before the window (or the start of the series) to eight weeks after it.

## Monitors

Both use only hours before the one scored.

1. **seasonal deficit**: minus the log of the hour's views over the median of the same hour of the week in the four
   previous weeks;
2. **sudden deficit**: the seasonal deficit of the hour minus that of the previous hour.

Threshold, per incident and monitor: the 99th percentile of the score over control hours, that is the hours of the
eight weeks before and after the window that lie in no listed window. The threshold is set in hindsight, so one in a
hundred control hours is flagged by construction and only the flags inside windows carry information.

## Measures and reading

Per incident: share of affected hours flagged; whether any of the first 24 affected hours is flagged, and the delay;
ROC AUC of affected against control hours. A monitor **finds** an incident when it flags at least half of its
affected hours, and **notices** it when it flags any of the first 24. The chance of noticing at a 1% flag rate is
printed beside each incident (1 - 0.99 to the power of the hours looked at). Averages are over incidents. No
ranking of the two monitors is claimed.

## What this cannot show

The producer finds most such losses by checking sequence numbers between the sending hosts and the store. That
reconciliation uses records that are not public and is not tested here.
