# Confirmatory package: draft freeze record and authorization template (2026-12-20)

Status: draft, not in force. The owner approved the preparation of this package on 2026-12-18 (standing delegation); the freeze itself, the
lift and the authorization are separate steps that this note does not take. The reserve stays sealed and no confirmatory study is run.

## What exists

- `tools/confirmatory_freeze_draft.py` turns the unfrozen candidate list into a draft freeze record
  (`confirmatory_freeze_draft_2026-12-20.json`): digest of the list, per-record view digests, cluster counts under both readings of independence,
  the margin over each registered requirement, the status of each amendment condition, and an authorization template whose fields are the
  ones `research/unit_executor.py` binds (study, purpose, protocol, unit, groups, detectors, configuration digest).
- The status field is `draft_unsigned_not_in_force`; no table, label or score is read.

## Counts in the draft (candidate list of 177 records)

| Requirement (design effect 1.3) | Needed | Cautious reading (145) | Best-case reading (176) |
|---|---|---|---|
| Single narrowed contrast, effect 0.10 | 107 | +38 | +69 |
| Family of three, effect 0.10 (142 withdrawn; 286 raw is the upper joint requirement at the measured neural variability, reference only) | 286 | -141 | -110 |
| Single narrowed contrast, effect 0.05 | 416 | -271 | -240 |

At the registered 0.05 the corpus is short on both readings; at 0.10 it fits, with a thin margin for the family of three on the cautious reading. The
content-based duplication audit (`verification/evidence/duplication_audit_2026-12-19/`) found no double counting among listed records.

## Steps that remain, in order, and who takes them

1. Read the origin and upstream licence terms of the listed tables, or record their absence (condition 2 of the effect amendment).
2. Write the freeze record from this draft (date, digests, signature of the approval) before any reserve cluster is opened; amendments afterwards carry
   their date, reason and the statement that no reserve outcome had been seen.
3. Register the 0.10 amendment as in force only after step 2, stating that it is a power-driven concession and that 0.05 stays exploratory.
4. Lift the freeze for the confirmatory purpose and write the authorization record binding study, groups, detectors and configuration digest. Not done.

## Content that has been read about the candidate tables (for the freeze review)

The protocol draft (section 6) says no reserve cluster is read, profiled or loaded by outcome before the freeze lift. Three outcome-blind readings of candidate tables exist and are disclosed here
so that the freeze record can accept or reject them: (1) structure loading through the executor's table loader (row and column counts, digests; `tools/registry_loadability.py`); (2) the content audit
(`tools/duplication_audit.py`), which hashes the distinct values of each column of a candidate table into a sketch and compares them with other tables, never reading a label or a score; (3) cleaning
(`tools/openml_views.py`), which drops constant, mostly missing and identifier-like columns. None reads a target, a label, a score or a detector result, and none gives a performance outcome, so no outcome
exposure follows; they are content readings, though, and the freeze record should state that it accepts them.

## Design assessment (2026-12-20)

`CONFIRMATORY_DESIGN_ASSESSMENT_2026-12-20.md` applies the registered design rule to the neural exploratory study (variability ratio 1.62, upper limit 2.57, above 1.5): contrast a alone is the planning basis and the family requirement in the draft record is the joint requirement at that ratio. Nothing in it opens, freezes or authorizes a confirmatory study.

## Family requirement withdrawn (2026-12-20)

The 142 clusters used above for the family of three applied the recall-based planning values of contrast a to all three contrasts. They are withdrawn until an effect and a standard deviation are registered for the two neural
contrasts; coherent-scenario requirements and the unresolved choice of design are in `CONFIRMATORY_FAMILY_SIZING_2026-12-20.md`.

## Count sensitivity to the post-hoc choices (2026-12-20)

The cautious cluster count of the extended list (225) is 189 under the original duplication rule and ranges from 109 to 225 over a grid of 36 rules (`DUPLICATION_RULE_SENSITIVITY_2026-12-20.md`); counting every shared
uploader, community or creator name of the Zenodo records as a link gives 152 (`ZENODO_LINKAGE_2026-12-20.md`). The single-contrast requirement is 107 raw clusters, so the single contrast is covered under every
reading; the family is not covered under the conservative readings. The freeze record should state which reading it adopts and carry the others as sensitivity.

## Review caveats (model-assisted methodological review, 2026-12-20)

- The cautious margin for the family of three was 3 clusters on the first list (118 on the extended one); the duplication rule was changed twice after its first run, and counts under the original rule are not given.
- Clusters are treated as independent for planning; the design effect 1.3 is not estimated for this list, and 121 of 177 earlier records are Zenodo records whose independence rests on stated authors.
- The family-of-three sizing uses the planning standard deviation 0.318 and effect 0.10, neither registered for the family; the contrasts are linearly dependent.

## Limits

The draft restates counts from the candidate list; it adds no evidence about independence or exposure. A cluster counted here may still be removed by step 1.
