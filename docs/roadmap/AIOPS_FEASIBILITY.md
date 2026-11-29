# Feasibility of the conditional AIOps work (#179, #180, #183)

`research/aiops_feasibility.py` answers three questions from the data, on the seeded synthetic collection of
`INCIDENT_CATALOG.md` (every fault kind twice). A verdict is `feasible` only when its test passes; a documented negative or
inconclusive result is a valid outcome and is the result here.

| Issue | Question | Measured | Verdict |
|---|---|---|---|
| #183 failure prediction | does any incident have a precursor (an earlier failed or retried event of its component) in the 10 minutes before its first failure? | 12 incidents examined, 0 with a precursor | **unsupported** |
| #179 sequence and deep models | are there at least 10 incidents per fault kind to fit and validate a high-capacity model against its baselines? | 2 per kind | **not justified**; the baselines (`OPERATIONAL_BASELINES.md`) stay |
| #180 data-only against telemetry against hybrid | does the collection carry a data modality (data-quality events) at all? | 0 data-quality events | **not feasible** |

## Reading the results

* The synthetic faults start abruptly, so there is nothing to predict from; adding a precursor to the scenarios would be an
  artificially obvious scenario, which the issue forbids. A prediction study needs telemetry with real or realistically
  generated degradation, which needs its own authorized scenario design.
* Two incidents per kind cannot support training and validating a model more flexible than a threshold, and any comparison
  with it would be dominated by chance. More scenarios per kind would be needed first, and the collection is cheap to extend
  only after the AIOps protocol (`AIOPS_PROTOCOL.md`) is approved.
* The three-way comparison needs the pipeline's data-quality signals in the scenarios. The catalog has none, so only the
  telemetry configuration exists; no superiority claim is made.

These are statements about the v1 14-incident synthetic collection, not about real operations. Nothing here approves or runs a
scientific evaluation.

## Reassessment on expanded multimodal Corpus v2 (960 synthetic episodes)

`research/aiops_feasibility.py` also exposes `evaluate_v2_reassessment(corpus_dir)` on Corpus v2 (`research/operational_corpus.py`, version `2.0.0`, 960 episodes; evidence in `docs/thesis-remediation/evidence/multimodal-fusion-2026-11-29/fusion_evaluation.json`, status `exploratory_synthetic`). Preserving the historical v1 verdicts above verbatim, the expanded v2 reassessment shows:

| Question on Corpus v2 | Measured (held-out test, n=202) | Verdict |
|---|---|---|
| Pre-onset failure prediction (`separated_from_post_onset_detection: true`, strict pre-onset cutoff) | `test_auprc=0.7249`, `test_f1=0.2439` at `9.38%` normal/benign FPR (`progressive_degradation` recall `0.3333` vs. sudden-fault recall `0.1364`) | **partially supported on progressive degradation; weak on sudden faults** |
| Slow-run detection (duration robust-Z, `21.52 s` threshold) | `delay_recall=1.0000`, `non_incident_fpr=0.0000` | **supported on synthetic delay scenarios** |
| Root-cause diagnosis with explicit abstention | `coverage=0.7754` (`107/138`), `top1_precision_over_diagnosed=0.9346`, `ambiguous/unknown` abstention rate `0.2667` | **supported with partial abstention; ambiguous cases still over-diagnosed** |
| Five-way multimodal fusion (`#180`) | Completed across all five configurations (`MULTIMODAL_FUSION.md`); hybrid recall `1.0000` vs. `data_only` `0.4275` and `metrics_traces` `0.7246`, with `56.25/100` false-alert burden under unseen log templates | **feasible on Corpus v2; exposes precision-recall trade-off under template drift** |
| Deep sequence models (`#179`) | Classical TF-IDF + calibrated linear/tree baselines reach `0.9918` hybrid AUPRC in `103 ms`; deep sequence networks remain unjustified until real telemetry exists | **still not justified on synthetic data** |
| Deterministic replay | `deterministic_replay_ok: true` | **verified** |

All v2 numbers remain exploratory synthetic results under `AIOPS_PROTOCOL.md` and do not authorize benchmark experiments or claim production performance.
