# Would comparing releases have shown the PUDL faults? (#521, 2026-12-27)

Protocol `docs/roadmap/PUDL_RELEASE_DIFF_PROTOCOL_2026-12-27.md`, registered before any earlier release was
opened. Retrospective, exploratory. Output: `verification/evidence/pudl_release_diff_2026-12-27/report.json`. One
code error (a read-only array) stopped the first run before any figure; it was fixed and the run repeated.

| Incident | Faulty rows changed since the previous release | Correct rows changed | Reading |
|---|---:|---:|---|
| allocation to retired generators | 0.04% | under 0.001% | inherited |
| cash-flow row metadata | 0% | 0% | inherited |
| metering column map | 0% | 0% | inherited |
| owner replaced by operator | 0.3% | 0.05% | inherited |
| swapped balances | 0% | 0% | inherited |
| record linkage nulled identifiers | 33% | 0.08% | mixed |

**Five of the six faults were already published in the previous release**, so comparing the two could not have
shown them. Only one was partly new. For these long-standing faults, a change monitor has nothing to see, and
with the detector results this leaves them to a check against the source or to a rule about what the data must
satisfy. Neither was tested.

Limits: one release step back per incident (the fault's first release was not searched for), one producer.
