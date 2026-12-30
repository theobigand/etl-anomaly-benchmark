# Documented constraints on natural faults not read before (2026-12-30)

Protocol `docs/roadmap/SEMANTIC_CONSTRAINTS_UNSEEN_PROTOCOL_2026-12-30.md` (commit 9bfa2baf), eligibility and first
amendment (c629f1b3) before any data file, identity rules (ffabeb0c) before any value. Output
`verification/evidence/unseen_constraints_2026-12-30/report.json`. No protocol or code change after the results.

29 notices of eight Office for National Statistics datasets not read before; 27 had wrong values (two differed by no
more than the threshold), in 26 incident clusters and 35,824 wrong values. Means over clusters, 95% bootstrap
intervals.

| Arm | Coverage | In a broken relation | Specific to the fault | False alerts | Previous-release check, same false alerts |
|---|---:|---:|---:|---:|---:|
| Declared and period aggregations, all kept | 35.5% [22, 50] | 4.8% | 1.5% [0.0, 4.3] | 3.5% | 8.2% |
| Declared relations broken on the preceding release dropped | 33.9% [21, 48] | 3.1% | 1.5% [0.0, 4.3] | 0.8% | 3.6% |
| Declared relations only | 9.3% [2, 17] | 1.7% | 0.0% | 2.7% | 7.1% |

**Verdict under the frozen rule: inconclusive**, in all three arms. The upper limit of the specific share is far below
one quarter, but the relations cover fewer than half of the wrong values, so a missing relation cannot be told from an
incomplete mapping.

## What limits the result

- **The declared mapping is weak.** The rules were written from titles. Most of the capital stock sums (31 of 36) and
  public sector totals (8 or 9 of 9 to 11) were already broken on the preceding release: they were wrong rules, for
  instance industry sums that include both sections and groups of sections. They were kept as frozen.
- **No classification hierarchy was found** except 14 trade sums; productivity and unit labour cost series have no
  additive identity.
- **The specific violations come from period aggregations inferred from history,** not from declared identities.
- One producer, past incidents, labels from differences between releases, one reader of the notices.

No second producer with superseded files, a stated processing error and series codes was found in a short search.
