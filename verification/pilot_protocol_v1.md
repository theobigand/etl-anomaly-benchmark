# Unit-level pilot protocol v1 (registered 2026-12-04, before any detector ran on a pilot group)

Authority: delegated owner decisions D-01..D-17 (see `docs/roadmap/DELEGATED_DECISIONS_2026-12-04.md`). This protocol
narrows the design where the council review found the previous drafts underspecified. It is a pilot: its purpose is to
estimate design parameters and test feasibility, never to confirm a hypothesis (D-16).

## 1. Participation and units

A participation is a (group, category, protocol) triple that the executor loads, that has at least 1,000 test units and
at least k = 10 alerts at the 1 percent budget (D-12). A participation that fails a floor or cannot be loaded is
`inapplicable` (reason recorded), not a missing result. Units are the D-13 units. Real runs use the registered positive
rule: positives P = max(20, k) injected into test units only after the 70/15/15 split; the same seed and configuration give
the same injected data to every detector, so detectors are paired within a participation. Maximum attainable recall is
min(1, k / P) and is reported with every run.

Operators (one registered operator per protocol, the ones implemented in `protocol_engine._inject_test`): P-TAB ×10 scale
of the first numeric column with more than one distinct value; P-TS a level shift of 6 standard deviations of the series,
over one window, in (series, window) pairs drawn uniformly over all series and windows (k, P and the injectable set count
the same units); every injection must change each labelled unit or the run fails `injection_effective`; P-SEQ adjacent swap; P-REL foreign-key break;
P-NEST path removal. The estimand is therefore operator-limited: it says nothing about other fault mechanisms. Natural
defects of the sources are not labelled; precision is not reported as real-world precision.

Seeds (D-11): the owner seed is 207645263; the seed of a participation is the first 8 hex digits of
SHA-256("207645263:<group>:<protocol>") read as an integer (`pilot_runner.derive_seed`), shared by all detectors of that
participation. Each run's configuration digest binds its authorization; the code version is the git commit recorded in the
run manifest.

## 2. Primary contrast (D-06, narrowed)

Rule-based versus classical-ML detection, like-for-like on the numeric-representation protocols **P-TAB and P-TS**.

- Rule family R = {zscore, iqr}. Classical family M = {iforest, hbos, ecod, copod, pca, knn, lof}. Each family value of a
  participation is the unweighted mean of recall at k over its members (no best-member selection).
- Participation difference d = recall(R) − recall(M). Cluster difference D_c = mean of d over the cluster's valid
  participations in P-TAB and P-TS. Estimand: the equal-weight mean of D_c over the eligible provenance clusters.
- A member that fails on a participation is excluded from its family mean and counted; a family with no valid member makes
  the participation `incomplete` (excluded from the primary analysis, reported, never imputed). Attrition is reported by
  protocol and family, with a bounds sensitivity (all incomplete = 0 and = ± maximum difference).
- Direction: two-sided test of H0: mean D_c = 0; no direction is assumed.

Why narrowed: on P-SEQ, P-REL and P-NEST the rule side is a deterministic constraint rule that reads exactly the structure
the single operator breaks, so a pooled contrast measures the harness ceiling and the protocol mix, not the superiority of
a detector family (reviewer finding, council). Great Expectations is outside the executor and outside this contrast.

## 3. Registered secondary contrasts (exploratory, no confirmatory use)

S1: the same contrast pooled over all five protocols with equal cluster weight and, separately, per protocol.
S2: classical ML versus the unit rule baselines where defined. Pilot results never serve as confirmatory evidence.

## 4. Analysis (D-03, D-04)

Equal-weight cluster mean with Student t (two-sided 95 percent interval); sensitivities: percentile cluster bootstrap,
curator-block bootstrap, leave-one-curator-out, sign-flip permutation, distribution and outlier diagnostics. The pilot SD
of D_c, its chi-square interval with the effective size n_eff = floor(n / 1.3), and the planning ratio
r = max(1.55, upper endpoint / SD estimate) feed the D-15 sizing for delta = 0.05, alpha = 0.05, power 0.80, k = 1,
with design-effect scenarios 1.0, 1.3, 1.6 and 2.0. The ratio carries the pilot's uncertainty; the design effect carries
the confirmatory clusters' dependence; each is applied once. n_eff = floor(n/DE) in a chi-square interval is a planning
heuristic, not established coverage; the sizing is reported with that caveat and is re-simulated before any confirmatory
freeze.

## 5. Corpus facts the sizing must respect

Planning figures: at sigma-hat 0.10, DE 1.3, delta 0.05, one comparison, the requirement is 84 clusters for r = 1.40 and
102 for r = 1.55 (78 independent clusters before the design effect at r = 1.55). Under the delegated r >= 1.55 and 95
floor-meeting unexposed holdout clusters the 102 requirement does not fit; this is reported, not repaired by choosing a
smaller ratio. The primary contrast further restricts holdout to P-TAB and P-TS clusters, and the executor-verified count is
smaller than the registry's structural floor count (see the exclusions recorded with the frozen panel).

## 6. Resources and failure policy

Per-run timeout 900 seconds (registered 2026-12-04 after observing that local outlier factor exceeded 5 minutes on a 30,000-unit group;
a timeout is a `failed` run with reason `timeout` and follows section 2, so large groups may lose the slowest members and
attrition by detector is reported). Sequential execution, one group per invocation, row cap 200,000 per group, runtime and peak RSS recorded. A detector that
cannot run within resources is `failed` with the reason and follows section 2. All scheduled runs, including failures,
are retained and reported. No retries other than reruns of identical configurations that resume from completed results.
