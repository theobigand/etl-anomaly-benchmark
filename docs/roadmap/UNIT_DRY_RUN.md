# Structural dry run of the unit-level protocols (#135, #137, #138, #139)

`research/unit_dry_run.py` checks, for every registry participation, that the view of a source has the structure the
experimental unit of its protocol needs, and records a source-specific reason when it does not. The result is
[`structural_dry_run.json`](../../verification/evidence/dataset_registry_v2/structural_dry_run.json). Regenerate it with
`python research/unit_dry_run.py --output verification/evidence/dataset_registry_v2/structural_dry_run.json` (about 10
seconds; the views are local and not tracked).

## What it is and is not

- It is a structural verdict: files match the digests of the view manifest, a table has the columns and the row floor
  the protocol needs, a log has an order and an event type, documents keep nested paths, a relational view declares
  foreign keys whose tables and columns exist.
- It is not an execution. It fits, scores, injects and selects nothing, computes no metric, and returns no cell value.
- It does not change the utilization ledger. A group is *scientifically executable* only when an approved execution path
  with a detector runner accepts it; while `research/protocol_engine.py` implements the technical unit-level runners
  across all five protocols (`P-TAB`, `P-TS`, `P-SEQ`, `P-REL`, `P-NEST`), the units other than the registered
  temporal batch stay provisional pending S03 owner approval (#152 to #154). Executed, evaluated, included and excluded
  remain zero.

## Access and exposure

The owner authorized read-only structural dry runs on real views on 2026-11-27 within the limits above. The run reads,
per view: the whole file once to compute its SHA-256 (compared with the manifest, never interpreted), the header and
at most 5000 leading rows of each CSV table to learn column kinds, and at most 5000 leading lines of the first
JSON-lines file to collect structural paths. Columns whose name belongs to the ground-truth vocabulary (the redaction
vocabulary of `obs_redaction`) are never read. The views carry no label columns in any case: ground truth of the
unit-level protocols is created by controlled injection, which has not been run.

Exposure in the registry (`linked_sets.json`, `exposed_groups`; pilot design section 6) means that a detector or an
injection touched the group. No detector or injection was involved, so no group changed exposure status, the five
exposed groups are unchanged, and no held-out outcome could be seen. The same record is stored in the output
(`access`).

## Results (2026-11-30, 246 participations of 235 groups)

| Category | Protocol | Participations | Structurally pass | Do not pass |
|---|---|---:|---:|---:|
| C1 | P-TAB | 52 | 52 | 0 |
| C2a | P-TAB | 30 | 30 | 0 |
| C2b | P-TAB | 30 | 30 | 0 |
| C3 | P-TS | 40 | 40 | 0 |
| C4 | P-SEQ | 28 | 28 | 0 |
| C5 | P-REL | 36 | 36 | 0 |
| C6 | P-NEST | 30 | 29 | 1 |

**Total: 245 of 246 participations pass (99.6%), and 235 of 235 provenance groups (100.0%) pass at least one protocol.**

A participation is a (group, category) pair; nine groups appear in several categories under different protocols, and
each is judged under its own. Passing is technical adapter readiness, not scientific approval or execution.

Ten of the eleven earlier (2026-11-27) dry-run blockers were resolved without modifying any frozen dataset digest:

- **C3 (3 groups resolved -> 40/40):** `adapt_ts` now supports numeric elapsed/epoch time axes with per-series
  monotonicity checks (`pnnl_epri_bess`, `telecom_operator_kpis`, `vif_aegis`).
- **C4 (2 groups resolved -> 28/28):** `adapt_seq` now supports per-case monotonic numeric sequence ordering and
  Unix-epoch timestamps (`fermi_blazar_flares`, `github_actions_workflows`).
- **C5 (5 groups resolved -> 36/36):** `research/relational_units.py` generated the additive foreign-key baseline
  (`verification/evidence/dataset_registry_v2/wave1_relational_relations.json`) covering the five wave-1 relational
  views (`georgia_procurement`, `openalex`, `paleobiology_database`, `stackexchange`, `zambia_procurement`), and
  `adapt_rel` indexes subfolder-qualified CSV stems (`site/Table`). All **37 of 37** relational views now verify
  (`status: "ok"`) in `relational_keys.json` without modifying `experimental_views.json`.
- **C6 (1 remaining participation -> 29/30):** `openalex` in `C6 / P-NEST` remains `no_table` because its frozen view
  contains relational CSV tables without a JSON-lines file; `openalex` passes structurally under `C5 / P-REL`.

## Why C6 had no scientifically executable group

C6 is not blocked by missing software or missing data. Its 29 passing C6 participations have verified nested JSON-lines
paths, and `research/protocol_engine.py` implements the path-aware `nested_path` technical runner and `schema_path_rules`
baseline on synthetic fixtures without flattening documents. Scientific executability remains at zero only because
`nested_path` / `document_batch` await S03 owner approval (#139, #154 / D-13) and lifting of the scientific freeze.

## Per issue

| Issue | Covered here | Still open |
|---|---|---|
| #135 | 152/152 P-TAB and P-TS participations pass structural dry run; `protocol_engine.py` implements typed tabular (`TypedTabFeaturizer` + `TabularConstraints`) and chronological time-window runners on synthetic fixtures | scientific execution waits for freeze lift and S03 unit approval |
| #137 | 28/28 C4 participations pass structural dry run; `protocol_engine.py` runs `event_sequence` with `sequence_constraints` on synthetic fixtures | S03 unit approval (#154) and post-freeze execution |
| #138 | 36/36 C5 participations pass structural dry run; 37/37 relational views verify in `relational_keys.json`; `protocol_engine.py` runs `RelationalFeaturizer` (quarantining `reference_present`) + `fk_integrity` on synthetic fixtures | S03 unit approval (#154) and T425 scientific execution (#131) |
| #139 | 29/30 C6 participations pass structural dry run; `protocol_engine.py` runs path-aware `nested_path` with `schema_path_rules` on synthetic fixtures | S03 unit approval (#154) and post-freeze execution |
| #258 | Resolves 10/11 dry-run blockers, implements `protocol_engine.py`, reconciles the 12-state readiness taxonomy, and publishes `corpus_technical_audit.md` for all 235 groups | closed upon integration of engineering infrastructure; scientific gates remain on #140, #153, #154 |
