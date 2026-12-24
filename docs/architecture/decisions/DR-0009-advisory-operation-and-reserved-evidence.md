# DR-0009: advisory operation, reserved families and independent evidence

Date: 2026-12-24. Status: accepted, approved by the owner.

## Decision

1. The five reserved scenario families are kept for a later evaluation. They are not implemented, generated or run.
2. The primary limit stays 5 false alerts per 1,000 healthy runs, with at most 5 % of healthy runs flagged. The recall
   floor of 0.80 and the other qualification requirements are unchanged.
3. No formal AIOps campaign is authorized.
4. The system stays in advisory mode until qualification is demonstrated. No automatic remediation is developed or
   enabled (#362); collecting permitted diagnostics, showing evidence and recommending remain the whole scope.
5. Independent scenario development is wanted. No real incident dataset and no external operational data is authorized.
   Preparation is in [AIOPS_INDEPENDENT_EVIDENCE](../../roadmap/AIOPS_INDEPENDENT_EVIDENCE.md).
6. The detector and abstention work on #491 and #492 is one bounded round with a recorded plan
   ([AIOPS_RELIABILITY_PLAN](../../roadmap/AIOPS_RELIABILITY_PLAN.md)); no further improvement cycle follows from it.
7. Exact digests remain the integrity check of a model artifact. Reproduction on another machine is judged by numerical
   and decision equivalence (`research/model_lifecycle.py --compare`); no artifact is rounded to make digests match.
