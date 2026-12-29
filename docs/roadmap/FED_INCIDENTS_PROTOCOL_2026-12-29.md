# Processing incidents of the Federal Reserve Board, read as issued (#521)

Registered before the eligibility queries and before any check below was computed. The owner approved the design on
2026-12-29. Retrospective and exploratory.

## Producer and archive

The Board of Governors publishes dated correction notices in the announcement feeds of its statistical releases
(G.5, G.17, G.19, G.20, H.3, H.4.1, H.6, H.8, H.10, H.15, Z.1). The Federal Reserve Bank of St. Louis keeps what was
published on each day in [ALFRED](https://alfred.stlouisfed.org/). ALFRED is a second institution's record, not the
producer's file, and keeps one state a day: an error corrected the same day cannot be recovered. A version counts as
holding the fault only if it differs from the corrected version on the cells the notice names, and, where the notice
quotes the wrong value, shows that value.

**Seen before this protocol:** the notices; the vintages of the state and local bond rate (July and August 2016), of
the euro rate (August 2026) and of the prime rate (June 2022; it does not hold the fault); one vintage of industrial
production used to test the address.

## An incident counts when

1. the notice says values the Board published were wrong (not labels, formats, missing data or file packaging), and
   does not place the fault with a named source;
2. ALFRED holds both a faulty and a corrected version of the same cells;
3. it has its own notice and cause: several series or dates in one notice are one incident. Notices of the same kind
   of fault in the same release are also reported merged, since a shared cause cannot be ruled out.

A **primary cell** is a (series, reference date) in the notice's scope whose value differs by more than 0.1% between
the two versions. Panel rule, unchanged: at least 5 incidents, 30 primary cells, none above 60% of them. **Passing
it starts no comparison of detector families**; it only says how much natural evidence one more producer gives.

## Candidates

Every notice of the feeds that says published values were wrong, with the series that carry them: state and local
bond rates (June and July 2016); exchange rates of 3 August 2026; monthly exchange rates and indexes of July 2024 and
of November 2026; dollar indexes revised after 1 October 2024, after 6 January 2025, after 1 May 2026, in January 2020
and in February 2019; nominal indexes of April and August 2012; the bolivar rate of January 2019; prime rate of March
2020 and June 2022; Treasury rates corrected in November 2017; industrial production indexes of May 2006; vehicle
assemblies of May 2016 and June 2024; consumer credit interest rate of January 2008; financial accounts of March 2007,
June 2016, March 2021 (house prices), June 2021 (corporate memo items) and December 2023 (money market funds).
Excluded now: Treasury rates of April 2017 (the notice names an external provider) and of February 2019 (Treasury
source); corrections of labels, precision of files or missing values.

## Checks (read on one version unless stated), for every incident that counts

Each cut-off is the largest value of the statistic over the 250 observations of the same series before the affected
dates (all earlier observations if fewer; at least 30, else not evaluable). Nothing is fitted.

| Check | Statistic | Responds to |
|---|---|---|
| jump | absolute log change from the previous observation (absolute change if values can be zero or negative) | a discontinuity |
| repeat | length of the run of identical values ending at the observation | values that stopped updating |
| across series (exchange rates and indexes) | distance of an index's log change from the mean log change of the currencies of the same version | disagreement between published fields |
| previous version | an already published value differs by more than 0.1% | change of history |

Read for three objectives, separately: **event** (does a flag fall on the first faulty date, or on the first right
date after the last one); **state** (share of faulty cells flagged); **localisation** (share of flagged cells in the
affected window that are faulty). **Negative controls:** the same cells in the corrected version; observations of the
250 before the affected dates (background rate, zero by construction for the cut-off itself, so read on the 250 before
those where they exist); series the notice does not name, where the release has them. Every counted incident is
reported; nothing is pooled into a ranking.

**Amendment, before any result was computed (the first run stopped while reading an empty file):** three series
identifiers in the tool did not exist. Separate car and truck assembly series were dropped (total assemblies remain),
and the mutual-fund bill holdings are read from BOGZ1FL653061113Q.
