# Taxonomy v0.2 against incidents: coverage check (2026-12-11)

Part of F-02 (#310). Evidence classes are kept apart. Nothing here validates the taxonomy; it records what maps, what does not and how weak the evidence is.

## A. Synthetic operational incident catalogue (`research/incident_catalog.py`)

Seeded synthetic data, written for the platform, not observed in an industrial system. Its seven fault kinds are operational events, not data anomalies.

| Kind | Taxonomy leaf | Remark |
|---|---|---|
| failure | X3 job failure, retry or partial publication | exact |
| timeout | O1 resource or latency anomaly | exact |
| retry_storm | X3 (retry) with O1 | two leaves, one incident: the taxonomy has no leaf for a retry storm as such |
| delay | O1, T3 stale data (downstream effect) | the data effect is not in the catalogue |
| unavailability | X3, T4 gap or missing window (downstream effect) | same |
| resource_pressure | O1 | exact |
| dependency_failure | X3, S1 broken reference (only if the dependency is a data reference) | the catalogue models a failed upstream run, which X3 covers; S1 would need a data-level cause |

Result: 7 of 7 kinds map, but only to two operational leaves (O1, X3) and none of the data-level leaves. The catalogue therefore says nothing about the 16 data-level and 5 batch-level leaves. It tests the operational branch only, and only by construction of the same author; it cannot show that the taxonomy is complete.

## B. Public reports found by a web search (anecdotal, not verified)

Two searches (2026-12-11) for public data-pipeline postmortems returned mostly vendor and personal blog posts. The items below were identified from the search result text only; none was read in full and none can be cited as evidence of its details. They are listed as candidates for a proper reading.

| Report (as summarised by the search) | Candidate leaf | Confidence |
|---|---|---|
| A pipeline ran for 11 days without errors while audience counts were 40 percent wrong after a silent schema change (InMarket, as quoted by a news item) | S5 schema drop or drift, D5 silent value corruption | low: second-hand summary |
| A currency code changed from ISO format to a numeric enum and a revenue metric doubled (anonymised blog case) | D9 inconsistent representation, S5 | low: anonymised |
| A pipeline processed the same data 47 times over a weekend because retry logic fell back to previous data (The New Stack) | X1 duplicate rows through a stage, X3 | low: not read |
| A table loaded about 22 percent fewer rows for several days with no alert (vendor blog) | B1 partial load, D4 | low: vendor |
| A renamed source field kept loading records without complaint (anonymised blog case) | S5 | low: anonymised |

Result: 5 of 5 map to existing leaves (S5 three times, X1/X3, B1), none to a leaf that does not exist, which is weak evidence of coverage and no evidence of completeness. The search did not find a rigorous public postmortem corpus for ETL data faults; that absence is a limit of the search, not a finding about the field.

## C. Gaps and ambiguities

- Ambiguity: retry storm and silent schema change each need two leaves, so classification is not one-to-one; the mapping note's many-to-many rule already allows this.
- No operational incident in either set maps to the batch-level leaves B2 (distribution shift of a batch) or B3 (unit change of a batch) except by inference; the currency-code case is closest to D9.
- The data-level effects of operational incidents (delay produces stale data) are not modelled in the catalogue, so the link between the operational and data branches is untested.
- Ground-truth and exposure are untouched: this check used no dataset label and no evaluation result.

## D. What would make this a real validation

1. Read, in full, public postmortems from engineering teams that describe a data fault with a root cause, and extract the fault mechanism without looking at the taxonomy first; then map blind and record disagreements.
2. A second coder for the mapping (model-assisted is acceptable if stated, human if available).
3. A rule fixed in advance for what counts as a taxonomy gap (an incident with no leaf after both coders agree).
Until then the taxonomy stays a working hypothesis, consistent with the Catalog of Data Errors mapping and with these anecdotes, not validated.
