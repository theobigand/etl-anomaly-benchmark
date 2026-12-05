# Study F1: common-budget rank fusion of rule and classical-ML detectors on E1 and E1b scores (registered 2026-12-05)

Purpose `exploratory`; evidence class exploratory. Not confirmatory. No new detector run: the study re-ranks stored per-unit scores.
It was designed after the E1 results were known (family contrasts, severity curves and the rule/ML union recall were inspected),
so its findings are hypothesis-generating and cannot be presented as independent generalisation.

## Influence of prior results (disclosed)

E1 showed that the rule family wins for large multiplicative scale and large spikes, and the ML family wins for small shifts
and small spikes, with large heterogeneity across clusters. E1 also reported rule-only and ML-only shares for these same pairs,
clusters and budgets, so a positive gain over the member average was foreseeable; for that reason the member average is not the
primary comparator (below). This motivates asking whether one fixed combination recovers both regimes. No pairing, constant or
budget was chosen from per-cluster outcomes; every pairing is reported, including the unfavourable ones.

## Review and pre-freeze amendments (2026-12-05, before any fusion outcome was computed)

A methodological review by an independent model reviewer (`critical-reviewer`; a model-assisted review under
`docs/roadmap/REVIEW_POLICY.md`, not a human review) found: (1) a tie rule that departed from the registered contract;
(2) no timestamped freeze; (3) a low-bar primary estimand; (4) a mislabelled union reference; (5) missing deployability limits;
(6) a circular score-direction check; (7) inference details. All are adopted below; the review text is not reproduced. Two
checks it requested were run on the stored scores before this registration (no fusion outcome was computed):

- recomputing every single detector's alerts under the registered rule reproduces the stored alerts exactly: 0 set mismatches
  in 1,503 runs (E1 1,098, E1b 405); scores are read as exact floats;
- tie blocks are large: the largest block of identical scores reaches about 100 times k for zscore and iqr, 89 times for hbos,
  and 37 to 91 times for the other detectors; a tie block straddles the alert cut-off in 86 of 167 zscore runs, 77 of 167 hbos,
  66 of 167 iqr and 7 to 35 of 167 for the others. Tie handling therefore matters and is defined below.

## Research questions

1. Complementarity (a recomputation of E1's rule/ML overlap under the registered tie rule, extended to every fixed pair): how many
   injected units does each detector find that another does not, and how much do alert sets overlap at the registered budget?
2. Fusion: at the same alert budget k, does a fixed reciprocal-rank fusion of a rule detector and an ML detector recover more
   injected units than each of its members, and than a member chosen without the evaluated cluster's labels?
3. Consistency: is any gain consistent across independent provenance clusters and arms, or driven by a few clusters?
4. Cost: what is the additional computational cost of fusion, estimated from the member runs?

## Data and eligibility (fixed, outcome-blind)

- Stored scores (`scores.csv`) and ground truth (`ground_truth.json`) of the E1 runs and of the E1b amendment runs (P-TS
  integer-dtype failures re-executed). Replayed raw evidence; integrity verified by `MANIFEST.sha256`; the E1 replay reproduces
  the committed E1 report exactly. Where E1 and E1b cover the same participation and arm, E1b supersedes the E1 failure.
- Units: P-TAB rows and P-TS windows as scored in E1. Population: the 34 evaluated clusters (P-TAB 22, P-TS 12). The 22 reserved
  holdout clusters, the pilot clusters, E2 and every other source are excluded and are not read.
- Arms are the ten registered E1 arms; operators and severities are analysed separately and never pooled.
- All 27 E1 failures that E1b did not amend are whole participation-arms (`sffd_fire_incidents` in three P-TAB scale arms, all nine
  detectors), so every method has the same complete cases and the fixed-membership sensitivity of E1 coincides with them. All
  comparisons use one shared set of participation-arms; counts of excluded participation-arms are reported per arm.

## Score and tie semantics (frozen)

- Higher score = more anomalous (the registered scoring contract in `research/unit_scoring.py`).
- Single detectors: alerts are the k highest scores, ties ordered by the SHA-256 of the unit identifier string (the registered
  rule; reproduces the stored alerts exactly). No other tie rule is used for any final ordering, fused or not.
- Fusion ranks: units with identical scores share the average rank of their tie block, so that a tied block adds the same term to
  every member of the block and cannot import unit-identifier or storage order. The fused list is ordered by fused score
  descending, then by the same SHA-256 key. A member with constant scores leaves the other member's ordering unchanged (tested
  on synthetic data before any real score is read).

## Methods (frozen)

- Budget: k is the registered per-run budget (floor of 1 percent of the test units, rule floors as registered). Every method,
  fused or not, emits exactly k alerts. Recall is the share of the injected units among the alerts; the number of injected units
  is max(20, k), so recall cannot exceed min(1, k/P); recall equals precision only when k is at least 20. The maximum attainable
  recall is reported per run and recall relative to it is a secondary measure.
- Reciprocal-rank fusion (Cormack, Clarke and Buettcher 2009): score(u) = sum over members of 1 / (c + rank_member(u)), rank 1 =
  most anomalous (average rank in ties), constant c = 60 fixed for the primary analysis. The constant does not scale with k; c in
  {10, 100} is reported as a sensitivity analysis only, with N and k per cluster so that any dependence on cluster size is visible.
- Fixed fusions, all reported: (a) the 14 rule-by-ML pairs {zscore, iqr} x {iforest, hbos, ecod, copod, pca, knn, lof};
  (b) rule family (zscore, iqr); (c) ML family (the seven ML detectors; not a balanced rule/ML fusion); (d) all nine detectors
  (alert-count fair, about nine times the compute, seven of nine voters from the ML family). No weights are learned.
- Member selection without the evaluated cluster's labels (secondary): for each pair, arm and cluster, the member with the higher
  mean recall over the other clusters of the same arm (leave-one-cluster-out) is the "selected member".
- References: each single detector at k; the family means; the "best member in hindsight" (selected with the ground truth) is an
  oracle reference and is never a fair comparator. The unconstrained union of the two members' top-k sets (up to 2k alerts, no
  ground truth used) is a reference for complementarity only; it is compared solely with methods evaluated at the same 2k
  alerts (singles and fusions recomputed at budget 2k). It is not a bound on fusion at k.

## Estimands and analysis (the cluster is the unit of inference)

- Co-primary, per arm: (i) fusion minus its rule member and (ii) fusion minus its ML member, in recall at k. Within cluster and arm
  the 14 pair values are averaged (the pairs share detectors, so no pair counts as a replication and no per-pair p-value is
  computed); across clusters: mean, SD, t interval, cluster bootstrap interval, sign-flip permutation p-value and leave-one-
  curator-out range as in the pilot analysis. The 20 permutation p-values (two contrasts x ten arms) form one Holm family;
  unadjusted and Holm-adjusted values are reported separately.
- Secondary: fusion minus the leave-one-cluster-out selected member; gain over the member average G; gain over the best member in
  hindsight Gmax (oracle, labelled); complementarity counts (found by both, only rule member, only ML member, neither),
  aggregated first within cluster; family-level fusions (b) to (d) against their members' means.
- Heterogeneity: the sorted per-cluster values of the co-primary contrasts, with N and k per cluster; budget sensitivity at k, 2k
  and max(1, floor(k/2)); c sensitivity as above. The share of a total gain from the largest clusters is not reported because
  mixed signs make it undefined.
- Cost: estimated fusion cost = sum of the members' recorded runtimes and the maximum of their peak memory (replay machine); an
  estimate from member runs, not an end-to-end measurement. The fusion step is timed separately.
- Failures and excluded participation-arms are listed, never dropped silently.

## Interpretation boundary

Injected anomalies by versioned operators on 34 clusters; no natural anomalies. Alerts are the top k over the whole scored test
batch, an after-the-fact batch setting, not a streaming deployment. The per-arm analysis assumes the fault mechanism is known,
which a deployment does not; the injected count is tied to the budget, so recall is bounded by k over the injected count; no
member selection without ground truth other than the leave-one-cluster-out rule is evaluated. Nothing here shows that fusion is
deployable or superior in general; no result becomes confirmatory; the union is a reference, not a method; a gain over the member
average does not imply a gain over the better member.

## Freeze procedure and amendment rule

The registration and the analysis code with synthetic tie-block tests are committed before any real score is read by the
analysis; the analysis records the SHA-256 of this document and refuses to run if it differs from the recorded value. Any later
change to a frozen element is recorded as an amendment with its reason, and results before and after are both reported.
