# Consolidation of corpus governance: #140, #266, #269 (2026-12-11)

Evidence class: criterion-by-criterion reading of the three issue bodies and of `docs/maintenance/traceability/issue_plan_new.json` (#303). No criterion is dropped and no issue is closed: every unchecked criterion below is unmet.

## Single source of truth

| Concern | Authoritative source | Producer |
|---|---|---|
| Dataset acquisition, licence, version, provenance and independence | `verification/evidence/dataset_registry_v2/*.json` (six registries) | `research/dataset_registry.py`, `research/experimental_views.py` |
| Eligibility and reservation | `verification/evidence/dataset_registry_v2/batch_eligibility.json`, reserve lists in the study folders | `research/registry_units.py`, study registrations |
| Exclusions and disposition per group (235) | `verification/evidence/coverage/corpus_disposition_2026-12-06.json` | `research/corpus_disposition.py` |
| Evaluation coverage per group and cluster | `verification/evidence/coverage/group_coverage_matrix_2026-12-06.json` | regenerated from the disposition file |
| Scientific execution | per-study `exposure_ledger.json` and the durable store `scientific-artifacts/` | `research/unit_executor.py` |
| Scientific approval | the utilization ledger (`evaluated` there means a recorded approval), separate from exploratory coverage | owner or delegated-review record |

The issue that tracks all of this is **#266** (the owner requirement is the strictest). #140 and #269 stay open as sub-trackers with the criteria listed below; #303 (catalog of every dataset and view) is the engineering issue that makes the sources above regenerable. Counts of independent sources, clusters and executions are kept distinct everywhere: 235 groups, 231 clusters, 246 participations, as in the disposition file.

## Criterion map

| Issue | Criterion | Maps to | State |
|---|---|---|---|
| #140 | Every group is evaluated or excluded with a source-specific justification | #266 criterion "ledger shows 235/235" | open: 185 of 235 groups run in an exploratory study; 32 reserve groups unevaluated (23 unexposed holdout, 9 outcome-exposed), 9 profile-only and 9 excluded have dispositions but no evaluation pathway beyond description |
| #140 | Counts of sources, clusters and executions are distinct | disposition file schema | met by the disposition and coverage files; keep as a regression check in #303 |
| #266 | Pilot, confirmatory, exploratory, descriptive and sensitivity runs as authorized | #268 (pilot), study issues, confirmatory | open: confirmatory locked (22 usable clusters, 416 required) |
| #266 | Ledger shows executed and evaluated 235/235 | #140, #269 | open |
| #269 | Per-protocol execution batches | #266 first criterion | open |
| #269 | OpenAlex nested registration | D-13 amendment, owner gate | open, awaits authorization |
| #269 | Ledger rows to executed/evaluated | #266 second criterion | open |
| #269 | Ungrouped-record dispositions; group-level coverage matrix | disposition and coverage files | met (checked in #269); remediation of the 28 pending ungrouped records still open |
| #303 | Every acquired dataset and registered view has a disposition; licences and versions recorded; catalog regenerates | all three | open: not yet built as one regenerating catalog |

## Rules from now on

1. New dispositions are written only to the disposition file and regenerate the coverage matrix; issue bodies and papers cite those files, never a hand-copied count.
2. The exploratory coverage (what ran) and the scientific approval (what a recorded review accepted) are different columns; a group may be covered and not approved.
3. A group becomes "evaluated" for #140 only through an authorized pathway of its cohort; description of a below-floor or excluded group is a disposition, not an evaluation, and is reported as such.
4. None of #140, #266 or #269 is closed until its unchecked criteria above are met.
