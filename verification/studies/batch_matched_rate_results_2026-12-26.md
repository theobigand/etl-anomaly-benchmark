# Batch pilot at a matched false-alert rate: results (2026-12-26, issue #522)

Protocol: `docs/roadmap/BATCH_MATCHED_RATE_PROTOCOL_2026-12-26.md`, committed at `510a66c9` before the
run. Exploratory, injected faults, 12 exposed datasets, clean-reference arm. Summary:
`verification/evidence/batch_matched_rate_2026-12-26/report.json`; per-batch scores in the artefact
store (`batch_matched_rate_2026-12-26/`, with a manifest).

**Reproduction gate passed.** At the historical cutoff every archived recall and false-alert rate was
reproduced (no differing cell).

| Operating point | Rules: recall / false alerts | Isolation forest: recall / false alerts | Recall difference (95% cluster bootstrap) | Datasets with rules ahead |
|---|---|---|---|---:|
| Historical cutoff | 0.775 / 0.225 | 0.162 / 0.136 | 0.613 (0.543 to 0.687) | 12 of 12 |
| Matched, target 0.05 | 0.690 / 0.031 | 0.077 / 0.036 | 0.614 (0.578 to 0.645) | 12 of 12 |
| Matched, target 0.10 | 0.704 / 0.059 | 0.120 / 0.071 | 0.584 (0.547 to 0.618) | 12 of 12 |
| Matched, target 0.20 | 0.740 / 0.134 | 0.246 / 0.178 | 0.494 (0.456 to 0.529) | 12 of 12 |
| Rank cutoff on validation | 0.744 / 0.165 | 0.107 / 0.088 | 0.638 (0.582 to 0.697) | 12 of 12 |

## Reading

- The recall advantage of the constraint rules in this pilot is not explained by their higher
  false-alert rate: at a matched rate near 0.03 to 0.04 the difference is as large as before.
- Neither validation-based cutoff holds the 0.05 target on the test stream. The rank cutoff gives the
  rules 0.165, so 20 clean validation batches do not control the rate here.
- The difference shrinks as the allowed rate rises, as the forest gains recall.

## Limits

- The matched points use test labels. They are a diagnostic and cannot be deployed.
- Rates are only attainable in steps: a clean stream of about 28 batches allows 1/28 near 0.05, and
  the two detectors do not reach exactly the same rate.
- The faults are injected, the datasets are exposed sensor and operational tables, and the rules
  learn their constraints from the same reference batches. Nothing here is confirmatory or concerns
  natural incidents.
- One contrast only. The historical estimate stands as recorded; the thesis is unchanged.
