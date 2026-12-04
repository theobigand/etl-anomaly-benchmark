# Follow-up review record (2026-12-04, outcome-blind)

Reviewers: codex-cli (`followup_codex.md`, verbatim) and a Claude critical-reviewer agent (summarised below). Gemini and Antigravity
unavailable. Two reviewers only: this is not a unanimous or human review. Neither read pilot outcomes. Prompt: `prompt_followup.md`.

Both verdicts: **pilot results may be interpreted only as exploratory design evidence** (feasibility, attrition, runtime, an imprecise
between-cluster SD), never as confirmation.

## Status of the original findings (reviewers' words condensed)

Resolved by amendment: codex 1 (Claude), codex 2, B1. Partially resolved: codex 3 to 7, B2, B4, (codex 1 per codex). Unresolved but
disclosed: B3 (sizing infeasible; the Claude reviewer finds it worse than stated: 15 panel clusters with P-TAB or P-TS, so
n_eff = 11 and a ratio near 1.75, and about 129 clusters needed at sigma-hat 0.10 against 56 available).

## New problems and adjudication

| Finding | Reviewer | Outcome |
|---|---|---|
| Analysis ignores the scheduled population; attrition and bounds missing | codex (blocking) | fixed: `attrition`, `bounds` and the schedule file (`verification/evidence/pilot_2026-12-04/schedule.json`); attempt statuses (incl. timeouts, which write no failure.json) are read from `attempts.jsonl` |
| Pairing assumed, not verified | codex (blocking) | fixed: a participation is invalid unless all runs share seed, k, positives and units scored, and no detector repeats |
| Runner default timeout 3600 vs registered 900 | codex (blocking) | fixed: default is 900; the live campaign was launched with `--timeout 900` (visible in the process arguments) |
| ML family membership shrinks with group size (timeouts) | Claude N1 (blocking) | mitigated before outcomes are read: fixed-membership sensitivity (ML members present in every primary participation); runtimes of all completed runs are checked against 900 s at completion; any timeout stays visible |
| Code version and analysis not frozen | Claude N2 (blocking) | checked: no change to executor, scoring, injection, rule or detector code since launch commit `d1841d0b` (git diff empty); the analysis commit is recorded in the audit before unblinding |
| `injection_effective` is an unregistered filter that can remove participations | Claude N3 | accepted and disclosed; failure reasons are counted in the audit |
| P-TS features pooled across series without per-series scaling | Claude N4 | accepted limitation; P-TS cells may reflect scale artefacts |
| Report called "primary" without evidence class | Claude N5 | fixed: `evidence_class = pilot_design_evidence_not_confirmatory` |
| Break-even sigma-hat of 0.053 wrong | Claude | fixed: 0.074 (scales as sigma squared) |
| Registry `panel_sha256`, exposure ledger and `ledger_event.json` are not read by code; `execute(freeze_active=False)` skips the scope check | codex, Claude B4 | open: must be closed before any confirmatory authorization; tracked for the confirmatory transition |
| D-05 delta sensitivity missing from sizing | Claude | open (delta 0.03, 0.07, 0.10 to add before D-15 is applied) |
| x10 single-column scaling favours per-column scorers, so D partly measures per-column vs multivariate scoring | Claude B2 | accepted and disclosed as an interpretation limit of the operator |

Disclosure: I had seen per-run recall values for the first runs (smoke runs and progress prints) before these fixes. They were not
analysed and no design choice depended on them; the timeout change was driven by wall-clock time.
