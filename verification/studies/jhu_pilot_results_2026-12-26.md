# Redesigned Johns Hopkins pilot: no-go (issue #521, 2026-12-26)

Protocol `docs/roadmap/JHU_PILOT_PROTOCOL_2026-12-26.md` (committed at `4d03d94e`, before the count).
Retrospective and exploratory. Output: `verification/evidence/jhu_pilot_2026-12-26/eligibility.json`.

| Stop rule | Required | Found |
|---|---|---|
| Incidents with a primary mark | at least 5 | 13 |
| Primary cells visible as first published | at least 30 | 118 |
| Share of the largest incident | at most 60% | 71% (one duplicate removal, Arizona and New Mexico, 84 cells) |

**Outcome: no-go.** No detector was run and no detection result exists for this source. The threshold
is not changed after the count, and the dominant incident is not subsampled.

**External dependency.** A second producer that keeps both the published and the corrected state and
states processing faults, or further dated incidents from a live pipeline. Contacting a producer needs
the owner's authorisation.

**Reopen when** such a source or a written data offer exists. The sources already read are not searched
again.
