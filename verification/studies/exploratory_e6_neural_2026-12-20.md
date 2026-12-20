# Registration: neural detectors on the exploratory tabular panel (2026-12-20)

Registered before any run. Spec: `verification/evidence/exploratory-e6-neural-2026-12-20/study_spec.json` (study `exploratory-e6-neural-2026-12-20`, purpose `exploratory`). The owner approved the study on
2026-12-20. It uses the 25 already exposed groups of the exploratory scope (the panel bound in the scope registry; no new group, no reserve cluster) and runs the six neural detectors (autoencoder, variational
autoencoder, deep SVDD, deep isolation forest, autoencoder with one-class SVM, LUNAR) through the unit executor with their library defaults, under the five arms of the earlier exploratory study of newly
acquired tables. The seed of each participation is derived from the owner seed, the group and the protocol, as before, so the injected data are identical to the earlier study and the neural results pair
with the stored rule and classical results of `exploratory_e5_2026-12-19` without a re-run.

Why: two neural contrasts of the proposed confirmatory family have no variance estimate (the pilot had no neural detector), and the neural fairness issue has no real campaign (`CONFIRMATORY_FAMILY_SIZING_2026-12-20.md`).

Execution rules: one run per (group, arm, detector), timeout 900 seconds, failed, timed-out and deferred runs are logged and counted; nothing is dropped or re-run with other settings; the engine records settings,
convergence flag and non-finite score counts per run. Detectors run at library defaults on CPU, so no statement about tuned or best-achievable neural performance follows.

Pre-registered analysis (fixed here, before any neural result exists):
1. Unit: the cluster (the group; the earlier study found one participation per cluster in this panel). Arm: the registered arm (severity 0, registered operators) is primary, the other four are secondary.
2. Per cluster, with the best recall at the 1 percent budget in each family: rules = max(z-score, IQR); classical = max over the seven classical detectors; neural = max over the six neural. Contrasts: a = rules
   minus classical, b = classical minus neural, rn = rules minus neural. A cluster enters a contrast only if every detector of its families completed; the attrition table lists every missing run.
3. Variability ratio k = max(sd(b), sd(rn)) / sd(a) over the clusters, with its upper 90 percent limit from 2,000 cluster-bootstrap resamples (seed 20261220).
4. Design rule for the confirmatory family, fixed now: if the upper limit of k is at most 1.5 the family sizing row with k = 1 is the planning basis and a gatekeeping design (a first, then b and rn) can be
   proposed; if it is above 1.5 the planning basis is contrast a alone, with b and rn reported as secondary. The rule recommends a design for the freeze record; it registers nothing.
5. Reported beside it: the means of a, b and rn with cluster-bootstrap intervals (descriptive, exploratory), per-detector recall by arm, and the convergence flags of the neural runs.

Limits stated in advance: the contrasts of the confirmatory family are F1 contrasts at equal budget, whereas this study measures recall at the 1 percent budget, so the standard deviations are a proxy; 25
clusters, exposed, from OpenML tables that are mostly small; library defaults; best-of-family maxima are optimistic and unequal in size (2, 7 and 6 detectors).
