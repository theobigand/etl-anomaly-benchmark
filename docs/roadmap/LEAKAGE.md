# Leakage prevention for operational evaluation (#177)

`research/leakage.py` splits operational telemetry by **unit**, never by log line. A unit is an injected incident (a
manifest record, with all its runs) or a background run that no incident touches, so every event of one incident lands on
one side.

| Split | Train | Test | Dropped |
|---|---|---|---|
| `chronological(units, cut, embargo)` | units that ended at or before `cut` | units that start after `cut + embargo` | straddling and embargoed units, named |
| `scenario_held_out(units, kinds)` | units of the other fault kinds | units of the held-out kinds | none |

`audit(split, units)` returns every finding and an empty list means clean: a unit or a run on both sides, an empty side, a
unit in neither side and not reported dropped, a test unit that does not start after every training unit ended
(chronological), a held-out kind that also appears in training, and a test unit of another kind (held-out).

`event_split` is the forbidden random split of events, kept only so the tests can show the audit catches it: it puts the
runs of one incident on both sides. Point-in-time features are checked separately by `OPERATIONAL_FEATURES.md`.

The leakage audit must pass before an operational detector is evaluated (`AIOPS_PROTOCOL.md`). Operational telemetry only;
no benchmark data is read.
