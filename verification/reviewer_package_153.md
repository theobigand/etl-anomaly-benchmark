# Independent review package for the pilot statistical design (#153, #154)

Status: 2026-11-28, prepared for an independent statistical reviewer and for the owner. It is not a review, an approval or
an authorization, and no reviewer is named: none has been recorded, and the model-assisted methodological assessment of
2026-11 is not an independent review under the repository rules. The experiment freeze stays active; no benchmark table
was read and no detector was run to produce anything below. This file supersedes the dated figures of
[`pilot_review_package.md`](pilot_review_package.md) (written 2026-11-26) and indexes the current evidence; the decision
brief with the response template is [`docs/roadmap/OWNER_DECISIONS.md`](../docs/roadmap/OWNER_DECISIONS.md).

## 1. What is under review

| Part | Document | Evidence it rests on |
|---|---|---|
| Design, estimands, budgets, identifiability | [`pilot_statistical_design.md`](pilot_statistical_design.md) | `unit_pilot_panel.json` |
| Corrections and the planning ratio | [`pilot_statistical_remediation.md`](pilot_statistical_remediation.md) | `pilot_panel_alternatives.json`, `analysis_design_simulation.json` |
| Units per protocol (S03 proposals) | [`unit_amendment_proposals.md`](unit_amendment_proposals.md) | `compatibility_model.json` |
| Which detector runs on which unit | [`detector_applicability.md`](detector_applicability.md) | `detector_applicability.json` |
| Historical exposure | `pilot_statistical_remediation.md` section 12.1a | `exposure_inventory.json` |
| Batch pilot addendum (T424) | [`batch_pilot_addendum_proposal.md`](batch_pilot_addendum_proposal.md) | `batch_compatibility.json` |
| Decisions D-01 to D-17 and the response template | `docs/roadmap/OWNER_DECISIONS.md` | the rows above |

All evidence files are in `verification/evidence/dataset_registry_v2/` and are produced by `research/pilot_panel_design.py`,
`research/analysis_design_simulation.py`, `research/exposure_inventory.py` and `research/detector_applicability.py`
(each has `--output`); the modules have tests in the routine suite. The scientific code (`src/`, `experiments/*.py`) is
unchanged by all of this, so the scientific fingerprint is unchanged.

## 2. Current figures, with their source

| Statement | Value | Source |
|---|---|---|
| Acquired provenance groups, clusters, category participations | 235, 231, 246 | `utilization_ledger.json` |
| Read-only structural dry-run pass (participations / groups >= 1 protocol) | 245 / 246 participations; 235 / 235 groups (`technically_executable: 235`, `scientifically_approved: 47`, `executed: 0`) | `structural_dry_run.json`, `utilization_ledger.json`, `corpus_technical_audit.json` |
| Verified relational foreign-key views | 37 / 37 relational views (`status: ok`) | `relational_keys.json`, `wave1_relational_relations.json` |
| Groups with detector outcomes in earlier studies (outcome-exposed) | 57 (5 plumbing groups with documented influence on the design, 52 others) | `exposure_inventory.json` |
| Documented design influence for the 52 | none established; absence of evidence is not proof of no exposure | same |
| Floor-meeting unexposed clusters | 143 if every member meets the floor, 144 if any does (the gap is one linked cluster with mixed members) | `pilot_panel_alternatives.json` |
| Balanced holdout capacity, pilot 16 / 24 / 32 | 127 / 119 / 111 (registry rule); 103 / 95 / 87 (all 57 excluded) | same |
| Planning ratio r | 1.55 = upper end of a two-sided 95 percent interval (97.5 percent one-sided) at 16 effective clusters; 1.4 is 93.7 percent one-sided | `sd_ratio_interval`, `pilot_statistical_remediation.md` section 5 |
| Confirmatory clusters, effect 0.05, power 0.80, sigma-hat 0.10, r 1.55, Holm k = 1 / 3 / 11 | 78 / 104 / 135 (independent clusters); with a design effect of 1.3 the requirement rises (`paired_sources`) | recomputed with `target_framework.paired_sources` |
| Same at sigma-hat 0.07 | 39 / 53 / 68 | same |
| Percentile bootstrap type I error at 16 clusters, nominal 5 percent | 7.7 percent | `analysis_design_simulation.json` |
| With residual curator dependence | 14 to 21 percent; curator-block resampling brings it to about 7 to 8 percent, not shown to be calibrated | same |
| Batch alert budget with the interpolated 0.95 quantile | expected false-alert probability 10.3 percent at 16 validation batches, 9.3 at 20, 5.9 at 100 (not Beta(1, n), which holds for the maximum only) | same |
| Potential eligible clusters per contrast after the three rule baselines exist | 119 (registry rule) and 95 (all 57 excluded), a structural upper bound for each of F1a, F1b and F1c | `detector_applicability.json` |

The 119 and 95 are not verified eligibility: they ignore mechanism-level applicability, comparable information access and
paired-outcome loss, and no cell of the applicability matrix is scientifically approved. Explicitly reconciling the
coupled capacity of D-01, D-02, D-06, and D-08 at $\Delta=0.05$, power $0.80$, $\hat{\sigma}=0.10$:

| Pilot size | $r$ | Holdout (5 plumbing excluded) | Holdout (all 57 exposed excluded) | Req. $k=1, DE=1.0$ | Req. $k=3, DE=1.0$ | Req. $k=1, DE=1.3$ | Req. $k=3, DE=1.3$ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Balanced 16 | 1.55 | 127 | 103 | 78 | 104 | 102 | 136 |
| Balanced 24 | 1.40 | 119 | 95 | 64 | 85 | 84 | 111 |
| Balanced 32 | 1.33 | 111 | 87 | 58 | 77 | 76 | 101 |

Under strict 57-cluster exclusion, balanced 24 (`95` holdout) makes $k=3$ at $DE=1.3$ (`111`) infeasible while keeping
$k=1$ (`84 <= 95`) feasible; balanced 16 (`103` holdout) leaves only a 1-cluster margin for $k=1, DE=1.3$ (`102`) and
cannot fit $k=3$ even at $DE=1.0$ (`104`). The three coherent decision bundles (Options A, B, C) are stated in
`docs/roadmap/OWNER_DECISIONS.md` Section 1a. The design does not lower the effect, the exposure rule, or the
significance level to make the study fit.

## 3. Questions for the reviewer

Those of `pilot_review_package.md` section 2 still stand. Added by the remediation:

1. Is the provenance cluster the right inference unit, and is a paired cluster-level t-test with a curator-block
   sensitivity analysis defensible at 16 to 24 clusters? Is any small-sample or block correction needed beyond it?
2. Is excluding all 57 outcome-exposed clusters from confirmation proportionate, or should only the 5 plumbing groups be
   excluded and the 52 others kept with a sensitivity analysis? The inventory records the studies per group so a
   study-specific rule is possible.
3. Is a balanced 16 or 24 the better pilot given the capacity above (103 or 95 left against a requirement of 78 or more)?
4. Is the rule "one primary hypothesis, up to two more conditional on feasibility, the rest exploratory" sufficient to
   control the family without choosing contrasts after seeing detector rankings?
5. Do the proposed units (`row`, `time_window`, `event_sequence`, `relationship`, `nested_path`) preserve the structure the
   anomaly mechanisms act on, and are the featurizers and the three deterministic baselines acceptable representations?
6. Is a perfect score of a deterministic constraint rule on the injected faults it checks (for example `fk_integrity` on
   `referential_violation`) correctly treated as a harness ceiling, and is excluding a learned detector given
   `reference_present` from that contrast correct?

## 4. What this package does not claim

No approval, no authorization record, no signed amendment, no drawn seed, no lifted freeze, no certification, no result of
any detector on any benchmark table. Synthetic runners and the platform checks show that software works, not that a
detector performs. The decisions stay with the owner; #153 closes only with a recorded independent review and #154 with
one dated amendment per approved unit.

## 5. How to reproduce the figures

```
python research/pilot_panel_design.py --output /tmp/pilot_panel_alternatives.json
python research/exposure_inventory.py --output /tmp/exposure_inventory.json
python research/detector_applicability.py --output /tmp/detector_applicability.json
python research/analysis_design_simulation.py --output /tmp/analysis_design_simulation.json
```

Only the test of `detector_applicability` compares its committed file with a fresh build; for the other three, diff the
output against the committed file yourself (a difference means the code or the registry moved). Regenerated on 2026-11-28, the pilot panel, exposure and
simulation outputs were byte-identical to the committed files.
