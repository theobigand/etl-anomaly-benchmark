# Processing corrections at the Office for National Statistics (#521, 2026-12-29)

Protocol `docs/roadmap/ONS_INCIDENTS_PROTOCOL_2026-12-29.md`: rules committed before any data file, the list of
eligible notices committed after reading the notices and before any data file. Tool `tools/ons_incident_study.py`;
output `verification/evidence/ons_incidents_2026-12-29/report.json`; files in the local store. Retrospective.

## Eligibility

39 superseded files judged eligible; 37 hold a difference above 0.1% (the other two are not shown to hold their
fault). 51,668 primary cells, the largest incident 29%. Counting four "series not updated" notices once: 34. **The
unchanged panel rule is met with room**, at a producer that states its own processing as the cause and keeps every
superseded file. A primary cell is one that differs between the two files; it was not verified otherwise. No
detector family was compared.

## Registered checks

| Check | Incidents it could be read on | Incidents with more wrong cells flagged than the same cells when right | Wrong cells flagged | Same cells when right |
|---|---:|---:|---|---:|
| previous release | 32 | 6 | 2,046 of 43,454 | 16,301 |
| jump | 20 | 6 | 164 of 8,556 | 229 |
| annual against quarters | 19 | 4 | 525 of 7,086 | 85 |

A check "could be read on" an incident when at least one wrong cell had what it needs. None of the three is a useful
general detector here; the point is which faults each can see and why.

## Readings made after the results (not registered)

- **The fault was already in the release before.** 38,448 of 43,783 wrong cells present in the previous release
  repeat it exactly; in 22 incidents most do. These are long-standing errors, stale values and series not updated.
  Comparison with that release is silent on them, and it flags the corrected values instead, which is why it flagged
  more cells when right.
- **What the annual-against-quarters relation could see follows from where the fault fell.** Cut at 0.1%, per series
  and year:

| Cells changed by the correction | Incidents | Years flagged |
|---|---:|---|
| the annual value only | 3 | 491 of 491 |
| quarters only | 10 | 1 of 1,698 |
| annual and quarters | 13 | 19 of 4,590 |

  Where quarters alone were wrong, the faulty quarters inspected still added exactly to the annual figure: the error
  moved amounts between quarters. Where both were wrong they moved together. In both cases the relation the check
  reads is preserved, so no cut-off on it could tell the two states apart; this is the invariance argument met in a
  producer's own faults. It does not say other checks would fail.

## Defects and limits

- The first run of the tool compared sum series with the mean of their quarters. Unchanged years were flagged at 77%,
  which showed it; the code was corrected to the registered rule, the test strengthened, and the run repeated.
- One producer. Notices were judged eligible by reading them; another reader could class a few differently.
- Where a notice names no series, every series that differs in the named years is in scope.
- Some corrections were published with a changed reference period or weights, so comparisons across releases also
  move for reasons other than the fault.
- No outside reference exists for these compilations.
