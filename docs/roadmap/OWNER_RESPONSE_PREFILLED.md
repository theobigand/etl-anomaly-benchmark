# Pre-filled owner response and reviewer briefing (#153, #154)

Status: 2026-12-02. Recommendations only. Nothing here is an approval, an authorization, a drawn seed or an
independent review, and the experiment freeze stays active. To use it, copy the block in section 2 into
`docs/roadmap/OWNER_DECISIONS.md` (or an issue comment), change anything you disagree with, and sign it with the date.
The reasons and evidence for each line are in [`OWNER_DECISIONS.md`](OWNER_DECISIONS.md) and
[`verification/reviewer_package_153.md`](../../verification/reviewer_package_153.md).

## 1. Order of use

1. Record the decisions that need no review (D-02, D-07, D-08, D-09, D-11 seed procedure).
2. Send section 3 to the independent reviewer; record the response against D-01, D-03 to D-06, D-12, D-13, D-16.
3. Record D-14 and D-17 only after both steps, then the pilot can run. D-10 and D-15 stay deferred.

| Decision | Recommended | Needs review first | Waits for pilot |
|---|---|---|---|
| D-01 pilot size | balanced 24 (Option A) | yes | no |
| D-02 exposure of plumbing groups | exclude the 5; also exclude the 52 other outcome-exposed groups from confirmation | no | no |
| D-03 primary analysis | cluster-mean Student t, Holm, curator-block sensitivity | yes | no |
| D-04 planning ratio | r = 1.55 provisional, 1.4 and 1.7 as sensitivity, assurance rule after the pilot | yes | sizing rule applied after |
| D-05 smallest effect | 0.05 recall points at 1 percent budget | yes | no |
| D-06 confirmatory family | k = 1 (rule-based vs classical ML); other contrasts exploratory | yes | selection among A/B needs pilot eligibility |
| D-07 cluster in both pilots | forbid | no | no |
| D-08 cross-study exposure | yes, at cluster level | no | no |
| D-09 Cincinnati sources | linked | no | no |
| D-10 batch pilot (T424) | defer | yes | yes |
| D-11 seed | owner draws one seed once, after D-01, D-02, D-07, D-08, D-12 are recorded | no | no |
| D-12 floors | retain 15 percent test share, 20 positives, k of at least 10; pilot clusters must meet them | yes | no |
| D-13 units | the five protocol-defined units, one dated amendment each | yes, per unit | no |
| D-14 authorize pilot | defer until the rows above and the review are recorded | n/a | n/a |
| D-15 confirmatory size | decide after the pilot | n/a | yes |
| D-16 reporting boundaries | pooled claims where powered; per-category exploratory; negative results reported; unit and batch results never pooled | yes | no |
| D-17 lift freeze | keep until D-01 to D-13, D-14 and the review are recorded; lift for the pilot only | n/a | no |

Material consequences: Option A leaves 95 floor-meeting holdout clusters against 84 required at k = 1, DE 1.3, so one
primary comparison is feasible and a three-contrast family is not. Choosing Option C instead (exclude only the 5 plumbing
groups, 119 holdout, k = 3) trades exposure hygiene for a larger family and needs a mandatory unexposed-only sensitivity
analysis. The seed is not drawn or suggested here.

Full-corpus use does not need an exception to these rules. The 57 exposed clusters, the 53 below-floor groups and the
5 calibration groups each get an evaluation pathway that is labelled exploratory, descriptive or sensitivity, never
confirmatory (see `verification/utilization_ledger.md`). The 235/235 evaluation target is reached only when those
pathways have run under their own authorization.

## 2. Response block

```
Recorded by the owner on <date>. Recommendations adopted unless a line says modify.
D-01: approve balanced 24
D-02: approve exclude five; 52 outcome-exposed groups: exclude from confirmation
D-03: approve t + curator-block sensitivity
D-04: approve 1.55 + assurance rule
D-05: approve 0.05
D-06: approve A (k=1) with the selection rule
D-07: approve forbid
D-08: approve yes
D-09: approve linked
D-10: defer
D-11: seed = <owner draws once after D-01, D-02, D-07, D-08, D-12>
D-12: approve
D-13: P-TAB row / P-TS time_window / P-SEQ event_sequence / P-REL relationship / P-NEST nested_path, each after its dated amendment
D-14: defer until the independent review is recorded
D-15: after pilot
D-16: approve
D-17: keep until D-14 is recorded
```

Lines that depend on the review (D-01, D-03 to D-06, D-12, D-13, D-16) are provisional until the reviewer responds.

## 3. Reviewer briefing and response template

Who: an independent statistician or methodologist who did not design the study. The repository does not recognize a
model-assisted assessment as this review. Time needed: the six questions below, roughly two hours with the package.

Read first: `verification/reviewer_package_153.md` sections 2 and 3, `verification/pilot_statistical_design.md`,
`verification/unit_amendment_proposals.md`, `verification/detector_applicability.md`.

Smallest set of open questions:

1. Is the provenance cluster the right inference unit, and is a cluster-level t-test with curator-block sensitivity
   defensible at 16 to 24 clusters?
2. Is excluding all 57 outcome-exposed clusters from confirmation proportionate, or only the 5 plumbing groups?
3. Balanced 16 or 24, given 103 or 95 holdout clusters against a requirement of at least 78 or 64?
4. Is one primary comparison plus conditional extensions enough to control the family without choosing contrasts after
   seeing rankings? Is the planning ratio 1.55 acceptable at 16 effective clusters?
5. Do the five proposed units preserve the structure the anomaly mechanisms act on, and are alert budgets (including the
   batch budget, 10.3 percent expected false alerts at 16 validation batches) and the rule baselines acceptable?
6. Is a deterministic constraint rule's perfect score on the faults it checks correctly treated as a harness ceiling?

Response template (record in #153; the reviewer's name and affiliation are theirs to provide):

```
Reviewer: <name, affiliation>   Date: <date>   Independence statement: <relationship to the study>
Q1..Q6: accept | accept with changes: ... | reject: ...
Required changes before the pilot: ...
Residual risks accepted: ...
```
