# How do real revisions spread over loads? (#521)

Registered before the releases were compared for this purpose. The owner approved the design on 2026-12-27.
**Descriptive, retrospective.** Seen before: earlier studies compared some pairs of releases of these tables to
find named faults; no count per load was made.

**Question.** The [pipeline-stage study](STAGED_RECONCILIATION_PROTOCOL_2026-12-27.md) assumed that the records on
which a reference disagrees are a share of each load drawn independently between half and one and a half times a
mean. Do the revisions of a real source look like that?

**Data.** PUDL `core_eia923__monthly_generation_fuel` and `core_eia923__monthly_boiler_fuel` in the releases
v2025.2.0, v2025.5.0, v2025.8.0, v2025.11.0, v2026.2.0, v2026.5.0, v2026.8.0, v2026.11.0 and v2026.12.0, compared
pair by pair in that order. A load is one report month. Records are matched on the primary key of the later
release's data package.

**Measure.** For each load present in both releases of a pair: the share of the earlier release's records whose
measured (floating-point) values differ or that are gone, over its record count. Records added are counted apart.
Releases mix source revisions with fixes and reprocessing by PUDL; they are not separated, so the figure is every
change a consumer of the earlier release would meet.

**Reported.** Over all loads and pairs: the share of loads with no change; the median and largest share among the
changed ones; the share of all changed records that falls in the most changed tenth of loads; and how many of the
eight pairs hold 90% of the changes. Under the assumption of the pipeline study no load is unchanged and the most
changed tenth holds under a fifth of the changes.
