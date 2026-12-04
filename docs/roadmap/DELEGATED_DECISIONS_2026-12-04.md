# Delegated decisions D-01..D-17 and review record (2026-12-04)

## Provenance

On 2026-12-04 the project owner instructed: "Make the choices for D-01 through D-17 and the review yourself." The
choices below were made by the implementing agent under that delegation. They are not personal owner signatures. **No
independent human review occurred.** This record supersedes the response template in `OWNER_DECISIONS.md` section 5; the
original definitions in that file are preserved. Draft before review: `council/delegated_decisions_draft.md` (committed
before any sampling, seed included).

## Review procedure and governance amendment (#153)

The "independent human review" requirement appears only in repository documents (`OWNER_DECISIONS.md`,
`pilot_statistical_remediation.md`, issue #153). No institutional, ethics, contractual or submission source for it was
found in the repository. It is treated as an internal governance rule the owner may amend. Under the owner's delegation it
is amended, with the original wording kept in history, to: "an adversarial, documented, model-assisted methodological
review by at least two separate reviewers, with blocking findings resolved or explicitly adjudicated, is sufficient for
internal experimental readiness; it is not an independent human review and must be described as such." If a thesis
committee or institution requires a human statistician's review, that remains an external dependency and is not waived
here. Issue #153's acceptance item about independent review is therefore **superseded, not satisfied**.

Reviewers (independent initial reviews, same prompt `council/prompt.md`, no sight of each other's output):
codex-cli 0.173.0 (OpenAI family), Claude critical-reviewer agent. Gemini CLI (no authentication) and Antigravity
(quota exhausted) were unavailable. Raw reviews: `council/review_codex.md`, `council/review_claude.md`. Both returned
"reject starting the pilot in its present form"; the findings overlap, which is the consolidation basis. No cross-review
round was run (cost; two reviewers; findings converged).

## Adjudication of blocking findings

| # | Finding (reviewers) | Outcome | Resolution |
|---|---|---|---|
| 1 | Primary estimand unspecified; pooled rule vs ML across protocols incoherent (codex 1, claude B2) | fixed | `verification/pilot_protocol_v1.md`: primary narrowed to like-for-like P-TAB and P-TS, families and aggregation named, pooled all-protocol contrast registered as exploratory |
| 2 | Executor does not implement the amendment mix (15% budget, two faults, one operator per protocol, floors not enforced) (codex 2, claude B1) | partly fixed, rest disclosed | Real runs now enforce budget 1%, positives = max(20, k), floors (1,000 test units, k >= 10) in code; the one-operator-per-protocol limit is kept and the estimand is declared operator-limited, not the 28-cell mix |
| 3 | Ground truth sealing and real-view unit construction (codex 3-4, claude non-blocking) | partly fixed | Panel members were structurally load-checked (units, loadability) and 17 clusters excluded by structure before any detector ran; truth is a deterministic function of data, seed and config and detectors have no access path; per-group mapping heuristics (case/event columns, first FK, frequent nested path) remain run-time choices recorded in each run's metadata; row cap truncation is a disclosed limitation |
| 4 | Dependence ignored by the primary test (codex 5) | adjudicated | Student t stays primary per D-03; curator-block bootstrap, leave-one-curator-out and permutation are mandatory reported sensitivities; if curator-block and t disagree materially the confirmatory claim is downgraded; D-15 sizing is re-simulated before any freeze |
| 5 | Missing data and failure policy (codex 6) | fixed | protocol v1 section 2 and 6: inapplicable vs failed vs incomplete, family means over surviving members, attrition and bounds reported |
| 6 | Sizing infeasible under r >= 1.55 with 95 holdout clusters; 84 used r = 1.40 (codex 7, claude B3) | confirmed, not repaired | See "Reconciliation" below. D-04 forbids choosing a smaller ratio to fit; the limitation is recorded and D-15 applies after the pilot |
| 7 | Holdout protection depends on procedure only (claude B4) | fixed | Every lifted purpose needs a non-empty group allowlist in `scope_registry.json`; the pilot allowlist is the frozen panel; confirmatory is not scopable in code; tested |

Non-blocking items accepted as limitations: GTFS-FR curator concentration in the holdout (DE 1.3 has no empirical support;
curator-block inference is reported), row-cap truncation of large views, single C1 holdout cluster (no C1 claim), the
inaccurate earlier wording "seed recorded before any sampling" (see Seed), no cross-review round.

## Reconciliation of counts

- Cohorts of the corpus audit (24 pilot candidates, 95 holdout, 57 exposed, 50 below floor, 5 plumbing) are disjoint:
  235 groups and 231 clusters. They are not additive with the pilot panel redrawn here.
- Sample-size figures at sigma-hat 0.10, delta 0.05, alpha 0.05, power 0.80, k = 1: 64 / 78 / 93 independent clusters at
  r = 1.40 / 1.55 / 1.70; times DE 1.3 gives 84 / 102 / 121. "84 fits 95" used r = 1.40. With r >= 1.55 (D-04) and DE 1.3
  the requirement is 102. At DE 1.0 it is 78; at 1.6 and 2.0 it is 125 and 156.
- Executor-verified eligibility (structural load, >= 1,000 test units, unexposed): 103 clusters of the 120 registry
  floor-meeting unexposed clusters; 17 excluded by structure. After the 24-cluster pilot: 79 holdout clusters, of which
  56 have a P-TAB or P-TS participation (the primary contrast). The primary contrast therefore cannot reach 102 unless the
  pilot sigma-hat is about 0.074 or lower (the requirement scales with sigma squared: 0.10 x sqrt(56/102)); at 79 clusters the break-even sigma-hat for the
  pooled contrast is about 0.087 at r = 1.55, DE 1.3. Both are reported after the pilot, not assumed.

## Decisions

- D-01: balanced 24-cluster pilot, metadata-only. Frozen panel `verification/evidence/pilot_2026-12-04/unit_pilot_panel_frozen.json`
  (digest in the file, 24 clusters, 24 groups, 21 curators, at most 3 per curator and per schema family). The 24-cluster
  choice stands although the reviewers show that with the r = 1.55 floor it adds holdout cost without adding ratio
  precision (at 24 clusters the planning ratio is 1.40 to 1.50); it keeps the unexposed holdout at 79 rather than 87. Domain
  random effects are not claimed estimable.
- D-02: the 57 outcome-exposed groups (5 plumbing + 52) are excluded from pilot and confirmation; exposed clusters are
  eligible only for explicitly exploratory or calibration purposes under their own authorization.
- D-03: equal-weight cluster mean with Student t; mandatory sensitivities (cluster bootstrap, curator-block bootstrap,
  leave-one-curator-out, sign-flip permutation, outlier diagnostics).
- D-04: ratio = max(1.55, upper SD endpoint at n_eff = floor(n / 1.3)); DE scenarios 1.0, 1.3, 1.6, 2.0; r sensitivity
  1.4 and 1.7. Implemented in `research/pilot_analysis.py`.
- D-05: delta = 0.05 absolute recall at the 1 percent budget; alpha 0.05 two-sided; power 0.80. Rationale: at 1 percent
  review budget, five points is one additional injected defect in twenty caught for the same effort. A predeclared
  choice, not an established universal threshold; sensitivity at 0.03, 0.07, 0.10 is reported.
- D-06: k = 1 primary confirmatory contrast, narrowed per finding 1 to the P-TAB and P-TS rule family vs the classical
  ML family. The pooled five-protocol contrast is exploratory. Rationale for narrowing is recorded in protocol v1.
- D-07, D-08: adopted as drafted; the exposure ledger is the registry exposure inventory plus the run `ledger_event.json`
  files; pilot-exposed clusters leave the confirmatory holdout.
- D-09: Cincinnati calls and fire dispatch stay one cluster.
- D-10: batch pilot deferred; secondary, exploratory; separate authorization, P, M, seed and exposure policy needed.
- D-11: seed 207645263, committed in `council/delegated_decisions_draft.md` before the panel draw. Earlier planning draws
  used seed 20261121 and seeds 1 to 100 were profiled for stability on metadata (previous sessions); the panel used is
  the one frozen here. No seed was regenerated.
- D-12: floors adopted and now enforced by the executor. The structural registry floor was found weaker than the executor
  floor, so panel members were re-checked on executor-counted units (technical exclusions are listed in the panel file with
  reasons).
- D-13: five units approved, amendments in `verification/unit_amendments_2026-12-04.md`.
- D-14: conditional pilot authorization; conditions met when the scope registry lists the pilot purpose with the panel
  allowlist (this commit) and each run has a configuration-bound authorization file.
- D-15: after the pilot, `pilot_analysis.py sizing` then holdout verification; if the requirement exceeds the executor-verified
  contrast-specific holdout, report underpowered or run a recorded amended design; never reduce power, raise delta or drop
  unfavourable sources.
- D-16: as drafted.
- D-17: the project-wide freeze is replaced by `scope_registry.json`: purpose-scoped, allowlisted, fail-closed;
  confirmatory is not scopable until D-15 is satisfied and recorded.

## Not done

No independent human review; no institutional approval claimed; no confirmatory run. Not checked: source-level legal
eligibility for the 24 panel clusters beyond the registry licence classes; parent-table truncation effects on P-REL;
the 28-cell operator mix.
