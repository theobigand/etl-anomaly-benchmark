# How real revisions spread over monthly loads (#521, 2026-12-27)

Protocol `docs/roadmap/OBSERVED_REVISIONS_PROTOCOL_2026-12-27.md`, committed before the count. Descriptive,
retrospective; one producer, two tables of US power-plant data, eight successive pairs of releases. A load is a
report month. Output: `verification/evidence/observed_revisions_2026-12-27/report.json`.

| | Generation and fuel | Boiler fuel |
|---|---:|---:|
| loads compared | 2,378 | 1,740 |
| registered: loads with no change | 82% | 81% |
| registered: median share of records changed, changed loads | 70% | 49% |
| registered: release pairs holding 90% of changes | 1 of 8 | 1 of 8 |
| post hoc, material: loads with no change | 93% | 93% |
| post hoc, material: median share, changed loads | 0.3% | 0.5% |
| post hoc, material: largest share in one load | 6% | 99% |
| post hoc, material: share of changes in the most changed tenth of loads | 100% | 100% |

**The registered count mostly measures storage rounding.** One pair (v2026.5.0 to v2026.8.0) changed the columns'
data types and moved almost every value by less than 0.1%. "Material" means a relative change above 0.1%, or a
value appearing or disappearing; this cut was chosen after seeing the registered figures.

**Reading.** On either count, revisions are not a small share spread over every load, which is what the
[pipeline-stage study](staged_reconciliation_results_2026-12-27.md) assumed. Most loads do not change and a few
change a great deal. Two consequences follow as conjectures, not tested here: an exact-match rule would alert on far
fewer unrevised loads than in that study, and the loads it does alert on would cluster after a reprocessing. A
storage change alone would make a strict comparison disagree on most records.

**Limits.** Releases mix source revisions, fixes and reprocessing by the pipeline, not separated. Releases are about
a quarter apart, not the delay at which a load is checked. Nothing says whether revisions coincide with faults.
