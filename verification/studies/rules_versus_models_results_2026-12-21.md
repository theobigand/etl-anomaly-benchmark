# Rules versus models: four-condition comparison, results (2026-12-21)

Exploratory study run under the registered protocol `docs/roadmap/RULES_VERSUS_MODELS_PROTOCOL_2026-12-21.md`
(execution commit `a7abba73`). Injected faults on six exposed mixed-type tables; three learned detectors
(isolation forest, k-nearest neighbours, autoencoder). Recall is measured at the registered 1 percent alert
budget. Not a confirmatory result, not a test, not a claim about real ETL faults.

**The domain-oracle rules are not an equal-information competitor.** They read their constraints from the
complete clean table, including rows the other conditions never see, and say nothing about what it costs a
person to write them. Every contrast with them is an upper bound on what domain knowledge can add.

## Resources and information actually given

| Condition | Rows it sees | Search | Other knowledge |
|---|---|---|---|
| Generic rules | at most 5,000 training rows (capped study) or all training rows | none | none |
| Training-row rules (reference) | the same rows | none | none |
| Domain-oracle rules | the whole clean table | none | schema, allowed values, formats, ranges, uniqueness, ordered pairs |
| Learned, numeric only | the same rows | none (defaults) or label-free tuning inside a stated space | none |
| Learned, encoded | the same rows | the same | none, but a richer representation (median 190 features against 27) |

All 324 equal-resource runs and all 240 best-achievable runs completed or were found not applicable; none timed out or
failed (18 equal-resource and 8 best-achievable runs belong to a fault the table could not carry
(misaligned fields changed no cell) and are excluded, not scored as zero).

## Objective A: equal resource (cap of 5,000 rows, defaults, no search)

Mean recall at the alert budget, mean over six tables and, for the learned conditions, three detectors:

| Fault | GE-Generic | Train-Rules (reference) | GE-Domain-Oracle | ML-Numeric-Only | ML-Encoded |
|---|---|---|---|---|---|
| Disguised missing | 0.27 | 0.29 | 0.88 | 0.51 | 0.47 |
| Invalid category | 0.00 | 0.25 | 0.87 | 0.00 | 0.33 |
| Malformed format | 0.01 | 0.17 | 0.88 | 0.01 | 0.32 |
| Misaligned fields | 0.41 | 0.47 | 0.60 | 0.39 | 0.30 |
| Scale (x30) | 0.27 | 0.25 | 0.61 | 0.53 | 0.48 |
| Shift (4 sd) | 0.19 | 0.22 | 0.53 | 0.22 | 0.16 |
| **All faults** | **0.18** | **0.26** | **0.73** | **0.27** | **0.34** |

Contrasts (mean over tables of the table mean; 90 percent cluster-bootstrap interval over six tables):

| Contrast | Equal resource | Best achievable (five tables) |
|---|---|---|
| Encoded minus numeric-only detectors (same detectors, same rows, only the representation differs) | +0.07 (+0.03 to +0.12) | +0.10 (+0.05 to +0.16) |
| Numeric-only detectors minus generic rules | +0.10 (+0.01 to +0.18) | +0.12 (+0.03 to +0.20) |
| Encoded detectors minus generic rules | +0.17 (+0.09 to +0.25) | +0.22 (+0.13 to +0.32) |
| Generic rules minus the engine's training-row constraint rules | -0.09 (-0.26 to +0.07) | -0.10 (-0.29 to +0.10) |
| Domain-oracle rules minus generic rules (unequal information) | +0.57 (+0.45 to +0.69) | see below |
| Domain-oracle rules minus encoded detectors (unequal information) | +0.40 (+0.32 to +0.46) | see below |

A second owner seed (a different fault draw) gives the same readings except one: domain knowledge effect +0.568 then +0.555; encoded detectors vs generic rules +0.171 then +0.155; generic vs train rules -0.095 then -0.067; numeric detectors vs generic rules +0.096 then +0.079; oracle vs encoded detectors +0.397 then +0.400; representation effect +0.075 then +0.076. The numeric-only
against generic contrast shrinks below detectability in the replicate, so it is the least reliable reading.

## Objective B: best achievable inside a stated search space (five tables, uncapped)

Learned detectors are tuned label-free inside their bounded spaces (never a global optimum); the rules need no
search. Mean recall:

| Fault | GE-Generic | Train-Rules (reference) | ML-Numeric-Only | ML-Encoded |
|---|---|---|---|---|
| Disguised missing | 0.32 | 0.31 | 0.62 | 0.56 |
| Invalid category | 0.00 | 0.27 | 0.00 | 0.43 |
| Malformed format | 0.00 | 0.23 | 0.01 | 0.40 |
| Misaligned fields | 0.40 | 0.47 | 0.44 | 0.32 |
| Scale (x30) | 0.31 | 0.27 | 0.64 | 0.60 |
| Shift (4 sd) | 0.26 | 0.25 | 0.29 | 0.23 |
| **All faults** | **0.21** | **0.29** | **0.33** | **0.42** |

The oracle fits nothing and has no search budget, so its equal-resource runs on these five tables are its
result under this objective: +0.34 (90 percent interval
+0.26 to +0.41) above tuned encoded detectors and
+0.44 above tuned numeric-only detectors, again as an unequal-information bound.

## What the results show

- **Domain knowledge matters most, and it is also the condition with the extra information.** Constraints read
  from the clean table lifted recall from 0.18 (generic suite) to 0.73. The gain is largest for the faults a
  value check can see directly (invalid category, malformed format: 0.87 and 0.88 above generic) and smallest
  for misaligned fields (0.19), scale (0.34) and shift (0.33). This is what a rule with full knowledge of the data should do, not evidence that rules beat models
  when both know the same.
- **The generic suite is no better than the engine's own training-row rules** (difference -0.09 (-0.26 to +0.07), undetectable). A generic suite sees only the range of the training rows and missing values; it cannot notice an unseen category or a broken format, and its recall on those faults is zero.
- **The representation decides whether learned detectors can see text faults at all.** With numeric columns
  only, invalid-category and malformed-format faults are invisible by construction (recall 0.00 and 0.01); with
  the encoded representation they reach 0.33 and 0.32. The encoded view slightly lowers recall on the numeric
  faults (scale, shift, disguised missing, misaligned fields: between -0.04 and -0.10 points) because extra
  indicator columns probably dilute distance and isolation scores (not tested). The overall representation effect of
  +0.07 (+0.03 to +0.12) is the net of a large gain on text faults and a small loss
  elsewhere, and the differences between detectors are larger than the representation effect: the autoencoder gains most from encoding
  (0.39 to 0.57), k-nearest neighbours gains less (0.37 to 0.45) and isolation forest
  loses (0.06 to 0.01); isolation forest is near zero on this fault set under both
  representations.
- **Learned detectors beat generic rules without any domain knowledge**, on average and under both objectives
  (numeric-only +0.10 (+0.01 to +0.18), encoded
  +0.17 (+0.09 to +0.25)), but recall stays below 0.45 at a false-alert share of
  0.62 to 0.69, against 0.15 for the oracle.
- **Both objectives give the same ordering.** Oracle above encoded learned detectors above numeric-only learned
  detectors above generic rules, in the equal-resource and in the best-achievable study. The two studies use
  different table sets (six and five) and different resources (capped defaults and uncapped tuned), so the
  size of the tuning gain is not read from their means; a paired tuning contrast was reported in the earlier
  tuning studies.
- **Cost.** Median seconds per run, measured while three workers shared the machine (loaded-machine timings, not
  the isolated measurements): generic suite 5.7, training-row rules 0.4, oracle
  1.3, numeric-only learned 1.6, encoded learned 3.1. Writing the
  oracle's constraints by hand is not counted here; see the human rule-cost protocol.

## Limits

Six tables (five for tuned runs) give wide intervals and no multiplicity control. Faults are synthetic and
partly constructed to be what a format or range rule detects, so rule recall on invalid category and
malformed format is high by design of the injection and of the oracle, not a measured property of real
pipelines. The oracle's ranges come from the clean table, so no legitimate row violates them by construction;
a person's hand-written rules would misfire on clean data. Three detectors, one alert budget, one fault
severity per operator. Isolation forest's near-zero recall limits what the learned conditions can show.

## Files

`verification/evidence/rules-versus-models-2026-12-21/analysis/comparison_report.json`; raw run folders and attempt
logs in the durable store `scientific-artifacts/rules_versus_models_2026-12-21_{equal,tuned,seed2}/`; the
first launch, stopped after five minutes, is kept apart as `aborted_rules_versus_models_*`.
