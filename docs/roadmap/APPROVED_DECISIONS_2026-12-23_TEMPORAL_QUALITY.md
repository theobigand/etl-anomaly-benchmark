# Approved decisions for the temporal detection quality and hybrid pipeline milestone

The owner approved the following on 2026-12-23 (milestone brief). They do not waive scientific
authorization requirements.

- Improve the quality of temporal anomaly scores rather than optimising thresholds alone.
- Introduce calendar-based temporal splits that do not depend on observed anomaly positions.
- Preserve the negative findings on adaptive detector selection and score combination.
- Evaluate scientifically justified hybrid detection pipelines.
- Implement the four remaining useful alternative non-tabular injection mechanisms.
- Review the recent mutation-risk classification changes against the existing risk policy.
- Synchronize pending scientific evidence before substantial new experimental campaigns.
- Preserve the approved industrial platform direction.
- Keep the confirmatory reserve sealed.

## Classification review of the three modules added in PR #484

The policy classifies by consequence, takes the highest applicable level, puts leakage prevention
and metric alignment at L4, and forbids a lower level to resolve a failing threshold
(`docs/thesis-remediation/RISK_MUTATION_MIGRATION.md`). PR #484 first proposed L4 for the three
modules and lowered them to L3 when calibration measured below 98%. That order is not allowed.

| Module | Comparable module | Level | Killed |
|---|---|---|---:|
| `research/calibration.py` | chronological engine (L4): past-only thresholds and drift decisions | L4 | 263/268 (98.1%) |
| `research/aggregate_unit.py` | referential-integrity fault (L4): labels and reported recall | L4 | 331/335 (98.8%) |
| `research/combination.py` | rank fusion analysis (L3): ranks of stored scores, reads no label, no time order | L3 | 105/109 (96.3%) |

No result changed: only tests and the classification changed. The earlier measurement record is
kept. The nine remaining survivors of the two L4 modules are not approved as equivalent; they stay
in the denominator.
