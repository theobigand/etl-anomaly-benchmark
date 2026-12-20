# Registration: exploratory calibration of the relational load rule on real sources (2026-12-20)

Registered before the run. Tool: `tools/relational_real_study.py`. Purpose: `calibration` (a purpose of the scope registry, bound to the panel and exposure ledger in
`verification/evidence/relational-real-calibration-2026-12-20/`). The owner approved the study and its authorization record on 2026-12-20.

Question: on real relational sources with natural orphans, how does the false-alert rate of the label-free orphan-share rule depend on the calibration procedure and the number of loads, and what does it
cost in recall? The study is exploratory: it supports no detection claim, and its sources are three families only (one of them, the StackExchange sites, a single curator and schema).

Design (fixed here, not tuned afterwards):
- Panel: the 15 keys of the usable list of `verification/evidence/relational_orphan_inventory_2026-12-20/inventory.json` (at least 2,400 references, natural orphan share between 0.1 and 30 percent), taken as
  listed. Tables are read in file order, as text.
- Loads: consecutive child rows, 40 or 100 loads of `max(24, rows // loads)` rows; the first 40 percent are reference loads, the next 20 percent validation loads, the last 40 percent test loads.
- Faults: in 30 percent of the test loads, orphans are injected at severity level 1 and, in a separate pass, level 2 (`research/relational_faults.py`); natural orphans are never labelled faulty.
- Procedures, all at the 5 percent budget: registered (95th percentile of validation shares), pooled quantile (reference and validation), conformal (pooled), binomial bound.
- Seeds: 20 per key and load count (placement of faulty loads and injection draws; the clean data are fixed).
- Reported per key and procedure: mean and 90th percentile of the clean false-alert rate, the share of seeds above 0.10, recall at each level, and the mean natural orphan share of the reference, validation and
  test loads (a drift check). Nothing is excluded after the run; a key that cannot be run is reported as failed with the error.
- No threshold, load size or procedure is changed after seeing the results; any further variant is a new registration.

Amendment before any result was produced (2026-12-20): the first launch stopped on a test load in which no reference resolves, so no orphan can be injected into it (`ValueError` of the
injection operator). Faulty loads are drawn from the test loads with at least one resolvable reference; the number of other test loads is reported, and a key whose run raises is recorded as failed. No
result existed when this was written.

Out of scope: learned detectors, the 29 transit feeds (no natural orphans), the confirmatory study, the reserve.
