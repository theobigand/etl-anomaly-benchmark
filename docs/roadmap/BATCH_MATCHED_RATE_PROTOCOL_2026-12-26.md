# Batch pilot at a matched false-alert rate: protocol (issue #522)

Committed before the run. Approved by the owner on 2026-12-26 (standing delegation of 2026-12-18 and
the research-programme brief of 2026-12-26). Exploratory secondary analysis on exposed data. It does
not replace the pilot's estimate and ranks no detector beyond this contrast.

- **Why a replay.** The retained pilot results hold averages only, no per-batch score.
- **Data.** The 12 groups of `batch_pilot_2026-12-19/pilot_plan.json`, all already exposed. No other
  group is loaded. Clean-reference arm, the arm of the registered primary contrast.
- **Code.** The registered runner functions at the current revision; since the registering commit
  `1f2beffd` the runner gained only an injection validator that draws no random number. Seeds 42, 1,
  2, 3, 4. Detectors `constraint_rules` and `isolation_forest`.
- **Gate.** At the historical cutoff, the replayed recall and false-alert rate of every dataset,
  detector, mechanism and severity must equal the archived values (absolute tolerance 1e-9). If one
  differs, no matched estimate is reported.
- **Operating points.** An alert is a score above the cutoff.
  1. Historical: the 0.95 quantile of the validation scores.
  2. Rank: the k-th smallest validation score with k = ceil(0.95 (n + 1)); no alert if k > n.
  3. Matched: per test stream, the smallest cutoff whose false-alert rate on the clean test batches
     is at most the target. **It uses test labels**, so it is a diagnostic, not a deployable rule.
     Target 0.05; 0.10 and 0.20 as sensitivity.
- **Ties.** No interpolation: each detector takes its largest attainable rate not above the target,
  and the achieved rate is reported beside recall.
- **Estimand.** Per dataset, recall averaged over seeds, mechanisms and severities; paired difference
  rules minus isolation forest; mean over the 12 datasets with the registered cluster bootstrap.
- **Retained.** Per batch: dataset, seed, mechanism, severity, split, label, score, in the artefact
  store; the summary in `verification/evidence/batch_matched_rate_2026-12-26/`.
