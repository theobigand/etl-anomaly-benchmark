# Log parsing and template extraction (#171)

`research/log_templates.py` separates two kinds of line. A **structured event** (a JSON line with an `event` name, the
platform's own format) is read natively by `parse_structured` and is never mined: its fields are the template. A line that
is not structured goes to `Miner`, a small fixed-depth prefix-tree miner in the manner of Drain: numbers, hex identifiers,
paths and quoted text are masked, lines are grouped by length and first token, and a line joins the most similar template
when at least half of its positions agree (the others become `<*>`).

## Choice of miner

Drain3 0.9.11 (MIT, last release 2022-07-17) was compared with this miner on 2026-12-22 (#305) by a one-off script
(`research/log_template_comparison.py` at commit `7031bcae`, removed with the decision): lines filled from the 70 message formats of the operational corpus, so the true
template is known; two families of each fault kind are fitted, the third is held out; five seeds; Python 3.13 with the
locked NumPy. Results: `verification/evidence/log_template_comparison_2026-12-22/report.json`.

| Miner | Grouping accuracy | Lines in an exactly right group | Templates found of 70 | Held-out lines absorbed | Fault-kind macro F1 | Match, µs a line |
|---|---:|---:|---:|---:|---:|---:|
| In-repo | 0.988 | 0.829 | 60 | 0 | 0.75 | about 13 |
| Drain3 | 0.988 | 0.829 | 60 | 0 | 0.75 | about 8 |
| Drain3 with the same masks | 0.988 | 0.829 | 60 | 0 | 0.75 | about 16 |

All three fail the same way: some distinct formats are merged. Drain3 is no more accurate; its faster raw matching does
not matter at this volume. The in-repo miner is kept and Drain3 is removed from the platform; the comparison reruns from that
commit with `drain3==0.9.11` installed. The lines are synthetic and regular, so nothing is claimed about real logs, and Drain3's
online learning and state persistence, which no analysis needs, were not tested. The consumer of the kept miner is the
template baseline of `research/operational_nlp.py`. No unresolved need justifies embeddings.

## Train-only fitting

`fit` is the only method that learns; `match` returns the template or `None` for an unknown line and counts it (the unknown
rate is tracked). `freeze` makes any later `fit` raise `FrozenError`, and the evaluation freezes the miner before it sees any
test line (tests: `research/tests/test_log_templates.py`).

## Evaluation

* **Synthetic logs with known templates** (three templates, random values): after fitting on half, the pair-grouping
  accuracy of the other half is 1.0 and no line is unknown.
* **Real local logs** (`docs/thesis-remediation/evidence/log-templates-2026-11-29/evaluation.json`, with the SHA-256 of each
  input): the first 70% of the non-blank lines fit the miner and the last 30% are matched, without labels.

| Log (tracked in the repository) | Lines | Templates | Test lines matched | Unknown | Unknown rate |
|---|---:|---:|---:|---:|---:|
| `verification/evidence/natural_temporal/run.log` | 10,019 | 4 | 3,001 | 5 | 0.002 |
| `uci-csv-focused-2026-11-15.log` (mutation tool output) | 938 | 21 | 251 | 31 | 0.110 |
| `drift-threshold-focused-2026-11-15.log` | 945 | 21 | 255 | 29 | 0.102 |
| `temporal-boundary-focused-2026-11-15.log` | 912 | 21 | 243 | 31 | 0.113 |

Without labels only coverage can be reported, not template accuracy. A highly diverse log is a limit of this approach: the
LaTeX build log of the paper gave 396 templates and an unknown rate of 0.84 in a trial, so template mining is not useful
for logs whose lines rarely repeat. Unknown lines are the signal to refit on a new training window, never to learn from the
test window.
