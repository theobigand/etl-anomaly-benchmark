# Known entities, unseen entities and what corrected fitting values add (#521)

Registered before any area below was computed. The owner approved the design on 2026-12-28. **Retrospective and
exploratory; same incidents, model and encoder as [the ablations](CONDITIONAL_ABLATION_PROTOCOL_2026-12-28.md).**

## A. Known and unseen entities, separated in time

Incidents whose key holds a date or year (all but the linkage one). The cut is the year of the median faulty record:
evaluation records are from that year on, fitting records from before it, so nothing later than the evaluated period
and no corrected value is used in fitting. Entities (the key without dates) are split in two by seed. Evaluation: up to
10,000 records of the first half whose entity has a record before the cut. Fitting, at one common size N (at most
10,000):

* **known:** earlier records of the first half (the evaluated entities);
* **unseen:** earlier records of the second half;

each **as found** (deployable) and **correct records only** (needs labels; diagnostic). Five seeds.

**Reading:** history of the same entity helps on an incident when known exceeds unseen by 0.1 or more, as found.

The earlier records are those of the same published release, not an archive of what was visible at the time.

## B. Correct records against corrected values

Metering column map and swapped balances, with cash-flow metadata as the contrast. Evaluation records as in the
ablations (first half of the entities); fitting records from the second half, one common size N:

* **correct:** records that carried no fault;
* **corrected:** a draw of all records as they are, each faulty one replaced by its corrected values (the kind of
  record the fault affected is present, correctly).

Same evaluation records, size and encoder in both.

**Readings:** if corrected is within 0.05 of correct, the earlier gap (0.72 against 0.39, 0.76 against 0.36) came from
the design of the comparison (evaluation records, size, folds), not from corrected values. If corrected is lower by 0.1
or more, the presence of the affected kind of record, correctly valued, lowers the area; report then, per input column,
the share of missing and of zero values among evaluation records with and without a fault. Otherwise undecided.

No corrected value of an evaluation record is ever fitted on.
