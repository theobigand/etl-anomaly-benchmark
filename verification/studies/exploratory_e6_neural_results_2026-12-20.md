# Results: the neural detectors on the exploratory panel (2026-12-20)

Registration: `verification/studies/exploratory_e6_neural_2026-12-20.md` (design rule fixed before any neural result). Analysis files: `verification/evidence/exploratory-e6-neural-2026-12-20/analysis/`
(`neural_contrast_report.json` from `tools/neural_contrast_analysis.py`, `neural_study_summary.json` from `tools/neural_study_summary.py`). Raw runs and attempt logs are in the durable store
(`scientific-artifacts/exploratory_e6_2026-12-20/`). Exploratory; library defaults on CPU; no statement about tuned neural performance.

## Completeness and failures

750 runs were planned (25 clusters, five arms, six neural detectors). By the status of the last attempt 747 completed and three timed out at 900 seconds (752 attempts were logged because two runs were attempted twice by a reverse worker; 749 attempts completed; one of the three timed-out runs left a late result file, so 748 results are stored; see `verification/evidence/run_reconciliation_2026-12-20/`). The three timeouts are all the same detector (the local-outlier-based neural detector, LUNAR) on the same table
(OpenML 46430) in three arms (scale 30, shift 2, shift 8). They are kept as failures: nothing was re-run with other settings. By the registered rule a cluster enters a contrast only if every detector of its
families completed, so that table is excluded from the contrasts of those three arms (24 clusters) and stays in the registered and the scale 3 arms (25). The timeouts happened while the machine was heavily
loaded by parallel studies and mutation runs (load average above 100 at times), so they may reflect contention rather than a property of the detector; this cannot be separated from the data and is disclosed.
No run produced a non-finite score. All 125 autoencoder runs report convergence.

Two extra workers ran the same configurations in reverse order next to the three registered shards to finish within the session; they used the same code path, their own attempt logs, and a live-process
check against duplicate execution. The configuration, seeds and ordering of results are unchanged by this.

## Design rule, applied unchanged

Variability ratio k = max(sd(b), sd(rn)) / sd(a), upper 90 percent limit from 2,000 cluster-bootstrap resamples (seed 20261220):

| Arm | clusters | k | upper 90% limit |
|---|---|---|---|
| registered (primary) | 25 | 1.62 | 2.57 |
| scale 3 | 25 | 1.18 | 1.34 |
| scale 30 | 24 | 1.10 | 1.36 |
| shift 2 | 24 | 1.48 | 1.77 |
| shift 8 | 24 | 1.10 | 1.22 |

On the primary arm the upper limit (2.57) is above 1.5, so the registered rule gives: the planning basis is contrast a (rules minus classical) alone; the other two contrasts are secondary. Three of the four
secondary arms would have passed the rule; the primary arm decides, as registered. The point estimate on the primary arm (1.62) is also above 1.5.

## Means of the contrasts (recall at the 1 percent budget, cluster-bootstrap 95 percent intervals, descriptive)

Correction of 2026-12-26: this heading said "90 percent". The intervals below are the 2.5th and 97.5th percentiles
that `tools/neural_contrast_analysis.py` computes, so they are 95 percent intervals. No figure changes. The limit of
the variability ratio above is a different quantity and remains a one-sided 90 percent upper limit.

| Arm | a: rules minus classical | b: classical minus neural | rn: rules minus neural |
|---|---|---|---|
| registered | -0.047 (-0.079, -0.017) | -0.028 (-0.082, 0.014) | -0.075 (-0.125, -0.030) |
| scale 3 | -0.212 (-0.297, -0.133) | -0.051 (-0.105, 0.002) | -0.262 (-0.364, -0.169) |
| scale 30 | -0.043 (-0.090, -0.001) | 0.010 (-0.027, 0.050) | -0.033 (-0.087, 0.009) |
| shift 2 | -0.263 (-0.360, -0.173) | -0.068 (-0.152, 0.016) | -0.331 (-0.471, -0.198) |
| shift 8 | -0.211 (-0.337, -0.079) | -0.002 (-0.063, 0.053) | -0.213 (-0.349, -0.069) |

The best neural detector per cluster is at least as good as the best classical one in most arms (b near zero), and both beat the simple rules on injected shifts and scales. The simple rules are not
dominated on the registered arm in absolute terms, but the best-of-family maxima are optimistic and unequal in size (2, 7 and 6 detectors).

## Per detector (mean recall at 1 percent over clusters, registered arm / shift 2 / shift 8)

LUNAR 0.651 / 0.301 / 0.627; autoencoder 0.606 / 0.189 / 0.566; VAE 0.596 / 0.060 / 0.468; deep SVDD 0.543 / 0.183 / 0.503; AE1SVM 0.572 / 0.013 / 0.364; deep isolation forest 0.519 / 0.034 / 0.362.
Median run time: autoencoder 3.5 seconds, the others 22 to 47 seconds; the slowest runs took 14 minutes (LUNAR, AE1SVM) under load, which makes the maxima unreliable as cost measures.

## Consequence for the confirmatory design (recommendation, nothing frozen)

The family-of-three question is resolved on this evidence in favour of contrast a alone as the planning basis, with the other two contrasts reported as secondary; a gatekeeping design is not supported by the
primary arm. The standard deviations are recall at the 1 percent budget, a proxy for the F1 contrasts of the confirmatory family (stated in the registration).

## Limits

Twenty-five exposed clusters from small OpenML tables; library defaults; three timeouts, one table; the variability ratio has a wide interval with 25 clusters; best-of-family maxima; exploratory.
