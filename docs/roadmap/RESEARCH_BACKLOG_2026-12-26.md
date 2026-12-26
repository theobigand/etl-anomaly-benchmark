# Research backlog after the thesis: order and feasibility (2026-12-26)

The first item has since been run. Each further run still needs its own dated protocol, unit
approval, freeze lift and authorisation record.

| Order | Question | Ready now | Blocked by | Value |
|---:|---|---|---|---|
| 1 | Batch pilot at a matched false-alert rate (#522) | done | nothing | the rules' recall advantage survives a matched false-alert rate |
| 2 | Natural incidents (#521) | one single-source pilot design | a second independent producer for any comparison | the largest evidence gap |
| 3 | Calibration under short history and drift (#523) | prior studies to map | score retention for the studies it reuses | refines an operating-point result |
| 4 | Separate rule and model channels (#524) | splits and budgets exist | protocol; benefits from item 1 | a deployable design question |
| 5 | Family selection outside the test dataset (#525) | factorial and tuning runs | large protocol and compute | tests the mean against best-member reading |
| 6 | Confirmatory programme (#331) | decision brief | independent clusters and sizing: 416 needed, 22 unexposed (21 strictly eligible) | only route to a confirmatory claim |

## Batch pilot at a matched rate: done

Run on 2026-12-26 after this order was set. The rules' recall advantage holds at a matched
false-alert rate: `verification/studies/batch_matched_rate_results_2026-12-26.md`.

## Preservation (#520)

- `scientific-artifacts`: the manifest verifies (17,438 files). Of 11,806 files newer than 22 December,
  all are listed in a manifest apart from the manifest files themselves.
- Correction: the separate copy does not date from 22 December only. The drive holds refreshes of
  24 December (artefact store, `data/`, explorer backup), and a refresh of the artefact store was made
  on 26 December.
- Owner action: the encrypted `tools/sealed_backup.sh` needs a passphrase.
- Restore rehearsal: not run. The drive was disconnected after the 26 December verification.
- Not checked: coverage of the local-only deliverables.

## Publication readiness (#325)

Nothing is published. Open and owner-bound: licence choice by component, a blind copy if a venue needs
one, a release and a DOI.
