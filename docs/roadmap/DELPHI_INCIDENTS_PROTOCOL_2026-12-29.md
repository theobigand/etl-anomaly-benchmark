# Processing incidents of one producer: eligibility screening of Delphi COVIDcast (#521)

Registered before any value of a candidate below, other than the incident already evaluated, was queried. The owner
approved the design on 2026-12-29. Retrospective and exploratory.

## Producer and source

Carnegie Mellon's Delphi group collects and computes COVID-19 indicators and serves every publication ("issue") of
every value through a public API. Candidates come from its changelog, source pages and public issue trackers.
**Seen before this protocol:** those notices and the text of the tracker items; no candidate's values.

## An incident counts when

1. the producer states a fault in **its own** collection, computation or publication (a source's own error, a
   removed file without a corrected twin, or a method change does not count);
2. the public API still returns both a faulty publication and a later corrected one for the same cells;
3. it has its own cause: several signals or dates hit by one cause are one incident.

A **primary cell** is one (signal, region, reference day) that the notice's signals and dates cover and whose value in
a faulty issue differs by more than 0.1% from the value in the correcting issue.

## Candidates

| Candidate | Notice |
|---|---|
| "no" answers to the testing question treated as missing | changelog, November 2020 (already evaluated; counts) |
| duplicate survey weights | changelog, 3 June 2020 |
| state population counted twice in per-100,000 signals | indicators tracker 325, October 2020 |
| national per-100,000 values of the combined indicator | indicators tracker 756, February 2021 |
| combined cumulative rates dropped | indicators tracker 467, November 2020 |
| vaccine-barrier survey signals reissued | indicators trackers 1439 and 1442, December 2021 |
| published incidence inconsistent with the producer's own files (cache out of step) | indicators trackers 1685 and 1696, 2022 |
| duplicated input file in the antigen-test indicator | indicators tracker 729, January 2021 |

## Evaluability rule (unchanged from the earlier producers)

At least **5 incidents** with a primary cell, at least **30 primary cells**, and no incident above **60%** of them.
Otherwise a no-go is recorded and no comparison of detectors runs. A pass is an eligibility, not evidence of power or
external validity: one producer, one domain. Any detector comparison needs its own protocol, registered after this
count and before any detector is run.

API access is anonymous (60 requests an hour, at most two multi-valued parameters); queries are one region at a time.

## Screening outcome (2026-12-29, after registration)

One query per candidate, then the tracker comments where a cause had to be settled.

| Candidate | Outcome |
|---|---|
| testing answers treated as missing | **counts** |
| duplicate survey weights | **counts**: values on listed dates differ by 5 to 18% in issues of 9 to 13 May and then revert. Attribution is weaker: the notice is dated weeks after the reversion |
| national per-100,000 values | **counts**: published values near 128,000 per 100,000 in issues of 1 to 16 February, about 46 afterwards |
| combined cumulative rates | **counts**: half the final value in issues of 4 to 12 November; the maintainer states the publication mode that produced it |
| state population counted twice (325) | no: the change was on a test deployment and the served values equal an independent source |
| vaccine-barrier reissue | no: fields were emptied, not wrong; no differing value found |
| cache out of step (1685, 1696) | no: the patch cannot be told apart from source revisions in the served versions |
| antigen-test duplicated file | no: no state series is served |

**Four incidents, five required: no-go.** No comparison of detectors runs. The threshold is unchanged.

## Study of the two new incidents and the weights incident (registered before any check below was computed)

Question: which faults does a publication reveal by itself, and which need an earlier publication, another part of
the output or a constraint? Data: every state (and the nation) for the signals named, all issues around each incident.

- Combined cumulative rates (`confirmed_cumulative_prop` and `_num`): reference days 1 October to 30 November 2020,
  issues 20 October to 30 November.
- National rates (`confirmed_7dav_incidence_prop`, nation and states; `_num`, nation): reference days 15 January to
  28 February 2021, issues 20 January to 1 March.
- Survey weights (`smoothed_wcli`): reference days 1 April to 1 June 2020, issues to 20 June.

A faulty issue is one with a value more than 0.1% from the last one served in the window. Checks:

1. statistics calibrated on earlier issues: change between the two latest reference days; change of already
   published values (median over regions). Detection: the first faulty issue exceeds every earlier one and the
   corrected values of the same cells do not (at least 10 earlier issues, else rank only);
2. constraints needing no history: a cumulative count or rate never decreases with the reference day; a rate per
   100,000 never exceeds 100,000; the national rate lies between the smallest and largest state rate of the same day
   and issue;
3. constraint using the previous issue: the ratio of rate to count of one region does not change by more than 0.1%.

For each: whether it fires on the faulty issues, on corrected values of the same cells and on other issues. A
constraint that also fires on corrected or unaffected data detects nothing.
