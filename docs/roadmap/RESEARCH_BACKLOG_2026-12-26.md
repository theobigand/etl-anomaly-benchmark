# Research backlog after the thesis: order and feasibility (2026-12-26)

No study listed here has been run for this record. Each run still needs its own dated protocol, unit
approval, freeze lift and authorisation record.

| Order | Question | Ready now | Blocked by | Value |
|---:|---|---|---|---|
| 1 | Batch pilot at a matched false-alert rate (#522) | exposed datasets on disk; runner and seeds registered | per-batch scores were not retained, so a replay is needed | settles whether the rules' recall advantage survives an equal false-alert rate |
| 2 | Natural incidents (#521) | one single-source pilot design | a second independent producer for any comparison | the largest evidence gap |
| 3 | Calibration under short history and drift (#523) | prior studies to map | same score retention as item 1 | refines an operating-point result |
| 4 | Separate rule and model channels (#524) | splits and budgets exist | protocol; benefits from item 1 | a deployable design question |
| 5 | Family selection outside the test dataset (#525) | factorial and tuning runs | large protocol and compute | tests the mean against best-member reading |
| 6 | Confirmatory programme (#331) | decision brief | independent clusters and sizing: 416 needed, 22 unexposed (21 strictly eligible) | only route to a confirmatory claim |

## Score retention for the batch pilot

The 12 result files in the artefact store hold recall, false-alert rate, ROC-AUC and average precision
per detector, mechanism and severity, averaged over seeds. They hold no per-batch score or label, so
the first criterion of #522 ends in "insufficient": a targeted replay is required.

### Replay specification (draft)

- Data: the 12 groups of `batch_pilot_2026-12-19/pilot_plan.json`, all already exposed. No other group.
- Code: `research/pipeline_batch.py` differs from the registering commit `1f2beffd` only by an
  injection validator that draws no random number. Seeds 42, 1, 2, 3, 4; both reference arms.
- Detectors: `constraint_rules` and `isolation_forest`.
- Retain per batch: dataset, arm, seed, mechanism, severity, split, label, score and the validation
  threshold.
- Check first: recall and false-alert rate recomputed from the retained scores at the historical
  cutoff must equal the archived values. Stop if they do not.
- Then report three operating points, kept apart: the historical cutoff; a rank cutoff from
  validation scores (infinite when fewer than 19 clean batches allow no 5% level); and a matched
  test false-alert rate, labelled as using test labels.
- Ties: the rule score is zero for every batch without a violation, so most rates are unattainable.
  Use the largest attainable rate at or below the target for both detectors and report it; no
  interpolation.
- Uncertainty: paired recall difference per dataset, cluster bootstrap over the 12.
- The historical estimate is not replaced.

## Preservation (#520)

- `scientific-artifacts`: the manifest verifies (17,438 files). Of 11,806 files newer than 22 December,
  all are listed in a manifest apart from the manifest files themselves.
- The physically separate copy dates from 22 December and therefore lacks those files. The backup
  drive is not connected. Running `tools/backup_evidence.py` for the later directories, and the
  encrypted `tools/sealed_backup.sh`, are owner actions (the second needs a passphrase).
- Not checked: restore rehearsal, and coverage of `data/` and the local-only deliverables.

## Publication readiness (#325)

Nothing is published. Open and owner-bound: licence choice by component, a blind copy if a venue needs
one, a release and a DOI.
