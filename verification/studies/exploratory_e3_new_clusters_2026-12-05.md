# Study E3: E1 design on the clusters made eligible by the 2026-12-05 executor probe (registered 2026-12-05, before any run)

Purpose `exploratory`; evidence class exploratory. Not confirmatory, and not a test of E1 or of F1. It extends E1 to clusters that were not
executor-eligible when E1 was frozen, using the E1 arms, detectors, budget and split rule unchanged.

## Why this study, and what influenced it

E1 and F1 results were known when E3 was designed (heterogeneous rule-minus-ML contrasts; fusion not exceeding a sensibly chosen member). E3 changes
nothing in their design: it applies the same arms to new clusters, so its primary use is to ask whether E1's per-arm pattern recurs on clusters it did
not use. No arm, detector, operator or severity was chosen from E1's per-cluster outcomes.

## Research questions

1. Recurrence: does the per-arm sign and size of the rule-family minus ML-family recall contrast seen in E1 recur on new clusters (descriptive
   comparison; no replication test is claimed)?
2. Heterogeneity: how far do the new clusters spread around the arm means, and which clusters are outliers?
3. Fusion (secondary, frozen code): does the F1 pattern recur when `research/fusion_analysis.py` is applied unchanged to the E3 scores?
4. Cost: runtime and memory per detector on the new clusters (operational analysis code unchanged).

## Population and disposition (outcome-blind; rule fixed before any run)

The 24 groups of `executor_probe_2026-12-05/probe.json` (all load, 1,024 to 26,999 test units) are 24 distinct clusters: 23 P-TAB and 1 P-TS
(`elder_home`). The E1 split rule (SHA-256 rank of `207645263:E1-split:<cluster>`; the lowest-ranked 40 percent of each protocol, rounded down,
are reserved) was first re-derived from E1's own data and reproduces E1's reserved set exactly (P-TAB 14 of 36, P-TS 8 of 20; checked 2026-12-05).
Applied here: P-TAB reserved 9 of 23, evaluated 14; P-TS reserved 0 of 1, evaluated 1. **9 clusters are reserved holdout and are not accessed**
(`reserved_holdout.json`), which raises the protected capacity from 22 to 31 clusters, still far below the 416 required by the conservative sizing.
**15 clusters are evaluated** (`panel.json`; panel digest 74511011db3137c1...). They are retired from confirmatory eligibility by exposure at launch.

## Arms and runs

The ten E1 arms (P-TAB: registered x10 scale, scale x3 and x30, shift 2 and 8 SD, pooled; P-TS: registered level shift 6 SD, level shift 2 and 12 SD,
spike 4 and 16 SD, series-scaled), the nine E1 detectors, budget 1 percent, rule v2 and floors as in E1. One seed per participation from the owner
seed. 14 P-TAB participations x 5 arms x 9 detectors plus 1 P-TS participation x 5 arms x 9 detectors = 675 runs, one subprocess per run, 900 s timeout,
resumable. Results are written directly into the durable store (`scientific-artifacts/exploratory_e3_2026-12-05/`), never only into the worktree.

## Analysis plan (exploratory; unadjusted and Holm-adjusted p-values separate)

- Unit of inference: the cluster. P-TAB arms: per-arm cluster-level D_c with mean, SD, t interval, cluster bootstrap and sign-flip permutation p-value
  (the existing routines; Holm over the five P-TAB arms and, separately, over all arms of the pooled analysis). The P-TS arms have one cluster:
  descriptive only, no interval.
- Curators: all 15 clusters share the curator `uci` (one repository). Curator-block bootstrap and leave-one-curator-out are therefore undefined for E3
  alone and are not reported; they are reported for the pooled E1+E3 analysis.
- Recurrence: per P-TAB arm, E3 mean minus E1 mean with a cluster bootstrap interval of the difference (independent clusters, studies as strata);
  sign agreement is reported; no claim of replication or of equivalence follows from overlap.
- Pooled: E1 and E3 P-TAB clusters together (36 clusters) per arm, study recorded as a stratum, descriptive.
- Fusion: `fusion_analysis.py` unchanged, run on E3 scores with E3's own registration hash recorded; one frozen constant; no tuning.
- Failures, `injection_effective` failures and timeouts are reported by arm and detector; nothing is dropped silently.

## Interpretation boundary

Injected anomalies only; one curator for all E3 clusters (UCI tables come from one repository, so clusters are distinct datasets but not independent
curation processes); 14 P-TAB clusters; the P-TS arms rest on one cluster; descriptive and hypothesis-generating.

## Authorization

Scope: the `exploratory` entry of the scope registry is rebound to this panel (E2 has no scheduled run left), with its frozen panel and exposure ledger
bound by digest. No confirmatory source and no reserved cluster is touched.

## Erratum (2026-12-05, after independent review)

The nine groups reserved by the split rule are outcome-exposed in `corpus_technical_audit.json` (exposure_class outcome), like the fifteen evaluated ones, because the pilot-candidate probe drew all 24 groups from the 57-group outcome-exposed cohort. D-02 excludes outcome-exposed groups from confirmation, so these nine clusters count as unevaluated but not as confirmatory capacity: the usable unexposed reserve is 23 groups in 22 clusters. The registration text above is kept as written. `research/corpus_disposition.py` now reads the audit's exposure class: the matrix shows `reserved_holdout` 23 groups in 22 clusters and `reserved_outcome_exposed` 9 groups in 9 clusters. E3 itself is a permitted exploratory use under D-02.
