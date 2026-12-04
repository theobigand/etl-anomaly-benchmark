# Utilization ledger (issue #133)

Status: generated evidence, no detector run, no fault injected, no held-out outcome read. The
experiment freeze stays active. Source: `research/utilization_ledger.py`; output:
`verification/evidence/dataset_registry_v2/utilization_ledger.json` (one record per provenance
group, deterministic: two runs are byte-identical).

```
cd research && python utilization_ledger.py --output ../verification/evidence/dataset_registry_v2/utilization_ledger.json
```

The ledger needs the locally built views (`data/experimental/`, untracked); it is regenerated from
the registry evidence plus those views. `--no-dry-run` produces the metadata-only version.
Optional `--executions` and `--exclusions` files (group to record) are the only way a group can
reach the executed, evaluated, included or excluded stages; none exists.

## Stages and evidence levels

Seven stages per group, each `yes` or `no` with a reason when negative: acquired, structurally
compatible, executable, executed, evaluated, included, excluded. A later stage is refused without
the earlier one it needs.

| Level | Meaning | Scope |
|---|---|---|
| `metadata_only` | registry facts say the group fits a protocol | group |
| `adapter_dry_run` | the registered batch adapter loaded the group, rebuilt the audited batches and planned the evaluation, with no detector fitted or scored | group |
| `synthetic_end_to_end` | a detector ran on a synthetic fixture | path only (never a group) |
| `scientific_execution` | a registry-driven run produced a result for the group | group |

Executable means the adapter dry run succeeded on an approved (registered) path. Ingestion, loading
and metadata validation are never counted as evaluation.

## Counts (235 groups, 246 category participations, 231 linked clusters)

| Stage | Groups | Clusters |
|---|---:|---:|
| Acquired | 235 | 231 |
| Structurally compatible (metadata only) | 235 | 231 |
| Executable (adapter dry run succeeded) | 47 | 46 |
| Executed, evaluated, included, excluded | 0 | 0 |

Evidence level reached: 47 groups `adapter_dry_run`, 188 `metadata_only`. All 47 audited batch-eligible
groups passed the dry run; none failed.

| Category | Groups | Clusters | Executable | Executable clusters | Previous exposure | Natural labels |
|---|---:|---:|---:|---:|---:|---:|
| C1 | 52 | 52 | 1 | 1 | 0 | 0 |
| C2a | 30 | 30 | 6 | 6 | 0 | 0 |
| C2b | 30 | 30 | 8 | 8 | 0 | 0 |
| C3 | 40 | 39 | 21 | 20 | 5 | 3 |
| C4 | 28 | 27 | 5 | 5 | 0 | 7 |
| C5 | 36 | 36 | 6 | 6 | 0 | 1 |
| C6 | 30 | 28 | 0 | 0 | 0 | 7 |

By protocol (groups, executable): P-TAB 115, 17; P-TS 40, 21; P-REL 36, 6; P-NEST 30, 0; P-SEQ 25, 3.
The protocol belongs to the participation (a group and a category): nine groups sit in two or three
categories under different protocols, so a group is counted under each of its protocols and
protocol rows are not additive. Category rows overlap too (246 participations over 235 groups). The 5 previously
exposed groups are the plumbing-pilot sources of the acquisition report (Update 32); exposure is
recorded, not counted as utilization.

## Execution paths

- `temporal_batch` (registered): adapter `registry_units.load_group` + `pipeline_batch.make_batches`
  + `plan_group`. Synthetic end-to-end evidence: `research/tests/test_pipeline_batch.py::test_a_source_run_finds_gross_faults_misses_silent_ones_and_the_random_floor_is_near_chance`.
  It is the only registered batch path (47 groups / 46 clusters pass its dry run); no explicit scientific approval record exists for any group.
- `unit_level` (`P-TAB`, `P-TS`, `P-SEQ`, `P-REL`, `P-NEST`; status `pending_unit_approval`):
  read-only structural dry-run adapters (`research/unit_dry_run.py`) pass on **245 of 246 participations**
  (**235 of 235 provenance groups** pass at least one protocol), and the complete protocol-native
  partitioning, featurization, rule/learned execution, and fail-closed authorization engine is implemented
  and tested on synthetic fixtures in `research/protocol_engine.py`
  (`research/tests/test_protocol_engine.py::test_evaluate_synthetic_runs_learned_detector_end_to_end`).
  Groups remain `scientifically_approved: no` on `unit_level` until S03 unit approval (#154 / D-13) and
  owner lift of the scientific freeze.

## Twelve-state readiness taxonomy (2026-11-30 reconciliation, #258)

To separate engineering readiness from scientific authorization without collapsing them into one count,
`utilization_ledger.json` now records a 12-state `readiness_taxonomy` alongside the canonical 7 stages:

| Readiness state | Provenance groups | Provenance clusters | Meaning |
|---|---:|---:|---|
| `acquired` | 235 | 231 | Pinned in `experimental_views.json` with verified SHA-256 digests |
| `structurally_compatible` | 235 | 231 | Satisfies protocol structural requirements in registry metadata |
| `technically_assessed` | 235 | 231 | Assessed by read-only structural dry run on real local views (`246/246` participations) |
| `adapter_ready` | 235 | 231 | Passed structural dry run on at least one protocol (`245/246` participations; `openalex` passes `C5/P-REL`, fails `C6/P-NEST`) |
| `runner_ready` | 235 | 231 | Protocol-native execution runner implemented (`protocol_engine.py` + `pipeline_batch.py`) |
| `technically_executable` | 235 | 231 | Both `adapter_ready` and `runner_ready` |
| `scientifically_approved` | 0 | 0 | Requires an explicit, applicable approval record (none recorded); technical executability never implies it (#270) |
| `scientifically_authorized` | 0 | 0 | Active scientific freeze remains in effect |
| `executed` / `evaluated` / `included` / `excluded` | 0 | 0 | Zero benchmark detector runs performed on acquired views |

See [`verification/corpus_technical_audit.md`](corpus_technical_audit.md) (`research/corpus_utilization.py`) for the
full 235-group technical register and the 5-cohort corpus-wide scientific allocation strategy.

## Governance work before every suitable group can contribute

Counted over the 188 groups not yet on an approved path (a group can need several items):

| Work | Groups |
|---|---:|
| Approve S03 unit amendment for P-TAB (runner implemented in `protocol_engine`; #154 / D-13) | 98 |
| Approve S03 unit amendment for P-NEST (runner implemented in `protocol_engine`; #154 / D-13) | 30 |
| Approve S03 unit amendment for P-REL (runner implemented in `protocol_engine`; #154 / D-13) | 30 |
| Approve S03 unit amendment for P-SEQ (runner implemented in `protocol_engine`; #154 / D-13) | 22 |
| Approve S03 unit amendment for P-TS (runner implemented in `protocol_engine`; #154 / D-13) | 19 |
| Approve and implement the `document_batch` unit (no approved definition) | 30 |
| Approve and implement the `relational_load` unit (no approved definition) | 30 |
| Approve and implement the `event_window` unit (no approved definition) | 22 |
| Timestamped numeric table for the `temporal_batch` unit (reasons per group in the ledger) | 188 |

The technical adapters and runners are now implemented across all five unit-level protocols (`P-TAB`, `P-TS`,
`P-SEQ`, `P-REL`, `P-NEST`). The remaining blocker for all 188 groups is governance approval (S03 unit
amendments in #154, independent methodological review in #153, and lifting of the scientific freeze).

## Verification

Tests: `research/tests/test_utilization_ledger.py` (stage logic, one failure path per stage,
dry-run success and failure, exact entry records, determinism, no detector or fault call). Focused
mutation of the new L2 module (policy: 90 percent): 729 of 742 killed (98.3 percent). The 13
survivors are equivalent or environment-only: message-only arguments (`load_group` group name in an
error message, the reason of a `yes` stage, the parser description), `defaultdict(None)` where no
missing key is read, and six file-name case mutants that survive only on a case-insensitive
volume (macOS) and die on the Linux runner. The run is development feedback, not release evidence.

Not checked: the real-data adapter dry run of unit-level protocols (no adapter exists), relational
key verification of the 33 P-REL groups, and any held-out outcome (frozen).

## Issue #140 readiness reconciliation (2026-11-30)

To support owner decisions (`docs/roadmap/OWNER_DECISIONS.md`) and independent review (`verification/reviewer_package_153.md`) while keeping `#140` open under the scientific freeze:

* **Canonical 7-stage funnel (groups / linked clusters):** `acquired 235 / 231` -> `structurally_compatible 235 / 231` -> `executable (registered temporal_batch dry run) 47 / 46` -> `executed 0 / 0` -> `evaluated 0 / 0` -> `included 0 / 0` -> `excluded 0 / 0`.
* **12-state engineering vs. scientific separation (#258):** `235 / 235` provenance groups (`245 / 246` participations) pass read-only structural dry runs and have implemented protocol-native technical runners (`protocol_engine.py`), so `technically_executable = 235 / 231`, while `scientifically_approved = 0 / 0` and `scientifically_authorized = 0 / 0`.
* **Relational verification:** `37 / 37` relational views verify (`status: "ok"`) across `relational_keys.json` and `wave1_relational_relations.json`.
* **Detector-unit readiness vs. scientific approval:** 85 of 88 detector-unit cells have a technical path (synthetic fixtures only), 3 of 88 (`great_expectations` on `P-SEQ`, `P-REL`, `P-NEST`) are justified `scientifically_inappropriate`, and 0 of 88 are scientifically approved (`verification/detector_applicability.md`).
* **Historical exposure cross-link:** 57 of 231 provenance clusters are outcome-exposed in earlier studies (5 plumbing groups + 52 groups in `exposure_inventory.json`). No real-data benchmark execution occurs until `#153`, `#154`, and owner lift (`D-17`) are recorded.
