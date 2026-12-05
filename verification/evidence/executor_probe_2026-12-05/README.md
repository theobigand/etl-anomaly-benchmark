# Executor probe of the 24 pending groups (2026-12-05)

Purpose: replace the `pending_executor_probe` disposition of 24 provenance groups by an evidence-based one, without relaxing the
eligibility rule (loads through the executor, at least 1,000 test units and k of at least 10).

## Procedure

Load-only: `unit_executor.load_real` resolves the registered view, verifies its digests and shapes it for the protocol; the unit
total and the registered partition plan (`protocol_engine.plan_partitions`) give the test units. No detector was scored, no fault
was injected, no label or outcome was read, no panel or exposure ledger was changed. Script (kept in the durable store, not in the
repository): `scientific-artifacts/probe-pending-groups.py`, sha256 `6c012e6036b4511dd0091fb8378dfcb193be235d35b4724ccb84237f80f4a515`.
Environment: pinned conda env `etl-benchmark`, views built locally at their registered digests.

## Result

All 24 participations load (23 P-TAB, `elder_home` P-TS) with 1,024 to 26,999 test units; none fails the floor (`uci:572`, the
smallest, has 1,024 test units and k = 10). Per-group rows: `probe.json` (same row format as the pilot eligibility file).

`corpus_disposition_2026-12-05.json` is the output of the committed builder `research/corpus_disposition.py` with the pilot
eligibility rows plus these rows; the same builder with the pilot rows alone reproduces the committed 2026-12-04 file exactly
(checked). The only change is 24 groups from `pending_executor_probe` to `pending_selection`; all other counts are unchanged
(descriptive profile only 84, excluded with evidence 17, E1 34, pilot 24, planned structural 24, prior evidence exposed 5,
reserved holdout 23).

## What this does and does not establish

Technical eligibility only. The 24 groups are unexposed and not part of any registered study, reserved list or panel. Nothing
here selects, reserves or evaluates them; how they are used (reserve, evaluate exploratorily, or hold) needs its own
outcome-blind registration. Each is a distinct provenance group; independence of the generating system is as recorded in the
registry, not re-established by loading.
