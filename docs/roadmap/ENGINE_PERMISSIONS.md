# Experimental engine: what is permitted (#135 to #139, #154)

Read on 2026-11-26 from the issue texts of #135 to #139 and #154, the authorization gates of
the platform roadmap of that date ("The experiment freeze is active. Engineering work uses synthetic fixtures and metadata
only") and the registry evidence. This is an assessment of existing rules, not a new rule and not an authorization.

## Permission matrix

| # | Activity | Status | Source of the rule |
|---|---|---|---|
| 1 | Architecture design | Permitted | ROADMAP gates list only approval of unit definitions as gated, not design |
| 2 | Interface definition | Permitted | same |
| 3 | Runner implementation | Permitted when it needs no approved unit; the unit definition it implements stays provisional | #137 to #139: "provisional definitions documented before use" |
| 4 | Synthetic fixture creation | Permitted | #137: "synthetic fixtures for tests"; #135: "dry-run adapters on synthetic fixtures" |
| 5 | Unit tests on synthetic data | Permitted | same |
| 6 | Integration tests on synthetic data | Permitted | ROADMAP: "engineering work uses synthetic fixtures and metadata only" |
| 7 | Metadata validation | Permitted | #135: "and metadata only" |
| 8 | Structural compatibility validation | Permitted (it is the compatibility model, #134, closed) | #134 |
| 9 | Adapter dry runs | Permitted on synthetic fixtures and metadata; a dry run that loads a benchmark view is not stated by any issue and needs the owner's explicit wording | #135 scope; #137 and #138 ask for "dry-run on every C4 / C5 group" without saying whether the group's data may be read |
| 10 | Access to actual benchmark data | Not authorized by any issue for this work | ROADMAP gates |
| 11 | Detector fitting | Forbidden while the freeze is active | #135 non-goal: "no detector evaluation on benchmark data while the freeze is active" |
| 12 | Benchmark execution | Forbidden: owner authorization | ROADMAP gates |
| 13 | Pilot execution | Forbidden: owner authorization, separate from approving the design (#153) | ROADMAP gates; `verification/pilot_statistical_design.md` section 7 |
| 14 | Scientific evaluation | Forbidden | same |
| 15 | Inclusion in scientific conclusions | Forbidden before approval of the unit definition (S03 / #154) | #137 to #139 non-goals |

Row 9 was the one open interpretation. The owner resolved it on 2026-11-27: read-only structural dry runs on the real
views are authorized (schema, data types, required columns, structural compatibility, adapter and input/output
contracts, technical failure detection), with no access to ground truth for analysis, no detector fitting or
inference, no score, metric, threshold or selection by performance, and the freeze stays active. What was done under
that wording, and what it did not change, is in [UNIT_DRY_RUN.md](UNIT_DRY_RUN.md).

## What each issue still needs (reconciled 2026-11-30, #258)

| Issue | Unit | Registry state (2026-11-30) | Implemented | Approval boundary |
|---|---|---|---|---|
| #135 | typed-injection execution (`P-TAB`, `P-TS`) | 152/152 participations pass structural dry run | `unit_dry_run.py` + `protocol_engine.py` (`TypedTabFeaturizer`, `TabularConstraints`, chronological windows) | S03 approval (#154) and freeze lift before scientific runs |
| #136 | numeric and temporal batch coverage | 47 groups technically executable at `temporal_batch` (none scientifically approved) | `registry_units.py` + `pipeline_batch.py` + `utilization_ledger.py` | batch unit is registered; changing it needs S03 |
| #137 | event sequence and event window (`C4`, `P-SEQ`) | 28/28 participations pass structural dry run | `protocol_engine.py` + `sequence_constraints` on synthetic fixtures | S03 approval (#154) before scientific use |
| #138 | relational load (`C5`, `P-REL`) | 36/36 participations pass structural dry run; 37/37 views verified | `wave1_relational_relations.json`, `RelationalFeaturizer`, `fk_integrity` on synthetic fixtures | S03 approval (#154) before scientific use |
| #139 | document batch and nested path (`C6`, `P-NEST`) | 29/30 participations pass structural dry run (`openalex` passes `C5/P-REL`) | `protocol_engine.py` path-aware `nested_path` + `schema_path_rules` on synthetic fixtures | S03 approval (#154) before scientific use |
| #154 | unit amendments | all technical adapters and runners implemented | unit specs + `protocol_engine.py` + `corpus_technical_audit.md` | owner approval is recorded only by the owner |

## Why C6 has zero scientifically executable groups

C6 maps to `P-NEST`, whose two candidate units are `nested_path` (protocol-defined, technical runner implemented in
`research/protocol_engine.py`) and `document_batch` (provisional). Nested documents are never flattened into a flat
table (#139 non-goal). Twenty-nine of thirty C6 participations pass structural dry runs, so C6 is technically ready and
remains at zero scientifically approved groups strictly pending S03 unit approval (#154 / D-13) and freeze lift.

## What this changes in the ledger

Nothing. The utilization ledger counts a group as executed, evaluated, included or excluded only on genuine evidence;
dry runs on synthetic fixtures and metadata verdicts produce none, so those counts stay at zero.
