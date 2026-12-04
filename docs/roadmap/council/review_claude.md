# Review: delegated D-01..D-17 before the first real unit-level pilot (Claude critical-reviewer agent, read-only)

Transcribed from the reviewer's returned report (condensed only in whitespace). The reviewer is an AI, not a human
statistician; it notes that under the current wording this review cannot be the independent review #153 requires.

Verdict: reject starting a real pilot now; the framework can be fixed, but B1-B4 require D-01, D-04 and D-06 to be re-decided
or new code written before any cluster is irreversibly exposed.

B1. The executor does not implement the registered estimand. `_inject_test` applies one fixed operator per protocol (P-TAB
x10 scale of the first numeric column; P-TS +6 level shift on the first series; P-SEQ swap_adjacent; P-REL
break_foreign_key; P-NEST path removal) while the estimand averages over 28 mechanism-severity cells; the proposals warn
swap_adjacent alone is caught by any order-sensitive rule. Correction: implement the registered mix or formally amend the
estimand to what the code runs.

B2. The pooled rule-vs-classical contrast (D-06) is not coherent: the rule arm differs in kind (P-TAB executor rule is
`TabularConstraints`; P-TS zscore/iqr; others constraint rules); several cells are tautological (`ForeignKeyIntegrity`
catches break_foreign_key by construction; `SchemaPathRules` is 0 or ceiling; x10 scaling against 0.1/99.9 percentile bounds
is likely near ceiling); the classical arm is undefined; the estimand is weighted by holdout composition (about
37/25/8/28/5 P-TAB/TS/SEQ/REL/NEST against 10/4/3/4/3 in the pilot). Correction: name one rule and one classical detector per
protocol or a fixed non-best-of aggregate; restrict confirmation to cells where neither arm encodes the fault;
pre-register protocol weights; recount eligibility (P-TAB plus P-TS alone about 62 clusters, below 84).

B3. The bundle is infeasible under its own D-04 rule: "k = 1 needs 84 <= 95" uses r = 1.40; at 24 clusters the upper
endpoint is 1.40 (DE 1.0) or 1.50 (effective n 18), so r = 1.55; at r = 1.55, DE 1.3 needs 102 > 95; only DE 1.0 fits
(78); DE 1.6 and 2.0 need 125 and 156. With the 1.55 floor a 24-cluster pilot gains no ratio precision over 16 and costs 8
holdout clusters. Correction: drop the floor and keep 24, or keep the floor and run 16; state the break-even sigma-hat
(about 0.097 at r = 1.55, about 0.107 at r = 1.40, for 95 clusters).

B4. Holdout protection is procedural, not code: `check_unit_authorization` checks only that groups are a subset of the
authorization; `load_scope` can lift non-confirmatory purposes; nothing checks holdout membership or a panel digest;
`ledger_event.json` is never read. Correction: refuse non-confirmatory real runs on holdout clusters, bind runs to
`panel_sha256`, enforce the D-08 ledger in code.

Non-blocking: 11 of 95 holdout clusters are GTFS-FR feeds (same domain, schema family, curator), no curator cap in the
holdout, so DE 1.3 has no support; `nrows=MAX_REAL_ROWS` truncates files (artificial orphans in P-REL, cut traces in
P-SEQ); case/event columns, first single-column FK and most frequent nested path are chosen at run time (D-13 specifies all
(record, path) pairs); `failure.json` is overwritten per attempt; if only 12 pilot clusters are usable r rises to 1.70
(register retry limit, minimum usable n, pair-level dropping); the audit's 24 candidates used seed 20261121 and seeds 1-100
were profiled, so "recorded before any sampling" is inaccurate; `_persist` writes ground truth after scores; a document
says `scientifically_approved: 47` while the audit says 0; strict exclusion leaves a single C1 holdout cluster (uci:264).

Arithmetic checked: ratios 1.548 (n 16), 1.403 (24), 1.330 (32), 1.499 (n_eff 18), 1.698 (n_eff 12); requirements 64/78 at
r 1.40/1.55 times 1.3 give 84/102; k = 3: 85/111 and 104/136; cohorts sum to 231 clusters and 235 groups; batch alert mean
10.3/9.3/5.9 percent at 16/20/100 batches. Not verified: real sigma-hat, ICC, DE; protocol-unit floors for P-TS; parent-table
sizes; legal eligibility.
